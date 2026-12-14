"""The pond pair, D02. A few geometry and material refinements for 1920 px.

Compare the cheek coverts, raised secondaries, flank markings and iris
with refs/research/aqua_birds/2.jpg and 3.jpg. No screen-space marks.
Swimmer origin, pitch, heel, camera and weather are from the master shot.
The stream shot D03 may call swimmers() with its own pair and lower speed.
"""
from math import sin, cos, pi

import bpy
import numpy as np
from mathutils import Matrix

from film_academy_finish import Surface, _layout


GINGER = {'c68a58', 'd19c62', 'e5c48e', 'dfad72', 'd9a463'}
BREAST = {'683043', '683940', '6b3a45', '653741', '663843', '63333f',
          '7b3b4d', '4e2831', '673846', '6a3d4a', '4c222e'}
NECK = {'79685a', '604e43', '564134', 'cbc1b0'}
PIGMENTS = {'spot', 'barb', 'flank', 'mantle', 'plume', 'aural',
            'eye', 'bill', 'hull', 'verm', 'cheek'}


def _buffer(collection, name, size=1, kind='i4'):
    data = np.empty((len(collection), size), dtype=kind)
    collection.foreach_get(name, data.ravel())
    return data if size > 1 else data[:, 0]


def _surface(mesh):
    """A point belongs to a single feather. All 81 points on such a
    grid have one material. No index-space assumption for other patches.
    """
    loop_start = _buffer(mesh.polygons, 'loop_start')
    count = np.diff(np.r_[loop_start, len(mesh.loops)])
    vertex = _buffer(mesh.loops, 'vertex_index')
    index = _buffer(mesh.polygons, 'material_index')
    table = np.full(len(mesh.vertices), -1, 'i4')
    table[vertex] = np.repeat(index, count)
    return table


def _shafts(head):
    """Widen the central keratin fillets of the copper-red ear coverts.
    They are 20 rows of three points, among much shorter loose fibres.
    Keep taper at each end, where the shaft grows out of the vane.
    """
    mesh = head.data
    slots = [i for i, mat in enumerate(mesh.materials)
             if mat.name.endswith('_plume') and mat.name.split('_')[1] in GINGER]
    pos = _buffer(mesh.vertices, 'co', 3, 'f4')
    ids = np.flatnonzero(np.isin(_surface(mesh), slots))
    peaks = []
    for run in np.split(ids, np.flatnonzero(np.diff(ids)>1)+1):
        if len(run) < 60:
            continue
        for offset in range(0, len(run)-59, 4):
            idx = run[offset:offset+60].reshape(20, 3)
            p = pos[idx].astype(float)
            edges = p[:, 2]-p[:, 0]
            if np.max(np.abs(edges[:, 0])) > .000005:
                continue
            widths = np.linalg.norm(edges, axis=1)
            if not (.00016 < widths.max() < .00075 and max(widths[0], widths[-1]) < .00005):
                continue
            t = np.linspace(0., 1., 20)
            weight = np.sin(t*pi)**.867
            # Keep the thin dark gaps between adjacent ochre feathers.
            # A 1 mm ridge at the drake subtends approximately 1.17 pixels.
            seed = float((idx[0, 0]*.61803399)%1.)
            widening = (.000346+.000267*seed)*weight*(1.168-.377*t)
            add = edges*(.5*widening / np.maximum(widths, .000001))[:, None]
            p[:, 0] -= add
            p[:, 2] += add
            p[:, :, 0] += np.sign(p[8, 1, 0])*(weight*.00014)[:, None]
            pos[idx] = p
            peaks.append(float((widths+widening).max()))
            break
    if len(peaks) < 31:
        raise ValueError('Ruff geometry is different from ReedBird')
    mesh.vertices.foreach_set('co', pos.ravel())
    mesh.update()
    return len(peaks), round(float(np.median(peaks))*1000, 3)


def _loft(body):
    """Small changes of elevation and roll at free ends of wing coverts.
    The two sides of a feather rarely present the same angle to the sun.
    Only indexed contour feathers move, never breast skin or the two bars.
    """
    mesh = body.data
    starts = np.array(body['aqua_quills'], dtype='i4')
    slot = _surface(mesh)[starts]
    quill = _buffer(mesh.attributes['Quill'].data, 'vector', 3, 'f4')
    p = _buffer(mesh.vertices, 'co', 3, 'f4')
    amplitude = np.zeros(len(starts))
    for i, mat in enumerate(mesh.materials):
        if not mat.name.startswith('aqua_'):
            continue
        _, pigment, kind = mat.name.split('_')[:3]
        value = dict(flank=.00023, spot=.000283, mantle=.00068).get(kind, .0)
        if kind == 'barb' and pigment in BREAST:
            value = .000179
        amplitude[slot == i] = value
    use = amplitude > 0.
    indices = starts[use, None]+np.arange(81)[None, :]
    indices = indices.reshape(-1, 9, 9)
    grids = p[indices].astype(float)
    u, v, seed = np.moveaxis(quill[indices], -1, 0)
    along = grids[:, 7, 4]-grids[:, 1, 4]
    across = grids[:, 4, 7]-grids[:, 4, 1]
    normals = np.cross(along, across)
    normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1.e-10)
    centre = grids[:, 4, 4].copy()
    centre[:, 1] -= np.clip(centre[:, 1], -.101, .117)
    centre[:, 2] -= .009
    normals[np.sum(normals*centre, axis=1)<0.] *= -1.
    rotate = np.cos(9.131*seed + .68)
    lift = v*(.43+.51*seed+.295*u*rotate-.184*u*u)*amplitude[use, None, None]
    lifted = grids+normals[:, None, None]*lift[..., None]
    # A small number of shoulder tips are folded under another feather.
    # Reject a whole patch if any triangle would change its handedness.
    def area(a):
        du = np.diff(a, axis=2)
        dv = np.diff(a, axis=1)
        return np.stack([np.cross(du[:, :-1], dv[:, :, :-1]),
                         np.cross(du[:, 1:], dv[:, :, 1:])])
    before, after = area(grids), area(lifted)
    good = (np.sum(before*after, axis=-1)>0.).all(axis=(0, 2, 3))
    p[indices[good]] = lifted[good]
    mesh.vertices.foreach_set('co', p.ravel())
    mesh.update()
    return int(good.sum()), round(float(np.max(lift[good]))*1000, 3)


def _meniscus(wet, phase, spec, stream):
    """A shallow moving capillary rim from breast to tail.

    The contact mesh already has horizontal keys for the pitch, roll and
    rise of each swimmer. Keep them, the inner overlap and the submerged
    edge. The visible rings are roughly 1–11 mm from the down. Their
    small vertical waves fan back from both shoulders at unequal rates.
    """
    mesh = wet.data
    if len(mesh.vertices)!=13*332 or len(mesh.shape_keys.key_blocks)!=4:
        raise ValueError('Unexpected meniscus mesh')
    basis = mesh.shape_keys.reference_key
    p = _buffer(basis.data, 'co', 3, 'f4').reshape(13, 332, 3)
    u = np.arange(332)*(2*pi/332)
    forward = np.cos(u)*.5+.5
    side = np.sin(u)
    wave = (.58+.42*forward)*(.81+.18*np.sin(8*u+phase)+.164*np.cos(13*u-phase))
    # Wind on the pool, calmer current past the willow walk.
    strength = .791 if stream else 1.
    static = np.array([0., .0, .15, .46, .68, .66, .42, .152,
                       .053, .039, .017, .0, .0])[:, None]
    rise = static * (wave*.81+.24)*(.001*strength)
    for key in list(mesh.shape_keys.key_blocks):
        q = _buffer(key.data, 'co', 3, 'f4').reshape(p.shape)
        q[:, :, 2] += rise
        key.data.foreach_set('co', q.ravel())
    p[:, :, 2] += rise
    mesh.vertices.foreach_set('co', p.ravel())
    envelope = np.array([0., 0., .11, .389, .719, .935, 1., .937,
                         .809, .586, .318, .086, .0])[:, None]
    envelope = envelope*(.196+.921*wave)*(.000426*strength)
    # Measured distance across the collar rather than ring number.
    radial = np.linalg.norm(p[:, :, :2] - p[2:3, :, :2], axis=2)
    phi = .752*np.sin(9*u+phase)+.281*np.cos(24*u+phase)
    field = 40.4*p[:, :, 1]+.996*side+phi+291.*radial
    f0 = int(spec['start'])
    f1 = f0+int(spec['count'])
    freq = (5.71 if stream else 9.963)+.167*phase
    for name, fn, mode in (('张力波 · 行', sin, np.cos), ('张力波 · 回', cos, np.sin)):
        key = wet.shape_key_add(name=name, from_mix=False)
        key.relative_key = basis
        key.slider_min = -1.
        key.slider_max = 1.
        source = p.copy()
        source[:, :, 2] += envelope*mode(field)
        key.data.foreach_set('co', source.ravel())
        for f in range(f0-3, f1+4):
            key.value = fn((f-1)*(-freq/24.)+phase)
            key.keyframe_insert('value', frame=f, group='Bow ripples')
    mesh.update()
    return round(float(np.max(rise+envelope))*1000, 3)


def _streamlines(zone, stream):
    """Break the reflected silhouette at the actual bow on each frame.

    The master water field already has a long wake, heel, shoulder waves
    and noise. Use its two native XY transforms and seconds channel. The
    added front is narrow and asymmetric, the trail dies at the shoulder.
    No colour or opacity is added on top of the reflected water.
    """
    mat = bpy.data.materials['water']
    w = Surface(mat, zone, Matrix.Identity(4))
    m, b = w.math, w.band
    ns = mat.node_tree.nodes
    sec = ns['Seconds'].outputs[0]
    bump = ns['Moving water • millimetre deflection']
    h = w.upstream(bump, 'Height')
    for bird, phase in [('雄', 2.46 if stream else 2.661), ('雌', .624 if stream else 5.226)]:
        shift = ns['Waterline • '+zone+' · '+bird]
        oriented = next(link.to_node for link in shift.outputs[0].links if link.to_node.type=='VECTOR_ROTATE')
        xy = oriented.outputs[0]
        x, y, _ = w.split(xy)
        # At the water plane the data span about 0.18 by 0.35 m. Use a
        # slightly asymmetric half-width. The stern lifts out of the water.
        width = .094 if bird=='雄' else .089
        ax = m('ADD', y, .0076)
        sy = m('MULTIPLY', ax, width/.171)
        sz = m('SQRT', m('MULTIPLY_ADD', x, x, m('MULTIPLY', sy, sy)))
        d = m('SUBTRACT', sz, width)
        mask = m('MULTIPLY', b(d, -.006, .007), b(d, .011, .118 if stream else .086, 1., .0))
        mask = m('MULTIPLY', mask, b(y, -.092, .141, 1., 0.))
        # These tiny ripples reflect the breast, blue sky and the far trees
        # in alternating fragments. Forward motion carries them backwards.
        adv = w.vec('SUBTRACT', xy, w.vec('SCALE', (.013, .103 if not stream else .043, 0.), sec))
        drag = w.noise(adv, 24.3 if not stream else 15.8, 2.111, 'Breaks in the bow crest', .217)
        heel = m('SINE', m('MULTIPLY_ADD', sec, 4.096+phase*.184, phase))
        curve = m('MULTIPLY_ADD', heel, 31., 177.2 if not stream else 126.3)
        path = m('MULTIPLY_ADD', curve, d, m('MULTIPLY_ADD', drag, 3.44, m('MULTIPLY', x, 19.64)))
        step = m('MULTIPLY_ADD', sec, -11.39 if not stream else -7.433, phase)
        wave = m('SINE', m('ADD', path, step))
        gain = m('MULTIPLY', mask, b(drag, .281, .703, .000074, .000318 if not stream else .000376))
        h = m('MULTIPLY_ADD', wave, gain, h, label='Capillary arcs • '+zone+' · '+bird)
    w.C(bump, 'Height', h)
    _layout(mat.node_tree)


class Keratin(Surface):
    """Keep colour in feather coordinates and reuse the original flow map."""
    def prepare(self):
        self.p.node.label = 'Surface at the water datum'
        self.co = self.N('TexCoord', 0, 0, 'Bill and feather space').outputs['Object']
        self.x, self.y, self.z = self.split(self.co)
        self.ns = self.mat.node_tree.nodes

    def wing(self, role):
        m, b = self.math, self.band
        attr = self.ns['Contour vane coordinates']
        u, t, seed = self.split(attr.outputs['Vector'])
        width = m('ABSOLUTE', u)
        # Sparse down can share a slot with gridded feathers.
        marked = b(seed, .0, .0041)
        tips = b(t, .536, .982)
        flanks = b(width, .487, .959)
        base = m('MULTIPLY', marked, b(t, .052, .626, 1., 0.))
        fade = m('MULTIPLY', marked, b(seed, .023, .981, .236, 1.))
        margin = m('MULTIPLY', fade, m('MAXIMUM', flanks, tips))
        centre = m('MULTIPLY', b(width, .012, .183, 1., .0), b(t, .564, .934, 1., .0))
        shaft = m('MULTIPLY', centre, marked)
        if role == 'mantle':
            # An umber interior and narrow cinnamon tips on the folded
            # female wing. Only some of the primaries catch the sky.
            self.dye((.619, .658, .664), base)
            self.dye((.858, .921, .964))
            self.dye(b(seed, .119, .886, .817, 1.123), marked)
            self.cm = self.mix(self.cm, 'b38c66', m('MULTIPLY', margin, .263))
            self.dye((1.343, 1.247, 1.186), shaft)
            self.r = m('MULTIPLY', self.r, b(margin, .023, .778, 1.067, .81))
            self.C(self.bs, 'Sheen Weight', b(margin, .126, .771, .098, .232))
        elif role == 'spot':
            # Buff, elongated flecks. Break regularity at the overlap,
            # leaving the painter's original larger spots below the wing.
            self.dye((.787, .823, .854), base)
            self.dye((1.067, 1.082, 1.074), marked)
            self.dye((.817, .831, .879), m('MULTIPLY', fade, flanks))
            self.dye((1.054, 1.081, 1.147), shaft)
            self.dye(b(seed, .078, .873, .849, 1.154), m('MULTIPLY', marked, tips))
        else:
            # Chest vane shadows turn to muted purple under the throat.
            self.dye((.834, .817, .862), base)
            self.dye((1.134, 1.111, 1.136), margin)
            self.dye((1.097, 1.069, 1.023), shaft)
            self.C(self.bs, 'Sheen Weight', b(margin, .0, .946, .106, .21))

    def raised(self):
        m, b = self.math, self.band
        u, t, _ = self.split(self.ns['Rachis and barb alignment'].outputs['Vector'])
        # A pale front pinstripe already exists. Behind it the vane rolls
        # through amber towards the much darker root over the speculum.
        grains = self.noise(self.field(m('MULTIPLY', u, 23.6), m('MULTIPLY', t, 1.84),
                                      m('MULTIPLY', self.x, 11.124)),
                            1., 2, 'Sheaves of primary barbs', .169)
        ridges = b(grains, .278, .724, .773, 1.189)
        self.dye(ridges, b(t, .053, .961, .566, .893))
        low = b(m('MULTIPLY_ADD', grains, .079, t), .062, .51, 1., 0.)
        self.dye((.598, .461, .36), low)
        light = m('MULTIPLY', b(t, .136, .891), b(u, .039, .318, 1., .018))
        self.dye((1.061, 1.235, 1.379), light)
        self.dye((.746, .763, .794), b(u, .848, .996))
        self.dye((1.107, 1.167, 1.238), b(t, .877, .997))
        self.r = m('MULTIPLY', self.r, b(grains, .253, .722, 1.033, .74))
        self.C(self.bs, 'Sheen Weight', b(light, .035, .917, .109, .223))
        self.bump(grains, .147, .000273, 'Fan tip bundles')
        tr = self.ns['Thin sail margin']
        self.C(tr, 0, self.mult(self.cm, (1.291, 1.334, 1.068)))

    def flank(self):
        m, b = self.math, self.band
        # Blond upper edge fades to a deeper golden breast. Use the
        # existing feather striation, bent over the side of the animal.
        coat = b(self.z, .009, .046)
        self.dye((.924, .796, .677), b(self.z, -.003, .039, 1., .0))
        self.dye((1.093, 1.174, 1.374), coat)
        wave = self.ns['Flank vermiculation']
        old = self.upstream(wave, 'Vector')
        slope = m('MULTIPLY_ADD', self.y, -1.813, .416)
        warp = m('MULTIPLY', self.z, slope)
        self.C(wave, 'Vector', self.vec('ADD', old, self.vec('SCALE', (0., 1., 0.), warp)))
        self.C(wave, 'Scale', 122.6)
        self.C(wave, 'Distortion', .49)

    def ruff(self, ginger):
        m, b = self.math, self.band
        highlights = b(self.z, .054, .148)
        if ginger:
            self.dye((1.31, 1.416, 1.444))
            self.cm = self.mix(self.cm, 'efc688', b(highlights, .08, .87, .168, .477))
            self.C(self.bs, 'Sheen Weight', .228)
        else:
            self.dye((1.117, 1.168, 1.217))
            self.dye((1.114, 1.181, 1.191), highlights)
            self.dye((.874, .793, .769), b(self.z, .053, .083, 1., 0.))
        tr = self.ns['Light through ruff']
        self.C(tr, 0, self.mult(self.cm, (1.237, 1.174, 1.133)))

    def finish(self, role, pigment, stream):
        m, b = self.math, self.band
        self.prepare()
        if role == 'sail' and pigment=='c57832':
            self.raised()
        elif role in ('spot', 'mantle') or (role=='barb' and pigment in BREAST):
            self.wing(role)
        elif role in ('verm', 'flank'):
            self.flank()
        elif role=='aural':
            self.dye((1.054, 1.116, 1.095))
            self.C(self.bs, 'Sheen Weight', .103)
        elif role=='cheek':
            self.dye((1.186, 1.173, 1.191))
        elif role=='plume':
            self.ruff(pigment in GINGER)
        elif role=='eye':
            # Black pupil, warm iris, moving sun and canopy reflections.
            if pigment in ('492c1b','2c1b15'):
                self.dye((1.19, 1.11, 1.08))
            self.C(self.bs, 'IOR', 1.378)
            self.C(self.bs, 'Coat IOR', 1.369)
            self.C(self.bs, 'Coat Weight', .978)
            self.C(self.bs, 'Coat Roughness', .087)
            self.C(self.bs, 'Specular IOR Level', .609)
        elif role=='bill':
            opening = b(self.y, -.195, -.152)
            if pigment in ('cb3a2a', 'e24b32'):
                self.dye((.924, 1.293, 1.388))
                self.cm = self.mix(self.cm, 'c44d48', b(opening, .069, .952, .059, .216))
            elif pigment in ('9f6854','b77d67','9d6e60'):
                self.dye((1.092, 1.084, 1.143))
            self.C(self.bs, 'Coat Weight', b(opening, .114, .958, .363, .121))
            self.C(self.bs, 'Coat Roughness', .19)
        elif pigment in NECK:
            self.dye((.941, 1.029, 1.12))
            self.dye((1.103, 1.098, 1.063), b(self.z, .067, .149))
        elif role=='crest':
            self.dye((.957, 1.121, 1.139))
            self.C(self.bs, 'Sheen Weight', .161)
        if pigment in BREAST:
            # Reduce the blue structural-colour term low on the breast.
            # A softer falloff and warmer upper boundary keep it separate
            # from its very dark, moving reflection under the chin.
            self.dye((1.154, 1.173, 1.042))
            self.cm = self.mix(self.cm, '723c46', b(self.z, .007, .073, .057, .164))
            if role == 'crest':
                self.C(self.bs, 'Sheen Weight', .147)
                self.C(self.bs, 'Sheen Roughness', .46)
                self.C(self.bs, 'Specular IOR Level', .241)
        if role=='hull':
            self.r = m('MULTIPLY', self.r, .768)
            self.C(self.bs, 'Transmission Weight', .971)
        if stream and role in ('flank','spot','aural','barb','mantle','plume'):
            self.dye((1.071, 1.067, 1.041))
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        if self.nor is not None:
            self.C(self.bs, 'Normal', self.nor)
        _layout(self.mat.node_tree)


def swimmers(sc, spec, stream=False):
    if sc.get('swimmers146'):
        return
    initial = sc.frame_current
    zone = '清华路' if stream else '水木'
    touched, report = set(), {}
    for letter, phase in [('雄', 2.46 if stream else 2.661), ('雌', .624 if stream else 5.226)]:
        name = zone+' · '+letter
        body = sc.objects['鸳鸯 | '+name+' · 背与翼']
        head = sc.objects['鸳鸯 | '+name+' · 头颈']
        wet = sc.objects['水膜 | '+name]
        report[letter+' collar'] = _meniscus(wet, phase, spec, stream)
        if not stream:
            report[letter+' coverts'] = _loft(body)
            if letter=='雄':
                report['ochre shafts'] = _shafts(head)
        for ob in [head, body, wet]:
            for mat in ob.data.materials:
                if not mat or mat.name in touched or not mat.name.startswith('aqua_'):
                    continue
                _, pigment, role = mat.name.partition('.')[0].split('_')[:3]
                if role not in PIGMENTS and pigment not in BREAST|NECK|{'c57832'} and (
                        role!='crest' or pigment not in ('143032','171e20','293d66','25303b')):
                    continue
                if stream and (role in ('eye','bill','hull') or role=='plume' and pigment not in GINGER):
                    continue
                Keratin(mat, spec['key'], Matrix.Identity(4)).finish(role, pigment, stream)
                touched.add(mat.name)
                mat['riverbird146'] = True
    _streamlines(zone, stream)
    sc.frame_set(initial)
    sc['swimmers146'] = True
    print('RIVER146', spec['key'], report, 'materials', len(touched), flush=True)


def add(sc, cam, spec):
    if spec['key']=='D02':
        swimmers(sc, spec)
