"""L01 only. Take-scale pond reflections and ground cover, in survey metres.

Runs after film_grasslight. The shore field is rasterised once from existing
mesh boundaries in the open scene. Nothing is written to the asset library.
"""
import bpy
import numpy as np
from film_grasslight import Grass


# L01's complete flight, with margin. The near-ground surface-fields crop ends
# at easting -1230, *inside* two of the Yuanmingyuan ponds.
WEST, SOUTH = -2496., -1216.
STEP, W, H = 3., 1344, 1280


def _pond_underlay(sc):
    # The western tile ends at -1492 m. Along one part of Yuanmingyuan's
    # northern basin neither of the two surface meshes reaches the joint, so
    # the viewer sees the bottom at -1.944 m. Use the existing bed triangles,
    # including their island cutouts, just under the normal -0.687 m surface.
    bed = sc.objects.get('池底与石砌岸墙')
    water = bpy.data.materials.get('water')
    if not bed or not water:
        return 0
    mud = bed.data.materials.find('mud')
    if mud < 0:
        return 0
    vertices, indices, faces, cut = [], {}, [], []
    world = bed.matrix_world.copy()
    for face in bed.data.polygons:
        centre = world @ face.center
        if face.material_index != mud:
            # The two open inlets have a 337 mm stone wall just where the
            # neighbouring survey tile begins. Only the long, straight cut
            # faces coincide with this meridian. Keep island and bank masonry.
            if 700 < centre.y < 1100 and abs(centre.x + 1492.) < .34:
                p = [world @ bed.data.vertices[i].co for i in face.vertices]
                if (max(abs(v.x + 1492.) for v in p) < .34 and
                        max(v.y for v in p) - min(v.y for v in p) > 75.):
                    cut.append(face.index)
            continue
        if centre.x >= -810 or not 500 < centre.y < 1200:
            continue
        triangle = []
        for i in face.vertices:
            if i not in indices:
                point = world @ bed.data.vertices[i].co
                # A small underlap accounts for the different elevations
                # of the outer sheet (+0.027 m) and the garden pond.
                if point.x < -1492. and 700 < point.y < 1100:
                    point.x -= 1.20
                indices[i] = len(vertices)
                vertices.append((point.x, point.y, -.724))
            triangle.append(indices[i])
        faces.append(triangle)
    if faces and cut:
        import bmesh
        local = bed.data.copy()
        bm = bmesh.new()
        bm.from_mesh(local)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in cut], context='FACES')
        bm.to_mesh(local)
        bm.free()
        bed.data = local
        print('L01 inlet join faces', len(cut), flush=True)
    if faces:
        mesh = bpy.data.meshes.new('Yuanmingyuan • continuous pond surface')
        mesh.from_pydata(vertices, [], faces)
        mesh.materials.append(water)
        mesh.update()
        sc.collection.objects.link(bpy.data.objects.new('L01 • 西侧衔接水面', mesh))
    return len(faces)


def _outline(obj):
    mesh = obj.data
    loops = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get('edge_index', loops)
    edges = np.empty((len(mesh.edges), 2), np.int32)
    mesh.edges.foreach_get('vertices', edges.ravel())
    edges = edges[np.bincount(loops, minlength=len(edges)) == 1]
    pos = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', pos.ravel())
    M = np.asarray(obj.matrix_world, dtype=np.float32)
    p = pos @ M[:2, :3].T + M[:2, 3]
    p -= (WEST, SOUTH)
    p /= STEP
    segments = p[edges]
    # This straight edge is the tile cut shared by the two sheets of water.
    # Treating it as a real bank would produce a line of reeds across the pond.
    if mesh.materials[0].name.partition('.')[0] in ('water', 'remotewater'):
        cut = np.all(np.abs(segments[:, :, 0] * STEP + WEST + 1492.) < 1.41, axis=1)
        north = np.min(segments[:, :, 1], axis=1) * STEP + SOUTH
        segments = segments[~(cut & (north > 520.) & (north < 1100.))]
    return segments


def _distance(outlines, span):
    # Rasterise sub-texel samples and minimise squared distance independently
    # along the two axes. Distances saturate at 'span' grid cells.
    dist = np.full((H, W), span * span, dtype=np.float32)
    for segments in outlines:
        a = segments[:, 0]
        d = segments[:, 1] - a
        n = np.maximum(1, np.ceil(np.max(np.abs(d), axis=1) * 2).astype(int))
        u = (np.arange(n.sum()) - np.repeat(n.cumsum() - n, n)) / np.repeat(n, n)
        xy = np.repeat(a, n, axis=0) + np.repeat(d, n, axis=0) * u[:, None]
        x, y = np.floor(xy).astype(int).T
        ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
        dist[y[ok], x[ok]] = 0
    for axis in (1, 0):
        dst = dist.swapaxes(0, axis)
        src = dst.copy()
        for i in range(1, span):
            np.minimum(dst[:-i], src[i:] + i * i, out=dst[:-i])
            np.minimum(dst[i:], src[:-i] + i * i, out=dst[i:])
    return np.sqrt(dist, out=dist) / span


def _map(sc):
    # Only the coarse footprint polygons. The subdivided grass mesh also
    # contains holes for the paving and is inappropriate for pond boundaries.
    groups = ([], [], [])
    layer = {'water': 0, 'remotewater': 0, 'meadow': 1, 'shadegrass': 2}
    for o in sc.objects:
        if o.type != 'MESH' or o.hide_render:
            continue
        mesh = o.data
        if len(mesh.materials) != 1 or not mesh.materials[0]:
            continue
        k = mesh.materials[0].name.partition('.')[0]
        if k in layer and len(mesh.polygons) and len(mesh.vertices) < 12000:
            groups[layer[k]].append(_outline(o))
    rgba = np.ones((H, W, 4), dtype=np.float32)
    for i, (shapes, span) in enumerate(zip(groups, (16, 6, 8))):
        if shapes:
            rgba[:, :, i] = _distance(shapes, span)
    im = bpy.data.images.new('L01 • water / lawn / woodland distance', W, H,
                             alpha=False, float_buffer=False, is_data=True)
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    print('L01 outlines', [sum(map(len, g)) for g in groups], flush=True)
    return im


class Air(Grass):
    def field_channels(self, image, origin, scale, title):
        n = self.N('TexImage', 0, 0, title)
        n.image = image
        n.extension = 'EXTEND'
        p = self.vec('ADD', self.p, origin)
        self.C(n, 'Vector', self.vec('MULTIPLY', p, scale))
        return self.split(n.outputs[0])

    def banks(self, image):
        return self.field_channels(image, (-WEST, -SOUTH, 0.),
                                   (1 / (STEP * W), 1 / (STEP * H), 0.),
                                   'Local banks and verges • metres')

    def water(self, image, cover, spec, fps):
        # A single dielectric response on both sides of the survey boundary.
        # At this altitude the subpixel waves belong in the roughness, while
        # the longer waves and the shadow of the actual banks remain resolved.
        m, b, n, v, C = self.math, self.band, self.noise, self.vec, self.C
        edge = self.banks(image)[0]
        shore = b(edge, .03, .49, 1., 0.)
        breeze = n(v('MULTIPLY', self.p, (.42, 1.3, 1.)), .016, 3.7,
                   'Wind and shelter', .23)
        shade = n(self.p, .0127, 3.4, 'Broad variation in suspended sediment', .34)
        reed = n(self.p, .076, 3.4, 'Small groups of reeds and floating leaves', .31)
        leaf = b(m('MULTIPLY_ADD', reed, .61, m('MULTIPLY', shade, .39)), .378, .638)
        mat = m('MULTIPLY', shore, b(leaf, .30, .83, .016, .79))
        if cover:
            # Reuse the scene's 12 m land-cover index for partially vegetated
            # water, keeping open holes within the patches.
            trees, _, water = self.field_channels(
                cover, (24576., 24576., 0.), (1 / 49152., 1 / 49152., 0.),
                'Wetland cover • Sentinel-2')
            mix = m('MULTIPLY', b(trees, .31, .94), b(water, .04, .49, 1., 0.))
            mat = m('MAXIMUM', mat, m('MULTIPLY', mix, b(leaf, .21, .82, .052, .82)))
        clear = self.mix('20322e', '304742', b(shade, .31, .71))
        column = self.mix(clear, '424c33', m('MULTIPLY', shore, .31))
        fronds = self.mix('303d29', '605a35', b(reed, .329, .683))
        col = self.mix(column, fronds, mat, label='Open water between leaf beds')
        col = self.mult(col, (.59, .63, .64), b(edge, .015, .178, 1., 0.))
        gust = b(breeze, .316, .677)
        rough = m('MULTIPLY_ADD', mat, .31, b(gust, .0, 1., .049, .166))
        # Subtle movement across the whole five-second take. There is no
        # camera-dependent noise, nor a phase reset between rendered frames.
        drift = self.N('CombineXYZ', 0, 0, 'Wind drift • metres')
        for t in (0, spec['count'] - 1):
            for j, speed in enumerate((.19, -.35)):
                C(drift, j, speed * t / fps)
                drift.inputs[j].keyframe_insert('default_value', frame=spec['start'] + t)
        co = v('ADD', self.p, drift.outputs[0])
        chop = n(v('MULTIPLY', co, (.61, 1.81, 1.)), .113, 2.5, 'Surface undulation', .16)
        self.nor = None
        self.bump(chop, b(gust, 0., 1., .24, .66), .123, 'Wind across sheltered water')
        bs = self.N('BsdfPrincipled', 0, 0, 'Daylight reflected off the water')
        C(bs, 'IOR', 1.333)
        C(bs, 'Specular IOR Level', b(mat, 0., 1., .50, .15))
        C(bs, 'Roughness', rough)
        C(bs, 'Normal', self.nor)
        C(bs, 'Base Color', col)
        C(self.out, 'Surface', bs.outputs[0])

    def ground(self, image, pitch):
        m, b, n, v = self.math, self.band, self.noise, self.vec
        old = self.upstream(self.bs, 'Base Color')
        # Retain the existing small-scale grass response and the different
        # mowing patterns. At 2–4 m per pixel the moisture structure still reads.
        swale = n(v('MULTIPLY', self.p, (.78, 1.14, .3)), .019, 4.3,
                  'Irrigation and drainage', .42, r=.579)
        patch = n(self.p, .083, 3.7, 'Sparse roots / seed heads', .24)
        dry = b(m('MULTIPLY_ADD', swale, .69, m('MULTIPLY', patch, .31)), .375, .643)
        if pitch:
            tint = self.mix((.752, .765, .689), (1.042, .934, .798), dry)
            col = self.mult(old, tint, .75)
        else:
            shade = self.k == 'shadegrass'
            meadow = self.k == 'meadow'
            remote = self.k == 'remote'
            bank, lawn, wood = self.banks(image)
            verge = b(wood if shade else lawn, .0, .62, 1., 0.)
            wet = b(bank, .014, .556, 1., 0.)
            lo = (.52, .51, .54) if remote else (.58, .607, .804)
            hi = (1.313, .895, .78) if remote else (1.197, .96, 1.11)
            col = self.mult(old, self.mix(lo, hi, dry))
            if remote:
                mixed = self.mix('324322', '766232', dry)
            else:
                mixed = self.mix('2f3c26' if shade else '35482b',
                                 '5b5434' if shade else '716240', dry)
            col = self.mix(col, mixed, .348 if meadow else .258)
            if shade or meadow:
                margin = m('MULTIPLY', verge, b(patch, .286, .669, .0, .29))
                col = self.mix(col, '493d27' if shade else '66512e', margin)
            col = self.mult(col, (.537, .632, .698), wet)
            if remote:
                # Select mapped vegetation *before* illumination/soil grading.
                # This keeps transport routes, yards and the indexed water intact.
                district = next((x for x in self.n.ns if x.type == 'TEX_IMAGE'
                                 and x.image and x.image.name.startswith('district')), None)
                if not district:
                    return
                red, green, blue = self.split(district.outputs[0])
                grass = m('MULTIPLY', b(m('SUBTRACT', green, red), .008, .043),
                          b(m('SUBTRACT', green, blue), .012, .057))
                col = self.mix(old, col, grass, label='Unpaved vegetation only')
        self.C(self.bs, 'Base Color', col)


def add(sc, cam, spec):
    if spec['key'] != 'L01' or sc.get('L01_water_and_ground'):
        return
    print('L01 western pond faces', _pond_underlay(sc), flush=True)
    image = _map(sc)
    cover = next((i for i in bpy.data.images if i.name.startswith('basin-index')), None)
    counts = [0, 0, 0]
    for mat in bpy.data.materials:
        name = mat.name.partition('.')[0]
        water = name in ('water', 'remotewater')
        pitch = '_athgrass' in name or name in ('turf', 'turf2')
        if not (water or pitch or name in ('grass', 'meadow', 'shadegrass', 'remote')):
            continue
        if not mat.users or not mat.node_tree:
            continue
        s = Air(mat)
        if water:
            s.water(image, cover, spec, sc.render.fps / sc.render.fps_base)
        else:
            s.ground(image, pitch)
        s.arrange()
        counts[0 if water else 2 if pitch else 1] += 1
    sc['L01_water_and_ground'] = 1
    print('L01 ponds / grass / sports', counts, 'cover', bool(cover), flush=True)
