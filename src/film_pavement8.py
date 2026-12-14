"""Exterior pedestrian finishes for selected takes, evaluated in metres.

Append after the other interludes. Only selected ground polygons receive a
working material copy. The street, joints, painted markings, architecture and
original shaders are retained. No scene or asset files are written here.
"""
from math import cos, sin, radians

import bpy
import numpy as np

from film_grasslight import Grass


SHOTS = frozenset(('B02', 'B03', 'C01', 'E02', 'J04', 'K02', 'K04', 'K05', 'K06', 'K08'))
AXES = 'Pavement station • metres'
GENERIC = {
    '建筑散水与场前硬地': {'concrete': 'cast'},
    '主干路人行道': {'court': 'walk'},
    '人行步道': {'court': 'walk'},
    '广场铺地': {'court': 'walk'},
    '道路 • 侧石与排水边带': {'granite': 'kerb', 'plinth': 'kerb'},
}
GATE = {'二校门 • 石铺及防撞墩': {'court': 'walk'}}
EXTRA = {
    'B02': GATE, 'B03': GATE,
    'C01': {'临河铺装 | 连续找坡与嵌边': {
        'riverdust': 'river', 'rivergrey': 'river', 'riverwarm': 'river',
        'riverrepair': 'river', 'paverim': 'lip', 'pavemist': 'lip',
        'paveink': 'strip'}},
    'E02': {'主楼广场 | 石材分仓与修补带': {
        'mainext_paving': 'square', 'mainext_inlay': 'strip'}},
    'J04': {'李文正馆 | 北门方格广场与灯柱': {
        'court': 'walk', 'stone': 'block', 'rosebrick': 'block',
        'limestone': 'strip', 'concrete': 'block'}},
    'K02': {'日晷南端 | 石材分仓与修补带': {'pavemist': 'square', 'paveink': 'strip'},
            '日晷草坪 | 路缘花带': {'granite': 'flower', 'slab': 'flower'}},
    'K04': {'老馆 | 铜门下的石板与落叶': {'court': 'walk', 'stone': 'block'}},
    'K06': {'庭院 | 甬道、游廊与花窗': {'court': 'walk', 'concrete': 'block'}},
    'K08': {'近春园 | 南侧亲水石台与临水条凳': {'stone': 'block', 'concrete': 'block'}},
}


def _geometry(o):
    """Resolve world heights and slopes per face, including shared side faces."""
    me = o.data
    points = np.empty((len(me.vertices), 3), np.float32)
    loops = np.empty(len(me.loops), np.int32)
    first = np.empty(len(me.polygons), np.int32)
    slot = np.empty_like(first)
    normals = np.empty((len(first), 3), np.float32)
    me.vertices.foreach_get('co', points.ravel())
    me.loops.foreach_get('vertex_index', loops)
    me.polygons.foreach_get('loop_start', first)
    me.polygons.foreach_get('normal', normals.ravel())
    me.polygons.foreach_get('material_index', slot)
    mat = np.asarray(o.matrix_world, dtype=np.float64)
    p = points @ mat[:3, :3].T + mat[:3, 3]
    n = normals @ np.linalg.inv(mat[:3, :3])
    nz = n[:, 2] / np.maximum(.0001, np.linalg.norm(n, axis=1))
    z = p[loops, 2]
    return p, loops, first, slot, nz, np.minimum.reduceat(z, first), np.maximum.reduceat(z, first)


def _station(me, p, loops, first, caps):
    """Orient each concrete pour and kerb strip by its longest *outside* edge.

    Side and cap vertices are often separate in the source. Weld only their
    planar coordinates for this calculation. The mesh itself remains intact.
    """
    plan, ids = np.unique(np.rint(p[:, :2] * 1000.).astype(np.int32),
                          axis=0, return_inverse=True)
    plan = plan.astype(np.float64) * .001
    corners = ids.reshape(-1)[loops]
    ends = np.append(first[1:], len(loops))
    adj = np.roll(corners, -1)
    adj[ends - 1] = corners[first]
    top = np.repeat(caps, ends - first)
    edges = np.sort(np.column_stack((corners[top], adj[top])), axis=1)
    edges, count = np.unique(edges, axis=0, return_counts=True)
    roots = list(range(len(plan)))

    def root(i):
        while roots[i] != i:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i

    for a, b in edges:
        roots[root(a)] = root(b)
    frame = {}
    for a, b in edges[count == 1]:
        dx, dy = plan[b] - plan[a]
        length = float(np.hypot(dx, dy))
        key = root(a)
        if length > .04 and (key not in frame or length > frame[key][2]):
            frame[key] = (plan[a], (dx / length, dy / length), length)
    out = np.zeros((len(plan), 3), np.float32)
    for i, xy in enumerate(plan):
        ref = frame.get(root(i))
        if ref:
            start, (c, s), length = ref
            x, y = xy - start
            out[i] = (c * x + s * y, c * y - s * x, length)
    data = me.attributes.get(AXES) or me.attributes.new(AXES, 'FLOAT_VECTOR', 'CORNER')
    data.data.foreach_set('vector', np.ascontiguousarray(out[corners]).ravel())


class Finish(Grass):
    def __init__(self, mat, key, role):
        super().__init__(mat)
        self.key, self.role = key, role
        self.cm = self.upstream(self.bs, 'Base Color')
        self.r = self.upstream(self.bs, 'Roughness')
        self.nor = self.upstream(self.bs, 'Normal', False) or None
        self.x, self.y, self.z = self.split(self.p)
        cam = self.N('CameraData', 0, 0, 'Footprint of fine aggregate')
        self.fine = self.band(cam.outputs['View Distance'], 5., 29., 1., .045)

    def mul(self, a, b):
        return self.math('MULTIPLY', a, b)

    def add(self, a, b):
        return self.math('ADD', a, b)

    def sub(self, a, b):
        return self.math('SUBTRACT', a, b)

    def axes(self, x, y, angle):
        a, b = self.sub(self.x, x), self.sub(self.y, y)
        c, s = cos(angle), sin(angle)
        return self.add(self.mul(a, c), self.mul(b, s)), self.sub(self.mul(b, c), self.mul(a, s))

    def station(self):
        attr = self.N('Attribute', 0, 0, 'Outside edge and distance along pour')
        attr.attribute_name = AXES
        return self.split(attr.outputs['Vector'])

    def edge(self, x, pitch, gap=0.):
        u = self.mul(self.math('FRACT', self.mul(x, 1 / pitch)), pitch)
        return self.math('MINIMUM', u, self.sub(pitch - gap, u))

    def aggregate(self):
        # Reuse existing grain where present. New mineral variation is tied to
        # world space, with small grains fading to a mean roughness at distance.
        b, n, m = self.band, self.noise, self.math
        old = next((node for node in self.n.ns if node.type == 'TEX_NOISE' and
                    node.label in ('Aggregate', 'Sand aggregate')), None)
        mineral = old.outputs['Fac'] if old else n(self.p, 104., 2., 'Exposed aggregate • 3–10 mm')
        patch = n(self.p, 5.42, 2.5, 'Paste, sand and weathered fines', .15)
        foot = n(self.p, .628, 3.4, 'Traffic polish and washed patches', .27)
        coarse = self.role in ('cast', 'kerb', 'lip')
        self.dye(b(patch, .28, .71, .866 if coarse else .905, 1.107 if coarse else 1.077))
        self.dye(b(mineral, .268, .747, .612, 1.319), self.mul(self.fine, .91 if coarse else .636))
        pit = b(mineral, .227, .336, .506, 0.)
        self.dye((.412, .389, .339), self.mul(pit, self.fine))
        worn = b(m('MULTIPLY_ADD', foot, .761, self.mul(patch, .239)), .347, .69)
        self.dye(self.mix((.924, .909, .894), (1.049, 1.054, 1.063), worn))
        # Original contact occlusion, mapped normals and tone stay connected.
        rough = m('MULTIPLY_ADD', worn, -.228, b(mineral, .31, .73, .676, .886))
        self.r = self.mix(self.r, rough, .363 if coarse else .289)
        return patch, worn

    def concrete(self, patch, worn):
        m, b = self.math, self.band
        x, y, length = self.station()
        # A weak, slightly wandering broom drag. No hard scanlines. Suppress
        # the millimetre relief once the footprint exceeds a broom groove.
        warp = self.mul(self.sub(patch, .5), .0048)
        co = self.N('CombineXYZ', 0, 0, 'Brush direction along casting edge')
        self.C(co, 0, self.mul(self.add(x, warp), 174.))
        self.C(co, 1, self.mul(y, 2.886))
        rake = self.noise(co.outputs[0], 1., 2.2, 'Broom texture • 4–7 mm')
        cover = self.mul(self.fine, self.mul(b(length, .04, .31), b(worn, 0., 1., .97, .451)))
        self.dye(b(rake, .237, .73, .804, 1.174), cover)
        self.bump(rake, self.mul(cover, .468), .00137, 'Brushed cement paste')
        # Only plain concrete receives shrinkage cuts. The modular walkways
        # already have their bond and recessed joints in geometry or PBR maps.
        pitch = m('DIVIDE', length, m('MAXIMUM', 1., m('ROUND', self.mul(length, 1 / 3.27))))
        t = m('FRACT', m('DIVIDE', x, m('MAXIMUM', 1., pitch)))
        dx = self.mul(m('MINIMUM', t, self.sub(1., t)), pitch)
        dy = self.edge(y, 3.04)
        cut = self.add(m('MINIMUM', dx, dy), self.mul(self.sub(patch, .5), .0023))
        allow = b(length, 2.88, 3.69)
        groove = self.mul(allow, b(cut, .0016, .0055, 1., 0.))
        rim = self.mul(allow, b(cut, .0049, .021, 1., 0.))
        self.dye((.863, .855, .831), rim)
        self.dye((.426, .407, .382), groove)
        self.r = self.mix(self.r, .863, groove)
        self.bump(self.sub(1., groove), .447, .0037, 'Saw-cut concrete joint')

    def kerb(self, patch):
        m, b = self.math, self.band
        x, y, length = self.station()
        # Common station on the horizontal granite cap and its vertical return.
        n = m('MAXIMUM', 1., m('ROUND', self.mul(length, 1 / .913)))
        t = m('FRACT', m('DIVIDE', self.mul(x, n), m('MAXIMUM', .10, length)))
        d = self.mul(m('MINIMUM', t, self.sub(1., t)), m('DIVIDE', length, n))
        groove = self.mul(b(length, .64, .893), b(d, .0019, .0052, 1., 0.))
        foot = b(self.z, .051, .126, 1., 0.)
        self.dye((.595, .559, .499), self.mul(foot, b(patch, .22, .713, .441, .941)))
        across = m('ABSOLUTE', y)
        roll = m('MINIMUM', across, m('ABSOLUTE', self.sub(.198, across)))
        arris = self.mul(b(roll, .001, .017, 1., 0.), b(self.z, .137, .155))
        self.dye((1.186, 1.165, 1.151), self.mul(arris, b(patch, .242, .687, .244, 1.)))
        self.dye((.429, .402, .372), groove)
        self.r = self.mix(self.r, .458, self.mul(arris, .45))
        self.bump(self.sub(1., groove), .483, .0039, 'Kerb butt joints')

    def dressed(self, patch):
        m, b = self.math, self.band
        if self.role == 'river':
            # Matching bankpaving's exact stagger, including the cut fill
            # pieces around tree wells. Preserve real mortar across the gaps.
            x, y = self.axes(-226.996644909, -146.283559622, -3.06590684972)
            v = self.sub(y, 6.102)
            row = m('FLOOR', self.mul(v, 1 / .184))
            u = self.sub(self.add(x, 4.21), self.mul(m('MODULO', row, 2.), .1705))
            d = m('MINIMUM', self.edge(u, .341, .0032), self.edge(v, .184, .0031))
        else:
            if self.key == 'K02':
                x, y = self.axes(-305.43, -25.38, radians(3.96))
                group, band, count, x0 = 3.765, .099, 5, -1.8825
            else:
                x, y = self.axes(372.84, -74.23, radians(1.644))
                group, band, count, x0 = 2.172, .156, 3, -.344
            size = (group - band) / count
            def course(val, origin):
                local = self.mul(m('FRACT', self.mul(self.sub(val, origin), 1 / group)), group)
                return self.edge(self.sub(local, band), size, .006)
            d = m('MINIMUM', course(x, x0), course(y, -.061))
        d = self.add(d, self.mul(self.sub(patch, .5), .0031))
        shoulder = b(d, .0004, .0115, 1., 0.)
        lip = b(d, -.0005, .0036, 1., 0.)
        self.dye((.845, .827, .807), shoulder)
        self.dye((.673, .656, .626), lip)
        self.r = self.mix(self.r, .807, self.mul(shoulder, .58))
        self.bump(self.sub(1., shoulder), .354, .0025, 'Water-worn chamfer')

    def apply(self):
        patch, worn = self.aggregate()
        if self.role == 'cast':
            self.concrete(patch, worn)
        elif self.role == 'kerb':
            self.kerb(patch)
        elif self.role in ('river', 'square'):
            self.dressed(patch)
        elif self.role in ('flower', 'lip'):
            base, top = (.126, .28) if self.role == 'flower' else (.063, .152)
            lower = self.band(self.z, base, top, 1., 0.)
            self.dye((.747, .719, .641), self.mul(lower, self.band(patch, .26, .69, .23, .98)))
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        if self.nor is not None:
            self.C(self.bs, 'Normal', self.nor)
        self.arrange()


def add(sc, cam, spec):
    key = spec['key']
    if key not in SHOTS or sc.get('walk_finish8'):
        return
    copies, affected = {}, {}
    for name, whitelist in {**GENERIC, **EXTRA.get(key, {})}.items():
        obj = sc.objects.get(name)
        if not obj or obj.type != 'MESH' or obj.hide_render or not obj.data.polygons:
            continue
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        me = obj.data
        pos, loops, start, old, nz, low, high = _geometry(obj)
        at_grade = (low >= -.094) & (high <= .395)
        cap = nz > .956
        after = old.copy()
        axes = False
        for i, source in enumerate(list(me.materials)):
            if not source or not source.node_tree:
                continue
            role = whitelist.get(source.name.partition('.')[0])
            if not role or not any(n.type == 'BSDF_PRINCIPLED' for n in source.node_tree.nodes):
                continue
            # Only a whitelisted curb or flower-bed border may have vertical
            # returns. No sides, stairs or walls of mixed-use meshes qualify.
            allowed = cap
            if role in ('kerb', 'flower', 'lip'):
                allowed = cap | ((np.abs(nz) < .087) & (high - low <= .275))
            which = (old == i) & at_grade & allowed
            if not which.any():
                continue
            axes |= role in ('cast', 'kerb')
            ref = (source, role)
            if ref not in copies:
                mat = source.copy()
                Finish(mat, key, role).apply()
                mat.name = source.name + '.walk8.' + role
                copies[ref] = mat
            after[which] = len(me.materials)
            me.materials.append(copies[ref])
        count = int(np.count_nonzero(old != after))
        if count:
            if axes:
                _station(me, pos, loops, start, cap & (after != old))
            me.polygons.foreach_set('material_index', after)
            me.update()
            affected[name] = count
    sc['walk_finish8'] = key
    print('PAVEMENT8', key, len(copies), 'materials', affected, flush=True)
