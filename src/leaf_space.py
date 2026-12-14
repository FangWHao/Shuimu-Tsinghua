"""Shot frusta and a local obstruction index for airborne autumn detail.

Avoid evaluating all 1.16 million campus instances on every time step. Read
the native camera channels directly in the common unparented case and build
a small BVH only from the parts of solid meshes near the selected shot.
"""
from math import cos, pi, sin

from mathutils import Euler, Quaternion, Vector
from mathutils.bvhtree import BVHTree
import numpy as np


def channels(obj):
    anim = obj.animation_data
    if not anim or not anim.action:
        return {}
    return {(fc.data_path, fc.array_index): fc
            for layer in anim.action.layers for strip in layer.strips
            for bag in strip.channelbags
            if bag.slot_handle == anim.action_slot_handle
            for fc in bag.fcurves if not fc.mute}


def read(curves, path, values, f):
    return tuple(curves[path, i].evaluate(f) if (path, i) in curves else v
                 for i, v in enumerate(values))


def position(curves, obj, f):
    return read(curves, "location", obj.location, f)


def orientation(curves, obj, f):
    if obj.rotation_mode == "QUATERNION":
        return Quaternion(read(curves, "rotation_quaternion", obj.rotation_quaternion, f)).normalized()
    if obj.rotation_mode == "AXIS_ANGLE":
        angle, x, y, z = read(curves, "rotation_axis_angle", obj.rotation_axis_angle, f)
        return Quaternion((x, y, z), angle)
    return Euler(read(curves, "rotation_euler", obj.rotation_euler, f),
                 obj.rotation_mode).to_quaternion()


class Frusta:
    def __init__(self, sc, cam, start, count):
        self.start, self.count = start, count
        self.frames = np.arange(start, start + count)
        self.camera = cam
        self.c = np.empty((count, 3))
        self.axes = np.empty((count, 3, 3))
        self.gate = np.empty((count, 2))
        self.shift = np.empty((count, 2))
        self.focus = np.empty(count)
        self.aperture = np.empty(count)
        self.lens = np.empty(count)
        self.near = max(.002, cam.data.clip_start)
        self.far = cam.data.clip_end
        self.shutter = sc.render.motion_blur_shutter if sc.render.use_motion_blur else 0.
        d = cam.data
        ratio = sc.render.resolution_y * sc.render.pixel_aspect_y / (
            sc.render.resolution_x * sc.render.pixel_aspect_x)
        vertical = d.sensor_fit == "VERTICAL" or (d.sensor_fit == "AUTO" and ratio > 1.)
        self.fit = np.asarray((1. / ratio, 1.) if vertical else (1., ratio))
        direct = not (cam.parent or cam.constraints or
                      cam.delta_location.length_squared > 1.e-10 or
                      any(abs(v) > 1.e-6 for v in cam.delta_rotation_euler) or
                      (cam.animation_data and (cam.animation_data.drivers or cam.animation_data.nla_tracks)) or
                      (d.animation_data and (d.animation_data.drivers or d.animation_data.nla_tracks)))
        obj_curves, data_curves = channels(cam), channels(d)
        self.direct = direct
        for ix, frame in enumerate(self.frames):
            f = int(frame)
            if direct:
                self.c[ix] = position(obj_curves, cam, f)
                self.axes[ix] = np.asarray(orientation(obj_curves, cam, f).to_matrix()).T
            else:
                sc.frame_set(f)
                self.c[ix] = cam.matrix_world.translation
                self.axes[ix] = np.asarray(cam.matrix_world.to_quaternion().to_matrix()).T
            self.axes[ix, 2] *= -1.

            def value(path, fallback):
                if direct and (path, 0) in data_curves:
                    return data_curves[path, 0].evaluate(f)
                return fallback

            lens = value("lens", d.lens)
            sensor = value("sensor_height", d.sensor_height) if d.sensor_fit == "VERTICAL" else value("sensor_width", d.sensor_width)
            self.lens[ix] = lens / 1000.
            self.gate[ix] = sensor / lens * self.fit
            self.shift[ix] = np.array([value("shift_x", d.shift_x), value("shift_y", d.shift_y)]) / self.fit
            self.focus[ix] = value("dof.focus_distance", d.dof.focus_distance)
            if d.dof.focus_object:
                target = np.asarray(d.dof.focus_object.matrix_world.translation)
                self.focus[ix] = abs(np.dot(target - self.c[ix], self.axes[ix, 2]))
            self.aperture[ix] = value("dof.aperture_fstop", d.dof.aperture_fstop) if d.dof.use_dof else 1.e9

    def point(self, ix, depth, u, v):
        # Bottom origin, as in Blender's normalised image coordinates.
        lateral = (np.array((u, v)) - .5 + self.shift[ix]) * self.gate[ix]
        return self.c[ix] + depth * (self.axes[ix, 2] + lateral @ self.axes[ix, :2])

    def project(self, positions):
        local = np.einsum("ijk,ik->ij", self.axes, positions - self.c)
        depth = local[:, 2]
        uv = .5 - self.shift + local[:, :2] / (self.gate * np.maximum(.001, depth)[:, None])
        return uv, depth

    def blur(self, depth):
        """Thin-lens circle of confusion as a fraction of full gate width."""
        f = self.lens
        s = np.maximum(self.focus, f + .001)
        d = np.maximum(.001, depth)
        return (f / self.aperture / self.gate[:, 0]) * np.abs((s - d) / d) / (s - f)

    def bounds(self, reach, floor, margin):
        pts = np.vstack([self.c] + [self.point(i, reach, u, v)
                       for i in sorted(set([self.count - 1, *range(0, self.count, 6)]))
                       for u in (-.06, 1.06) for v in (0., 1.)])
        bot = pts.min(axis=0) - margin
        top = pts.max(axis=0) + margin
        bot[2] = floor - .116
        top[2] = min(top[2] + 3., max(12., self.c[:, 2].max() + 9.))
        return bot, top


def _array(group, attr, dtype, n):
    arr = np.empty(len(group) * n, dtype=dtype)
    group.foreach_get(attr, arr)
    return arr.reshape(-1, n) if n > 1 else arr


def _outside(lo, hi, bot, top):
    return any(hi[k] < bot[k] or lo[k] > top[k] for k in range(3))


def _overlap(obj, bot, top):
    box = obj.bound_box
    # Bounding-box coordinates are already axis aligned in object space.
    # Most campus objects only have a translation.
    mat = obj.matrix_world
    if (mat[0][0] == 1. and mat[1][1] == 1. and mat[2][2] == 1.
            and mat[0][1] == 0. and mat[0][2] == 0. and mat[1][2] == 0.):
        p = mat.translation
        return not any(box[6][k] + p[k] < bot[k] or box[0][k] + p[k] > top[k]
                       for k in range(3))
    pts = np.asarray([mat @ Vector(corner) for corner in box])
    return not _outside(pts.min(axis=0), pts.max(axis=0), bot, top)


class Surface:
    """Spatially filter each face, including faces spanning the entire box."""
    def __init__(self, bottom, top):
        self.bottom, self.top = bottom, top
        self.v, self.f = [], []
        self.count = 0

    def mesh(self, mesh, matrix):
        if not len(mesh.polygons):
            return
        pts = _array(mesh.vertices, "co", "f4", 3)
        base = np.asarray(matrix, dtype=np.float32)
        if not np.array_equal(base[:3, :3], np.eye(3)):
            pts = pts @ base[:3, :3].T
        pts += base[:3, 3]
        mask = np.zeros(len(pts), dtype="u1")
        for k in range(3):
            mask |= (pts[:, k] < self.bottom[k]).astype("u1") << (2 * k)
            mask |= (pts[:, k] > self.top[k]).astype("u1") << (2 * k + 1)
        if np.bitwise_and.reduce(mask):
            return
        starts = _array(mesh.polygons, "loop_start", "i4", 1)
        corners = _array(mesh.loops, "vertex_index", "i4", 1)
        valid = np.bitwise_and.reduceat(mask[corners], starts) == 0
        if not np.any(valid):
            return
        lens = np.diff(starts, append=len(corners))[valid]
        starts = starts[valid]
        for n in np.unique(lens):
            if n < 3:
                continue
            idx = corners[starts[lens == n, None] + np.arange(n)]
            ids, local = np.unique(idx.ravel(), return_inverse=True)
            self.f.extend((local.reshape(-1, n) + self.count).tolist())
            self.v.extend(pts[ids].tolist())
            self.count += len(ids)

    def finish(self):
        return BVHTree.FromPolygons(self.v, self.f, epsilon=.00003) if self.f else None


# Tiny flexible blades, ground litter and flat foliage do not behave as walls.
SOFT = ("sod", "sward", "lawn", "litter", "grass", "fleaf", "fallen", "leaf_",
        "dry_leaf", "grain", "crack", "riverRun", "aquaFlo", "shoretuft",
        "tuft", "treelitter", "wildflower", "flowersprig", "reed", "urn_chrysanth",
        "thu_swardfans", "far_tree_", "metro", "drip", "lotus", "sillbars")
TREES = ("ginkgo_", "green_", "red_", "willow_", "ochre_", "spruce_", "tabula",
         "courtcedar", "tree_")


class Airspace:
    """Solid faces, tree trunks and moving street users, sampled locally."""
    def __init__(self, sc, shot, floor, reach, margin):
        bot, top = shot.bounds(reach, floor, margin)
        surface = Surface(bot, top)
        masters = {}
        scattered = []
        people = []
        self.trees = []
        columns = []
        self.floor = floor
        self.shot = shot
        self.actor_paths = []
        self.actor_widths = []
        for o in sc.objects:
            if o.type == "EMPTY" and "m/s" in o and not o.hide_render:
                people.append(o)
            if o.type != "MESH" or o.get("film_pollen"):
                continue
            key = o.get("asset", "")
            if key and "instance_count" not in o:
                masters[key] = o
            if o.hide_render:
                continue
            if o.get("instance_count"):
                if not key.startswith(SOFT):
                    scattered.append(o)
                continue
            # These are volumes, particle paths, fountains or clouds.
            if ("薄尘与窗光" in o.name or o.display_type == "WIRE" or o.parent
                    or o.get("pump") or o.get("swim")):
                continue
            if _overlap(o, bot, top):
                surface.mesh(o.data, o.matrix_world)
        for o in scattered:
            key = o.get("asset", "")
            if not len(o.data.vertices) or "size" not in o.data.attributes:
                continue
            master = masters.get(key)
            tree = key.startswith(TREES)
            span = .911 if tree else min(16., float(master.get("unscaled_span", 1.))) if master else 1.
            pts = _array(o.data.vertices, "co", "f4", 3)
            mat = np.asarray(o.matrix_world)
            if not np.array_equal(mat, np.eye(4)):
                pts = pts @ mat[:3, :3].T + mat[:3, 3]
            # A trunk just outside the box may still shed into the shot.
            pad = 8.5 if tree else span * 1.78 + .791
            take = np.flatnonzero(((pts >= bot - pad) & (pts <= top + pad)).all(axis=1))
            if not len(take):
                continue
            sizes = _array(o.data.attributes["size"].data, "vector", "f4", 3)[take]
            if tree:
                for p, size in zip(pts[take], sizes):
                    radius = .344 * max(size[0], size[1])
                    columns.append((*p, radius, 6.57 * size[2]))
                    if key.startswith("ginkgo_"):
                        self.trees.append((*p, 4.48 * max(size[0], size[1]), 9.78 * size[2]))
                continue
            if not master:
                continue
            yaws = (_array(o.data.attributes["rot"].data, "vector", "f4", 3)[take, 2]
                    if "rot" in o.data.attributes else np.zeros(len(take)))
            # Fixed campus instancers have only a Z rotation. Use enclosing
            # boxes for the large repeated benches, hedges, seats, bikes, etc.
            lo = np.asarray(master.bound_box[0])
            hi = np.asarray(master.bound_box[6])
            for p, size, yaw in zip(pts[take], sizes, yaws):
                ext = np.abs((hi - lo) * size)
                if ext[2] < .086 or max(ext) < .292:
                    continue
                wx, wy = ((hi + lo) * size)[:2] * .5
                x = p[0] + wx * cos(yaw) - wy * sin(yaw)
                y = p[1] + wy * cos(yaw) + wx * sin(yaw)
                z = p[2] + min(lo[2] * size[2], hi[2] * size[2])
                r = .501 * np.linalg.norm(ext[:2])
                if r > 2.8 and min(ext[:2]) < .6 * r:
                    # Long barriers are better represented by their faces.
                    matrix = np.asarray([[cos(yaw), -sin(yaw), 0., p[0]],
                                         [sin(yaw), cos(yaw), 0., p[1]],
                                         [0., 0., 1., p[2]], [0., 0., 0., 1.]])
                    matrix[:3, :3] *= size
                    surface.mesh(master.data, matrix)
                elif r <= 4.:
                    columns.append((x, y, z, r, ext[2]))
        self.face_count = len(surface.f)
        self.bvh = surface.finish()
        self.columns = np.asarray(columns, dtype=float).reshape(-1, 5)
        self.trees = np.asarray(self.trees, dtype=float).reshape(-1, 5)
        for person in people:
            curves = channels(person)
            anchors = np.asarray([position(curves, person, int(f)) for f in shot.frames[::8]])
            speed = float(person["m/s"])
            guard = 2. + .39 * speed
            if _outside(anchors.min(axis=0) - guard, anchors.max(axis=0) + guard, bot, top):
                continue
            self.actor_paths.append([position(curves, person, int(f)) for f in shot.frames])
            self.actor_widths.append(.461 if speed < 2.24 else .95 if speed < 6.7 else 2.71)
        self.actor_paths = np.asarray(self.actor_paths)
        self.actor_widths = np.asarray(self.actor_widths)

    def blocked(self, origin, target, margin):
        if not self.bvh:
            return False
        direction = Vector(target - origin)
        length = direction.length
        if length <= margin:
            return False
        hit = self.bvh.ray_cast(Vector(origin), direction.normalized(), length - margin)
        return hit[0] is not None

    def behind_trunk(self, origin, target):
        """Occlusion by native instancer trunks and other upright fixtures."""
        if not len(self.columns):
            return False
        diff = target - origin
        axis = diff[:2]
        q = self.columns
        t = ((q[:, :2] - origin[:2]) @ axis) / max(1.e-8, np.dot(axis, axis))
        delta = origin + t[:, None] * diff - q[:, :3]
        covered = ((t > .001) & (t < .999) & (delta[:, 2] > 0.)
                   & (delta[:, 2] < q[:, 4])
                   & ((delta[:, :2] ** 2).sum(axis=1) < q[:, 3] ** 2))
        return bool(np.any(covered))

    def support(self, xy):
        """Find an actual horizontal surface close to the supplied floor."""
        if not self.bvh:
            return None
        hit = self.bvh.ray_cast(Vector((xy[0], xy[1], self.floor + .449)), (0., 0., -1.), .701)
        if hit[0] is not None and abs(hit[1].z) > .989:
            return float(hit[0].z)
        return None

    def landing_height(self, track, reference):
        """Account for tiny steps between adjacent paving slabs.

        A film blade can touch two differently bedded stones, even when a
        vertical ray through the centroid detects just the lower one. Cover
        both the spread fan and the short tangential skid after first touch.
        """
        if not self.bvh:
            return reference
        index = np.flatnonzero(track.xyz[:, 2] < reference + .05)
        if not len(index):
            return reference
        j = int(index[0])
        xy = track.xyz[j, :2]
        v = (xy - track.xyz[max(0, j - 2), :2]) * 24.
        height = reference
        for t in (0., .079):
            mid = xy + v * t
            for dx in np.linspace(-1.38, 1.38, 9):
                for dy in np.linspace(-1.38, 1.38, 9):
                    z = self.support(mid + track.radius * np.asarray((dx, dy)))
                    if z is not None and abs(z - reference) < .006:
                        height = max(height, z)
        return height

    def test(self, xyz, radius, anchor, floor, thin=False):
        """Return one rejection reason, or None for a clear shot."""
        ix = anchor - self.shot.start
        if (self.blocked(self.shot.c[ix], xyz[ix], radius)
                or self.behind_trunk(self.shot.c[ix], xyz[ix])):
            return "occluded"
        if len(self.columns):
            p = self.columns
            ds = xyz[None, :, :] - p[:, None, :3]
            overlap = ((ds[:, :, 2] > -radius) & (ds[:, :, 2] < p[:, 4:5] + radius)
                       & ((ds[:, :, :2] ** 2).sum(axis=2) < (p[:, 3:4] + radius) ** 2))
            if np.any(overlap):
                return "trunk or fixture"
        if len(self.actor_paths):
            ds = xyz[None, :, :] - self.actor_paths
            near = ((ds[:, :, 2] > -radius) & (ds[:, :, 2] < 2.11 + radius)
                    & ((ds[:, :, :2] ** 2).sum(axis=2) < (self.actor_widths[:, None] + radius) ** 2))
            if np.any(near):
                return "traffic"
        if self.bvh:
            if thin:
                for p, q in zip(xyz[:-1], xyz[1:]):
                    if self.blocked(p, q, 0.):
                        return "thin crossing"
            else:
                speed = np.linalg.norm(np.diff(xyz, axis=0), axis=1)
                for p, step in zip(xyz, np.r_[speed, 0.]):
                    r = radius + .5 * step
                    hit = self.bvh.find_nearest(Vector(p), r)
                    if hit[0] is not None:
                        if abs(hit[1].z) > .989 and abs(hit[0].z - floor) < .004:
                            continue
                        return "solid"
        return None
