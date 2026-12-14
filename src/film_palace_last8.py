"""In-memory paint, clay and carved details on the K06–08 timber buildings.

Reference photographs in refs/traditional_research/lab3_00, 01, 05, 06
and 06_24. The dimensions of mineral wear and small mouldings are estimates.
The existing openwork, calligraphy, stone water platform and pond are retained.
"""
from math import pi, cos, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector, Euler

from film_academy_finish import Surface, Relief, _layout


GONG = '工字殿 | 前殿 · 七开间歇山'
BACK = '工字殿 | 后殿 · 卷棚硬山'
WATER = '水木清华 | 后厦与楹联'
GALLERY = '临漪榭 | 方亭与临水十一间游廊'
HALL = '临漪榭 | 三开间歇山水榭'
BAYS = {'K06': (GONG, BACK), 'K07': (WATER, BACK), 'K08': (HALL, GALLERY)}
FITTINGS = {'piercap', 'fret', 'bracket', 'beam', 'rafterend', 'end', 'plinth'}
SASHES = {'leaf_water', 'win_painted', 'leaf_plain'}
WHITE = {'scroll', 'rail', 'post'}
WOOD = {'lacquer', 'redwood', 'red', 'vermilion', 'paint_731e1a'}
PAINT = {'navy', 'teal', 'turquoise', 'paint_237871', 'paint_b69251', 'paint_0e4a42'}
CLAY = {'graytile', 'slate', 'paint_545552'}
AXES = 'Grain or roll • metres'
SCAN = Path(__file__).resolve().parents[1] / 'assets/pbr/wood_table_001_albedo.jpg'


def _get(items, name, count=1, dtype='i4'):
    data = np.empty(count * len(items), dtype=dtype)
    items.foreach_get(name, data)
    return data.reshape(-1, count) if count > 1 else data


def _surface_coordinates(me, part):
    """One point field per mesh. Each primitive has a separate vertex range.

    Timber stores transverse distance, distance along the grain and the
    position between the ends of the member. Clay uses the same channels for
    course number along the curved pan, tile type, and roll seed.
    """
    p = _get(me.vertices, 'co', 3, 'f4')
    idx = _get(me.loops, 'vertex_index')
    start = _get(me.polygons, 'loop_start')
    count = _get(me.polygons, 'loop_total')
    im = _get(me.polygons, 'material_index')
    names = [m.name.partition('.')[0] if m else '' for m in me.materials]
    attr = np.zeros_like(p)
    if set(names) & (WOOD | PAINT):
        # The surviving long edge of each stile, post, fascia or rail is a
        # much more reliable grain axis than a global vertical projection.
        nxt = np.roll(idx, -1)
        nxt[start+count-1] = idx[start]
        edge = p[nxt] - p[idx]
        length = np.einsum('ij,ij->i', edge, edge)
        largest = np.zeros(len(p), dtype='f4')
        np.maximum.at(largest, idx, length)
        pick = length == largest[idx]
        axis = np.zeros_like(p)
        axis[idx[pick]] = edge[pick]
        axis /= np.sqrt(np.maximum(largest[:, None], 1e-12))
        dom = axis[np.arange(len(p)), np.argmax(np.abs(axis), axis=1)]
        attr[:, 2] = dom < 0.
        axis[dom < 0.] *= -1.
        upright = np.abs(axis[:, 2]) > .937
        axis[upright] = (0., 0., 1.)
        attr[:, 1] = np.einsum('ij,ij->i', p, axis)
        attr[:, 0] = p[:, 2] - axis[:, 2] * attr[:, 1]
        attr[upright, 0] = p[upright, 0] * .924 + p[upright, 1] * .382
        # Unmatched clay faces (end wall copings, crest, and hip rolls)
        # have no station. Never interpret a timber distance as a lap mask.
        clay = np.array([name in CLAY for name in names])[im]
        attr[idx[np.repeat(clay, count)]] = 0.
    tubes = pans = 0
    if part == 'juan_ridge':
        # The scaled juanpeng prototype already has 14 physical sills.
        attr[:, 0], attr[:, 1], attr[:, 2] = 14.*p[:, 1], 1., 2.7
        tubes = 1
    elif part in (GONG, HALL, GALLERY):
        # Match the end rings of the six-sided caps in xieshan and the
        # seven-sided gallery rolls. Exclude ridge crests and corner finials.
        tube = np.array([name in ('slate', 'paint_545552') for name in names])[im]
        tops = np.flatnonzero((count == 4) & (im == names.index('graytile')))
        panels = idx[start[tops, None] + np.arange(4)]
        panels = panels[np.all(np.diff(panels, axis=1) == 1, axis=1)]
        panels = panels[np.argsort(panels[:, 0])]
        ends = set()
        for fi in np.flatnonzero(tube & ((count == 6) | (count == 7))):
            n = int(count[fi])
            ids = idx[start[fi]:start[fi]+n]
            if ids[0] > ids[-1]:
                ends.add((int(ids[-1]), n))
                continue
            for jumps in ((6, 9) if n == 6 else (8,)):
                first = int(ids[0]) - jumps*n
                if (first, n) not in ends:
                    continue
                rings = np.arange(first, first+(jumps+1)*n).reshape(-1, n)
                centres = p[rings].mean(axis=1)
                arc = np.insert(np.cumsum(np.linalg.norm(np.diff(centres, axis=0), axis=1)), 0, 0.)
                if arc[-1] < 1.1 or arc[-1] > 10.0:
                    continue
                mark = np.sin(first * .117) * .032
                course = arc * (round(arc[-1]/.343) / arc[-1]) + mark
                attr[rings, 0] = course[:, None]
                attr[rings, 1] = 1.
                attr[rings, 2] = first*.001
                tubes += 1
                # Only register a pan when the actual edge centres follow
                # the same curve. Mitred returns have reversed winding.
                end = int(np.searchsorted(panels[:, 0], first))
                if end < jumps:
                    break
                pan = panels[end-jumps:end].copy()
                a, b, c, d = p[pan].transpose(1, 0, 2)
                e0, e1 = (a+b)*.5, (c+d)*.5
                sep = np.linalg.norm(centres[:-1] - e0, axis=1)
                rev = np.linalg.norm(centres[:-1] - e1, axis=1)
                if np.maximum(np.minimum(sep, rev),
                              np.linalg.norm((e0+e1)-(centres[:-1]+centres[1:]), axis=1)).max() < .049:
                    pan[rev < sep] = pan[rev < sep, ::-1]
                    attr[pan[:, :2], 0] = course[:-1, None]
                    attr[pan[:, 2:], 0] = course[1:, None]
                    attr[pan, 1] = .637
                    attr[pan, 2] = first*.001 + .357
                    pans += 1
                break
    a = me.attributes.get(AXES) or me.attributes.new(AXES, 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set('vector', attr.ravel())
    return tubes, pans


class Finish(Surface):
    def __init__(self, mat, key):
        super().__init__(mat, key, Matrix.Identity(4))
        self.p.node.label = 'Weather exposure • metres'
        self.height = self.split(self.p)[2]
        self._attr = None

    def data(self):
        if self._attr is None:
            node = self.N('Attribute', 0, 0, 'Along the actual member')
            node.attribute_name = AXES
            self._attr = self.split(node.outputs['Vector'])
        return self._attr

    def brushed(self, pillar=False):
        m, b, N = self.math, self.band, self.noise
        u, v, t = self.data()
        if not SCAN.is_file():
            return N(self.field(u, m('MULTIPLY', v, .179), 1.), 47., 2.66), t
        drift = b(self.island, .01, .99, .0, .843)
        coords = self.field(m('MULTIPLY_ADD', u, 1.184 if pillar else 1.762, drift),
                            m('MULTIPLY_ADD', v, .581 if pillar else .926, drift), 0.)
        tex = self.N('TexImage', 0, 0, 'Wood beneath mineral paint')
        tex.image = bpy.data.images.load(str(SCAN), check_existing=True)
        self.C(tex, 'Vector', coords)
        bw = self.N('RGBToBW', 0, 0)
        self.C(bw, 0, tex.outputs['Color'])
        # This dark scan is a relief source only. Keep the palette and
        # artist-painted motifs from the existing geometry.
        raw = b(bw.outputs[0], .0076, .033, .041, .992)
        brush = N(self.field(u, m('MULTIPLY', v, .126), 2.53), 30., 2.75,
                  'Long brush marks', .137)
        return m('MULTIPLY_ADD', raw, .579, m('MULTIPLY', brush, .421)), t

    def timber(self, role):
        m, b, N = self.math, self.band, self.noise
        red = role == 'lacquer'
        post = role in ('lacquer', 'green')
        grain, t = self.brushed(post)
        weather = N(self.p, 1.347 if post else 2.878, 3.26, 'Oxidised paint and old oil', .16)
        if red:
            if self.k == 'redwood':
                ratio = (.866, .985, 1.043) if self.key != 'K07' else (1.12, 1.15, 1.176)
            else:
                ratio = {'K06': (.609, .824, .975), 'K07': (.984, 1.091, 1.133),
                         'K08': (.674, .987, 1.093)}[self.key]
            self.dye(ratio)
            self.dye(b(self.island, .02, .977, .898, 1.064))
            self.dye(self.mix((.806, .757, .746), (1.138, 1.386, 1.387),
                              b(weather, .284, .703)))
            self.cm = self.mix(self.cm, (.153, .052, .031), b(weather, .486, .727, .037, .212),
                               label='Sun-bleached vermilion')
        elif role == 'green':
            self.dye((.802, .889, .836) if self.key != 'K07' else (.926, 1.072, .999))
            self.dye(b(self.island, 0., 1., .862, 1.128))
        else:
            # Painted motifs on the exposed beam, bracket and rafter tails
            # must retain the contrast of the thin gold and ochre outlines.
            tone = {'navy': (1.286, 1.128, .936), 'paint_b69251': (1.13, 1.089, 1.032),
                    'limestone': (.837, .839, .802), 'turquoise': (.911, .846, .846),
                    'teal': (1.079, 1.135, 1.142)}.get(self.k, (.953, .986, .933))
            self.dye(tone)
            self.dye(b(weather, .294, .683, .738, 1.237))
            self.dye(b(self.island, .025, .991, .867, 1.133))
        self.dye(b(grain, .141, .792, .868, 1.136))
        # Slightly darker at the true ends of each post and horizontal rail.
        end = b(m('ABSOLUTE', m('SUBTRACT', t, .5)), .369, .5, 0., .243 if post else .103)
        self.dye((.503, .515, .501), end, 'Under the necking')
        if post:
            splash = b(self.height, .882, 1.31, .266, 0.)
            self.dye((.469, .511, .486), m('MULTIPLY', splash, b(weather, .21, .663)))
        self.r = self.mix(self.r, b(grain, .175, .732, .622 if red else .732, .342 if red else .446), .706)
        self.C(self.bs, 'Metallic', .0)
        self.C(self.bs, 'Specular IOR Level', .329 if red else .263)
        self.C(self.bs, 'Coat Weight', b(weather, .262, .775, .239 if red else .123, .041))
        self.C(self.bs, 'Coat Roughness', b(grain, .192, .731, .378, .25))
        self.bump(grain, .244, .000877, 'Brush and wood fibre')

    def gilding(self):
        n = self.noise(self.p, 22.5, 2.8, 'Softened gold leaf')
        self.dye(self.band(n, .241, .689, .718, 1.145))
        self.C(self.bs, 'Metallic', .635)
        self.C(self.bs, 'Coat Weight', .06)
        self.r = self.mix(self.r, self.band(n, .216, .776, .486, .28), .68)

    def panes(self):
        m, b = self.math, self.band
        mix = self.out.inputs['Surface'].links[0].from_node
        tr = next((n for n in self.n.ns if n.type == 'BSDF_TRANSPARENT'), None)
        if not tr or mix.type != 'MIX_SHADER':
            return
        pane = self.N('ObjectInfo', 0, 0, 'Tint of each screen').outputs['Random']
        age = m('MULTIPLY_ADD', pane, .69, m('MULTIPLY', self.island, .31))
        hue = self.mix((.816, .892, .898), (.967, .989, .987), age)
        self.C(tr, 0, self.mult(self.upstream(tr, 0), hue))
        # Preserve Fresnel incidence and the existing transparent shadow ray.
        gain = b(age, .07, .94, .468, .783) if self.key == 'K06' else b(age, .046, .974, .779, 1.274)
        self.C(mix, 0, m('MULTIPLY', self.upstream(mix, 0), gain, limit=True))
        self.dye((.914, .969, .975))
        self.r = self.mix(self.r, b(age, .095, .939, .098, .166), .632)
        for node in self.n.ns:
            if node.type == 'BUMP' and node.inputs['Distance'].default_value > .002:
                node.inputs['Distance'].default_value = .0038

    def tiles(self):
        m, b, N = self.math, self.band, self.noise
        # The blue-grey roll ends are cut clay, including painted material
        # slots on the occasional replacement pieces. Avoid a chrome lobe.
        self.C(self.bs, 'Metallic', .0)
        self.C(self.bs, 'Coat Weight', .026)
        self.C(self.bs, 'Specular IOR Level', .252)
        self.dye((.762, .812, .877) if self.key == 'K06' else (.856, .89, .934))
        wash = N(self.p, .688, 4., 'Rinsed and sheltered courses', .277)
        self.dye(b(wash, .291, .663, .762, 1.167))
        t, weight, seed = self.data()
        f = m('FRACT', t)
        per_roll = self.N('ObjectInfo', 0, 0, 'Individual ridge').outputs['Random']
        chip = self.random(m('FLOOR', t), m('ROUND', m('MULTIPLY', seed, 109.)),
                           per_roll, 'Kiln batch')
        tone = b(chip, .04, .954, .781, 1.132)
        self.dye(tone, weight)
        lip = b(f, .0, .117, .165, 0.)
        lap = b(f, .827, .974)
        self.dye((1.67, 1.64, 1.605), m('MULTIPLY', weight, lip))
        self.dye((.412, .428, .443), m('MULTIPLY', weight, lap), 'Covered tile head')
        self.r = self.mix(self.r, b(wash, .244, .731, .788, .559), .561)
        for node in self.n.ns:
            if node.type == 'NORMAL_MAP' and not node.inputs['Strength'].is_linked:
                node.inputs['Strength'].default_value = .427
        ramp = m('MULTIPLY', weight, m('SUBTRACT', 1., lap))
        self.bump(ramp, .236, .00684, 'Clay toe at each course')

    def rail(self):
        m, b = self.math, self.band
        # Keep aqua_surface.masonry's veins, dampness, real stone scan and
        # shadow rays. Read its existing occlusion at the moulding recesses.
        sheltered = next((n for n in self.n.ns if n.type == 'AMBIENT_OCCLUSION'
                          and 'pierced' in n.label), None)
        if sheltered:
            self.dye((.511, .543, .607), b(sheltered.outputs['AO'], .424, .964, 1., 0.))
        if 'b7b4ab' in self.k:
            self.dye((.867, .874, .879))
        elif 'd4d1c9' in self.k:
            self.dye((1.049, 1.033, 1.017))
        else:
            self.dye((.967, .954, .931))
        film = self.noise(self.p, 3.84, 3., 'Lime retained in stone crevices')
        bottom = b(self.height, .797, 1.04, .642, .0)
        self.dye((.566, .599, .517), m('MULTIPLY', bottom, b(film, .341, .639)))
        self.dye(b(film, .284, .734, .849, 1.125))
        self.r = self.mix(self.r, b(film, .282, .719, .789, .496), .31)

    def foot(self):
        b = self.band
        pebble = self.mineral(.569)
        sweep = self.noise(self.vec('MULTIPLY', self.p, (4.64, 4.64, .764)),
                           1., 3., 'Damp edge of the stone plinth', .27)
        self.dye(b(pebble, .245, .636, .735, 1.16))
        self.dye(b(sweep, .263, .661, .733, 1.084))
        self.dye((.56, .578, .553), b(self.height, .17, .56, .68, .0))
        self.r = self.mix(self.r, b(pebble, .277, .639, .864, .557), .356)
        self.bump(pebble, .211, .00293, 'Bush-hammer finish')

    def apply(self, role):
        if role in ('lacquer', 'green', 'pattern'):
            self.timber(role)
        elif role == 'gold':
            self.gilding()
        elif role == 'window':
            self.panes()
        elif role == 'tile':
            self.tiles()
        elif role == 'rail':
            self.rail()
        elif role == 'foot':
            self.foot()
        elif role == 'brick':
            self.brick()
            # Blue brick underneath the timber sill has restrained lime
            # joints and a cooler body than the brick at the Old Library.
            self.dye((.942, 1.023, 1.132))
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        if self.nor is not None:
            self.C(self.bs, 'Normal', self.nor)
        self.mat['palace_finish'] = role
        _layout(self.mat.node_tree)


def _moulding(q, profile):
    # Chamfered square fillet, interpolated in the original post coordinates.
    points = [(u*w/2, v*w/2, z) for w, z in profile
              for u, v in ((-.92, -1), (.92, -1), (1, -.92), (1, .92),
                           (.92, 1), (-.92, 1), (-1, .92), (-1, -.92))]
    faces = [(k+i, k+(i+1)%8, k+8+(i+1)%8, k+8+i)
             for k in range(0, len(points)-8, 8) for i in range(8)]
    faces.extend((tuple(reversed(range(8))), tuple(range(len(points)-8, len(points)))))
    q.emit('edge', points, faces)


def _incise(q, part):
    if part == 'post':
        _moulding(q, [(.187, .129), (.201, .132), (.202, .144), (.186, .152)])
        _moulding(q, [(.187, .707), (.197, .715), (.197, .726), (.219, .736), (.222, .746)])
        _moulding(q, [(.219, .794), (.234, .801), (.234, .808), (.218, .813)])
        _moulding(q, [(.195, .941), (.209, .946), (.209, .955), (.19, .963)])
    elif part == 'scroll':
        for face in (-1, 1):
            line = [(.261*cos(j*pi/22), face*.13, .761+.261*sin(j*pi/22)) for j in range(45)]
            q.coil('edge', line, .0067, 5)
    else:
        # Fine returning scrolls in the corners outside the paired holes.
        for face in (-1, 1):
            for u in (-1, 1):
                for v in (-1, 1):
                    points = []
                    for j in range(16):
                        a = j * 2.74 * pi / 15
                        r = .043 - j * .036 / 15
                        points.append((u*(.429+r*cos(a)), face*.069,
                                       .381 + v*(.112 + r*sin(a))))
                    q.coil('edge', points, .0082, 5)


def _carvings(sc, owner, edge):
    """Match each surviving point transform including non-uniform pitch.

    Keep the original pierced panels and bevel modifiers intact. One combined
    overlay is attached to the building's collection, above the platform.
    """
    q = Relief()
    frame = Matrix.Translation(owner.matrix_world.translation)
    inverse = frame.inverted_safe()
    count = 0
    for cloud in sc.objects:
        part = str(cloud.get('asset', '')).removeprefix('qing_')
        if part not in WHITE or cloud.type != 'MESH' or cloud.hide_render or cloud.data.polygons:
            continue
        data = cloud.data
        if 'rot' not in data.attributes or 'size' not in data.attributes:
            continue
        for p, e, s in zip(data.vertices, data.attributes['rot'].data, data.attributes['size'].data):
            tr = (inverse @ cloud.matrix_world @ Matrix.Translation(p.co)
                  @ Euler(e.vector[:]).to_matrix().to_4x4() @ Matrix.Diagonal((*s.vector, 1.)))
            if tr.translation.xy.length > 11.3:
                continue
            lo = len(q.v)
            _incise(q, part)
            for j in range(lo, len(q.v)):
                q.v[j] = tr @ Vector(q.v[j])
            count += 1
    if q.f:
        q.install(owner, frame, {'edge': edge}, 'K07')
    return count, len(q.f)


def _role(part, name):
    if part in WHITE:
        return 'rail' if name.startswith('aqua_') and name.endswith('_marble') else None
    if part == 'plinth':
        return 'foot' if name in ('granite', 'concrete') else None
    if part in ('end', 'juan_ridge'):
        return 'tile' if name in CLAY else None
    if name in WOOD:
        return 'lacquer'
    if name in PAINT or (name == 'limestone' and part in ('beam', 'bracket')):
        return 'green' if part in (GALLERY, HALL) and name == 'teal' else 'pattern'
    if name in CLAY:
        return 'tile'
    if name == 'gold':
        return 'gold'
    if name == 'glazing':
        return 'window'
    if name == 'qingbrick':
        return 'brick'
    if part == GONG and name in ('granite', 'concrete'):
        return 'foot'
    return None


def add(sc, cam, spec):
    key = spec.get('key')
    if key not in BAYS or sc.get('palace_last8'):
        return
    owner = sc.objects.get(BAYS[key][0])
    if not owner:
        return
    active = set(FITTINGS)
    if key in ('K06', 'K07'):
        active.update(SASHES)
    if key == 'K07':
        active.update(WHITE | {'juan_ridge'})
    asset_keys = {'qing_' + p for p in active}
    changes = {}
    def adapted(src, role):
        if (src, role) not in changes:
            mat = src.copy()
            mat.name = src.name + '.' + key + '.' + role
            Finish(mat, key).apply(role)
            changes[src, role] = mat
        return changes[src, role]

    tubes = pans = meshes = 0
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or not obj.data.polygons:
            continue
        if obj.name in BAYS[key] and obj.name in sc.objects:
            part = obj.name
        elif obj.get('asset', '') in asset_keys:
            # The full resolution GN object, never the simplified proxy.
            part = obj['asset'].removeprefix('qing_')
        else:
            continue
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        me = obj.data
        pairs = [(i, m, _role(part, m.name.partition('.')[0]))
                 for i, m in enumerate(me.materials) if m and m.node_tree]
        if any(r in ('lacquer', 'green', 'pattern', 'tile') for _, _, r in pairs):
            a, b = _surface_coordinates(me, part)
            tubes += a
            pans += b
        for i, src, role in pairs:
            if not role:
                continue
            if role == 'foot' and part == GONG:
                # Only the raised hall's vertical skirt, never a tread,
                # landing, sidewalk, pond bank or the courtyard.
                faces = me.polygons
                slot = _get(faces, 'material_index')
                facing = _get(faces, 'normal', 3, 'f4')
                centre = _get(faces, 'center', 3, 'f4')
                where = (slot == i) & (np.abs(facing[:, 2]) < .219) & (centre[:, 2] > .094)
                if not where.any():
                    continue
                slot[where] = len(me.materials)
                me.materials.append(adapted(src, role))
                faces.foreach_set('material_index', slot)
            else:
                me.materials[i] = adapted(src, role)
        me.update()
        meshes += 1
    ornaments = (0, 0)
    if key == 'K07':
        edge = changes.get((bpy.data.materials.get('aqua_d4d1c9_marble'), 'rail'))
        if edge:
            ornaments = _carvings(sc, owner, edge)
    sc['palace_last8'] = key
    print('PALACE8', key, meshes, 'meshes', len(changes), 'finishes',
          tubes, 'rolls', pans, 'pans', ornaments, 'stone details', flush=True)
