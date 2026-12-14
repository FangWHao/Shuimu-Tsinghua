"""Take D01, ReedPearl. Autumn lotus in the western pool.

The top of a Nelumbo blade and the vascular pipes already exist in the
source mesh. Match their spatial signals in resting coordinates so the
motion keys can bend a stain, a vein and its transmitted shadow together.
Only the two prototypes seen at macro scale are finished this way.
"""
from math import cos, sin, sqrt, tau

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from film_academy_finish import Surface, _layout


REST = 'Reed • material point'
LUMEN = 'Reed • vascular bed'
FIBRES = 'Reed • petiole fibres'


def _array(collection, field, width, dtype='f4'):
    arr = np.empty((len(collection), width), dtype=dtype)
    collection.foreach_get(field, arr.ravel())
    return arr


def _vector(mesh, name, array):
    field = mesh.attributes.new(name, 'FLOAT_VECTOR', 'POINT')
    field.data.foreach_set('vector', np.ascontiguousarray(array, dtype='f4').reshape(-1))


def _frames(mesh):
    return [_array(key.data, 'co', 3) for key in mesh.shape_keys.key_blocks]


def _surface_points(mesh, frames):
    p = frames[0].copy()
    for key, shape in zip(mesh.shape_keys.key_blocks[1:], frames[1:]):
        p += key.value * (shape - frames[0])
    return p


def _smooth_hook(obj, shapes):
    """Ease two discontinuities where the dry stalk becomes a hook.

    In this mesh a 38-section stalk meets a 29-section sheath. Both have
    thirteen points per section. Move attached splinters by their nearest
    length along the stem, never a slice in Z. Keep the boat-shaped tip
    and submerged root. Every shape key receives the same small correction.
    """
    rest = shapes[0]
    base = rest[2982:3476].reshape(38, 13, 3).mean(axis=1)
    tip = rest[4447:4824].reshape(29, 13, 3).mean(axis=1)
    if obj['aqua_lamina'][0] != 6831 or np.linalg.norm(base[-1] - tip[0]) > .0004:
        raise ValueError('Unexpected petiole layout in ReedPearl')
    line = np.vstack((base[:-1], (base[-1] + tip[0]) * .5, tip[1:])).astype(float)
    lengths = np.linalg.norm(np.diff(line, axis=0), axis=1)
    arc = np.r_[0., np.cumsum(lengths)]
    arc -= arc[len(base)-1]
    distances = np.linspace(-.015, .015, 13)
    weight = np.exp(-.5*(distances/.0069)**2)
    sample = arc[:, None] + distances
    soft = np.stack([np.interp(sample, arc, axis) @ weight / weight.sum() for axis in line.T], 1)
    # Preserve the broader buckle that carries the dried remnant.
    envelope = np.clip((arc+.091)/.082, 0., 1.) * np.clip((arc[-1] - arc)/.026, 0., 1.)
    movement = (soft-line) * (.807*envelope[:, None])
    mesh = obj.data
    uvw = np.zeros_like(rest)
    ids = np.r_[2982:3752, 4447:6831]
    pts = rest[ids].astype(float)
    best = np.full(len(pts), 1.e9)
    along = np.zeros(len(pts))
    diff = np.zeros_like(pts)
    shift = np.zeros_like(pts)
    for j, length in enumerate(lengths):
        v = line[j+1] - line[j]
        f = np.clip(((pts-line[j]) @ v) / (length*length), 0., 1.)
        offset = pts - line[j] - f[:, None]*v
        d2 = np.sum(offset*offset, axis=1)
        keep = d2 < best
        best[keep] = d2[keep]
        diff[keep] = offset[keep]
        along[keep] = arc[j] + f[keep]*length
        shift[keep] = movement[j] + f[keep, None]*(movement[j+1]-movement[j])
    # A thin crushed cross-section used to end abruptly at the thick
    # outer bark of the hook. Continue a little more rind over this bend.
    fat = np.where(ids < 3752, .185, -.027) * np.exp(-.5*(along/.018)**2)
    fat += .093*np.exp(-.5*((along-.085)/.019)**2)
    shift += diff * fat[:, None]
    delta = shift * np.clip((.017 - np.sqrt(best))/.008, 0., 1.)[:, None]
    for block, values in zip(mesh.shape_keys.key_blocks, shapes):
        values[ids] += delta
        block.data.foreach_set('co', values.ravel())
    mesh.vertices.foreach_set('co', rest.ravel())
    # Two radial distances and a length in metres follow the curve.
    uvw[ids, :2] = diff[:, :2]
    uvw[ids, 2] = along + .995
    _vector(mesh, FIBRES, uvw)
    mesh.update()
    return float(np.max(np.linalg.norm(delta, axis=1)))


def _bundles(obj, rest):
    """Optical thickness follows the actual central and branching pipes."""
    start, columns, _ = obj['aqua_lamina']
    rows = len(obj['aqua_radii'])
    mesh = obj.data
    dry = obj.get('asset') == 'pad39'
    names = ('693c19', '96612b', 'b58243') if dry else ('e5c661', 'bfa04f', 'e2cb7a')
    slots = {mesh.materials.find('aqua_' + tone + '_rib') for tone in names}
    end = start + 1 + rows*columns
    faces = [p.vertices[:] for p in mesh.polygons if p.material_index in slots and p.vertices[0] >= end]
    ids, remap = np.unique(np.fromiter((i for face in faces for i in face), dtype=np.int32), return_inverse=True)
    if not len(ids):
        raise ValueError('Missing botanical vein network')
    # This tree is the embedded veins only. The membrane can fold much
    # closer to itself than the distance between adjacent primary ribs.
    tree = BVHTree.FromPolygons(rest[ids].tolist(), [tuple(f) for f in _remap(faces, remap)])
    grid = rest[start+1:end]
    gap = np.fromiter((_distance(tree, pt) for pt in grid), dtype='f4', count=len(grid))
    attr = np.zeros_like(rest)
    radius = gap / (.00203 if dry else .00262)
    attr[start+1:end, 0] = np.exp(-radius**1.43)
    attr[start+1:end, 1] = np.exp(-gap / (.0059 if dry else .0078))
    # This is a true surface coordinate, including precise hole margins.
    oxidative = _array(mesh.attributes['Oxidation'].data, 'value', 1).reshape(-1)
    attr[:, 2] = np.clip(oxidative, 0., 1.)
    _vector(mesh, LUMEN, attr)
    _vector(mesh, REST, rest)
    return len(faces), int(np.count_nonzero(gap < .003))


def _distance(tree, point):
    d = tree.find_nearest(Vector(point), .018)[3]
    return .021 if d is None else d


def _remap(faces, indices):
    a = 0
    for face in faces:
        b = a + len(face)
        yield indices[a:b].tolist()
        a = b


def _beads(sc, obj, cloud, shapes):
    """Do not leave a drop attached to a point inside a cut-out.

    film_pond8 stores an attachment index. More than one point on the
    original grid can have no incident faces after the tears have opened.
    Use only an intact six-triangle vertex with room for the whole foot.
    """
    drops = [o for o in sc.objects if 'leaf_vertex' in o]
    if not drops:
        return []
    mesh = obj.data
    count = _array(mesh.loop_triangles, 'vertices', 3, 'i4')
    degree = np.bincount(count.reshape(-1), minlength=len(mesh.vertices))
    if all(degree[o['leaf_vertex']] >= 5 for o in drops):
        return []
    start, cols, _ = obj['aqua_lamina']
    size = cols * len(obj['aqua_radii'])
    posed = _surface_points(mesh, shapes)
    def matrix(i):
        return cloud.matrix_world @ Matrix.LocRotScale(
            cloud.data.vertices[i].co, Euler(cloud.data.attributes['rot'].data[i].vector),
            cloud.data.attributes['size'].data[i].vector)
    first = drops[0]
    witness = Vector(posed[first['leaf_vertex']])
    index = min(range(len(cloud.data.vertices)),
                key=lambda i: (matrix(i) @ witness - first.matrix_world.translation).length)
    transform = np.array(matrix(index))
    rotation, centre = transform[:3, :3], transform[:3, 3]
    vertices = posed @ rotation.T + centre
    if np.linalg.norm(vertices[first['leaf_vertex']] - np.asarray(first.matrix_world.translation)) > .0003:
        raise ValueError('Cannot locate the original dew-bearing lotus')
    leaf = vertices[start+1:start+1+size]
    grid = leaf.reshape((-1, cols, 3))
    normal = np.cross(np.gradient(grid, axis=0), np.roll(grid, -1, axis=1)-np.roll(grid, 1, axis=1))
    normal = normal.reshape((-1, 3))
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1.e-14)
    normal[normal[:, 2] < 0] *= -1.
    idx = np.arange(start+1, start+1+size)
    full = degree[idx] == 6
    towards = np.asarray(sc.camera.matrix_world.translation) - leaf
    cosine = np.sum(towards*normal, axis=1) / np.maximum(np.linalg.norm(towards, axis=1), 1.e-8)
    usable = full & (normal[:, 2] > .828) & (cosine > .14)
    rim = leaf[(degree[idx] > 0) & (degree[idx] < 6)]
    corrections = []
    for drop in drops:
        old = drop['leaf_vertex']
        if degree[old] >= 5:
            continue
        radius = max(drop.scale)
        nearest = np.linalg.norm(leaf - vertices[old], axis=1)
        allow = usable & (nearest < .027)
        for other in drops:
            if other != drop:
                allow &= np.linalg.norm(leaf - vertices[other['leaf_vertex']], axis=1) > (
                    radius + max(other.scale) + .0021)
        candidate = np.flatnonzero(allow)
        selected = next(i for i in candidate[np.argsort(nearest[candidate])]
                        if np.min(np.linalg.norm(rim-leaf[i], axis=1)) > radius*1.51)
        v = int(idx[selected])
        # Preserve the same relative shape-key drivers and time channels.
        a = rotation @ shapes[0][v] + centre
        f = rotation @ (shapes[1][v] - shapes[0][v])
        g = rotation @ (shapes[2][v] - shapes[0][v])
        for curve in drop.animation_data.drivers:
            if curve.data_path == 'location':
                c = curve.array_index
                curve.driver.expression = f'{a[c]:.11f}+f*({f[c]:.11f})+g*({g[c]:.11f})'
        drop['lotus_previous_anchor'] = int(old)
        drop['leaf_vertex'] = v
        drop.rotation_quaternion = Vector(normal[selected]).to_track_quat('Z', 'Y')
        corrections.append((old, v, round(1000*nearest[selected], 2)))
    return corrections


class Petiole(Surface):
    def channel(self, key):
        at = self.N('Attribute', 0, 0, key)
        at.attribute_name = key
        return at.outputs['Vector']

    def bind_patterns(self):
        # Both original noise fields in world space and those in object
        # space used the deformed hit position. Key the pores to the leaf.
        mat = self.mat
        links = mat.node_tree.links
        edges = list(links)
        rest = self.channel(REST)
        world = self.N('VectorTransform', 0, 0, 'Undeformed stand and leaf')
        world.vector_type = 'POINT'
        world.convert_from = 'OBJECT'
        world.convert_to = 'WORLD'
        self.C(world, 0, rest)
        for link in edges:
            node = link.from_node
            if node.type == 'TEX_COORD' and link.from_socket.name == 'Object':
                links.new(rest, link.to_socket)
            elif node.type == 'NEW_GEOMETRY' and link.from_socket.name == 'Position' and (
                    link.to_node.type == 'TEX_NOISE'):
                links.new(world.outputs[0], link.to_socket)
        return rest

    def leaf(self, coord, dry):
        m, b = self.math, self.band
        core, fringe, torn = self.split(self.channel(LUMEN))
        # Transmitted light is warm through the attenuated interveinal
        # tissue. Brown lips at real holes stay thicker and absorb light.
        silk = self.noise(coord, 39.6, 3, 'Fine thickness variation', .613)
        age = self.noise(coord, 8.53, 3, 'Uneven desiccation', .536)
        papery = m('MULTIPLY', b(silk, .28, .687), b(age, .199, .685))
        papery = m('MULTIPLY', papery, b(torn, .11, .88, 1., .057))
        papery = m('MULTIPLY', papery, b(fringe, .073, .791, 1., .18))
        hue = (1.014, .95, .892) if dry else (.834, 1.094, .914)
        self.dye(hue, b(fringe, .12, .841, .07, .812))
        self.dye((1.197, 1.181, 1.023) if not dry else (1.094, 1.063, 1.02), core)
        self.dye((.773, .831, .843), m('MULTIPLY', torn, b(silk, .32, .672)))
        self.dye((1.13, 1.065, .943), papery)
        # The veins stand proud of the sheet on one face and recede
        # on the other. Keep their small raised lips close to the tubes.
        self.bump(core, .139 if dry else .194, .00076, 'Vascular ridge')
        thin = self.mat.node_tree.nodes['Thin epidermis']
        old = self.upstream(thin, 0)
        value = m('MULTIPLY_ADD', papery, .134 if dry else .172, old)
        value = m('MULTIPLY', value, b(core, .123, 1., 1., .639))
        self.C(thin, 0, m('MINIMUM', value, .577 if dry else .763))
        back = self.mat.node_tree.nodes['Leaf transmission']
        original = self.upstream(back, 0)
        amber = self.mult(self.cm, (1.388, 1.245, 1.092) if dry else (1.604, 1.512, .99))
        self.C(back, 0, self.mix(original, amber, .582))
        if not dry:
            wax = b(age, .27, .691)
            self.C(self.bs, 'Coat Weight', m('MULTIPLY', b(wax, .07, .954, .269, .104),
                                             b(torn, .064, .756, 1., .291)))
            self.C(self.bs, 'Coat Roughness', b(silk, .296, .779, .262, .463))
            self.r = self.mix(self.r, b(silk, .257, .65, .363, .736), .317)

    def stalk(self):
        m, b = self.math, self.band
        measure = self.channel(FIBRES)
        _, _, length = self.split(measure)
        active = b(length, .315, .445)
        fibres = self.noise(self.vec('MULTIPLY', measure, (578., 649., 18.)),
                            1., 2, 'Fibrous cortical ridges', .283)
        checks = self.noise(self.vec('MULTIPLY', measure, (33., 37., 73.)),
                            1., 2, 'Split outer rind')
        self.dye(b(fibres, .253, .714, .597, 1.473), active)
        exposed = m('MULTIPLY', active, b(checks, .49, .758))
        self.cm = self.mix(self.cm, (.379, .229, .093), m('MULTIPLY', exposed, .372))
        self.r = self.mix(self.r, b(checks, .236, .692, .452, .757), active)
        self.bump(m('MULTIPLY', fibres, active), .253, .00055)

    def finish(self, source, dry):
        coord = self.bind_patterns()
        if source.endswith(('_dry', '_turn')):
            self.leaf(coord, dry)
        elif not dry and source in ('aqua_6e4726_petal', 'aqua_80672e_petal', 'aqua_b29753_petal'):
            self.stalk()
        elif source.endswith('_rib'):
            # The amber bundles should have a muted lower side instead
            # of becoming constant bright outlines in a backlit view.
            self.dye((.928, .912, .874))
            self.dye(self.band(self.noise(coord, 86., 2), .28, .71, .864, 1.089))
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        if self.nor is not None:
            self.C(self.bs, 'Normal', self.nor)
        _layout(self.mat.node_tree)


def _crosswash():
    """Two small refracted waves on the approach to the stems.

    The sun already sees a complete moving surface. Fold a weak crossing
    component into the existing height input. Anchor phase at the west
    bed, with the original seconds output.
    """
    water = bpy.data.materials['water']
    s = Surface(water, 'D01', Matrix.Identity(4))
    m, b = s.math, s.band
    nodes = water.node_tree.nodes
    bump = nodes['Moving water • millimetre deflection']
    clock = nodes['Seconds'].outputs[0]
    p = s.vec('SUBTRACT', s.p, (-476.28, 119.71, -.687))
    x, y, _ = s.split(p)
    footprint = b(m('MULTIPLY_ADD', x, x, m('MULTIPLY', y, y)), 2.5, 31., 1., 0.)
    course = s.vec('SUBTRACT', p, s.vec('SCALE', (.071, -.031, 0.), clock))
    bend = s.noise(course, 1.653, 2, 'Wave refraction in the shoal')
    fan = s.noise(course, 3.727, 2, 'Broken trains below the pads')
    field = s.upstream(bump, 'Height')
    for theta, length, height, signal in ((1.984, .129, .000166, bend), (2.896, .088, .000093, fan)):
        k = tau/length
        omega = sqrt(9.81*k + .000072*k**3)
        dot = m('MULTIPLY_ADD', x, cos(theta), m('MULTIPLY', y, sin(theta)))
        phase = m('MULTIPLY_ADD', signal, 6.176, m('MULTIPLY', dot, k))
        wave = m('SINE', m('MULTIPLY_ADD', clock, -omega, phase))
        gain = m('MULTIPLY', footprint, b(fan, .186, .807, height*.23, height))
        field = m('MULTIPLY_ADD', wave, gain, field, label='Crossing the western lotus bed')
    s.C(bump, 'Height', field)
    _layout(water.node_tree)


def add(sc, cam, spec):
    if spec['key'] != 'D01' or sc.get('lotus146'):
        return
    initial = sc.frame_current
    sc.frame_set(spec['start']+62)
    bpy.context.view_layer.update()
    report = []
    for asset in ('pad25', 'pad39'):
        obj = next(o for o in sc.objects if o.get('asset') == asset and o.data.polygons)
        mesh = obj.data
        frames = _frames(mesh)
        if asset == 'pad25':
            shift = _smooth_hook(obj, frames)
            cloud = next(o for o in sc.objects if o.get('asset') == asset and o.get('instance_count'))
            drops = _beads(sc, obj, cloud, frames)
        stats = _bundles(obj, frames[0])
        for i, mat in enumerate(list(mesh.materials)):
            if not mat.name.endswith(('_petal', '_turn', '_dry', '_rib')):
                continue
            finish = mat.copy()
            finish.name = mat.name + '.lotus146.' + asset
            finish['lotus146'] = asset
            Petiole(finish, 'D01', Matrix.Identity(4)).finish(mat.name, asset == 'pad39')
            mesh.materials[i] = finish
        report.append((asset, stats))
    _crosswash()
    sc.frame_set(initial)
    sc['lotus146'] = True
    print('RIVER146 D01', report, 'maximum stem correction mm', round(shift*1000, 3),
          'reseated droplets', drops, flush=True)
