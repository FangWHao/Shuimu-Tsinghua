"""On-set finishes for the three heritage exteriors in ReedHerQuad/North.

The front coordinates come from the actual lower faces of the stone bands in
heritagebuildings.xuefront, libraries.old_portal and westgym._facade. All
lengths in metres. Small reliefs follow the published photo details in
refs/research/xuetang/building0.jpg, refs/photos/{07,20}.jpg and
refs/libraries_photos/libO4_00.jpg. Dimensions are visual estimates.
No cameras, lighting, buildings outside the named set or files are changed.
"""
from math import sin, cos, pi, hypot
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

from film_grasslight import Grass


XUE = '清华学堂 | 青砖墙体与西南门廊'
HALL = '老馆 | 中楼 · 门匾及双台阶'
WEST = '前馆 | 三座山墙大券窗'
ROOF = '陶瓦 | '
COURSE = 'Covered edge and toe'
PBR = Path(__file__).resolve().parents[1] / 'assets' / 'pbr'
# Material roles apply only to these meshes, including the one West Gym
# prototype actually used by its eighteen instances.
FACADES = {
    'K01': {XUE: 'academy'},
    'K04': {
        HALL: 'hall',
        '老馆 | 中楼 · 双侧旋梯与卷草栏杆': 'drum',
        '老馆 | 西翼 · 1931 · 米色花岗岩与拱券': 'stack',
        '老馆 | 东翼 · 1919 · 米色花岗岩与拱券': 'stack'},
    'K05': {
        WEST: 'gym',
        '东向柱廊 | 花岗岩双端列与观赛平台': 'stand',
        '柱廊 | 花岗岩陶立克柱': 'shaft',
        '前馆 | 双面顶光带与灰陶瓦屋面': 'skylight',
        '南翼 | 五开间与翼端斜屋面': 'end',
        '北翼 | 五开间与翼端斜屋面': 'end'}
}


def _wing(east):
    """Historic wing axes and the bays flanking the octagonal stair drums.

    The two origins are relative to QC, on either side of the diagonal
    central entrance. These dimensions follow libraries.historic_wing.
    """
    if east:
        dx, dy, start, end = 133.0-125.88, -56.5+22.65, -26.26+1.434, -8.502
    else:
        dx, dy, start, end = 89.86-125.88, -14.94+22.65, 8.834, 28.839-1.744
    c = cos(pi/4)
    s = -c if east else c
    count = round((end - start) / 3.698)
    step = (end - start) / count
    r = min(2.103, step*.56) / 2
    return (dx-dy)*c, (dx+dy)*c, c, s, start, step, count, r


def _front(obj, key):
    # x along the inscription, y towards the interior, z above the local sill.
    material, width, depth, y, z = {
        'K01': ('marble', 5.592, .206, -.364, 9.227 - 1.123 / 2),
        'K04': ('limestone', 2.542, .066, -.176, 3.268 + 3.574 + 1.039 - .825 / 2),
        'K05': ('granite', 33.453, .221, .055, .281 - .565 / 2)
    }[key]
    me = obj.data
    idx = me.materials.find(material)
    matches = []
    for face in me.polygons:
        if face.material_index != idx or len(face.vertices) != 4 or face.normal.z > -.999:
            continue
        pts = [me.vertices[i].co for i in face.vertices]
        u, v = pts[1] - pts[0], pts[0] - pts[3]
        if abs(u.length - width) > .00025 or abs(v.length - depth) > .00025:
            continue
        matches.append((sum(pts, Vector()) / 4, u.normalized()))
    if len(matches) != (3 if key == 'K04' else 1):
        return None
    # Average the centres of the three library tablets.
    centre = sum((c for c, u in matches), Vector()) / len(matches)
    u = matches[0][1]
    v = Vector((-u.y, u.x, 0))
    m = Matrix((u, v, (0, 0, 1))).transposed().to_4x4()
    m.translation = centre - v * y - Vector((0, 0, z))
    return obj.matrix_world @ m


def _courses(me):
    """Tag the real clipped quads in pitched.shingle in rain-flow order.

    Never project a second regular grid over the interlocking rolls, skew
    cuts on hips, chimney flashings or the stepped returns below each toe.
    """
    def get(seq, field, n=1, dtype='i4'):
        a = np.empty(len(seq) * n, dtype=dtype)
        seq.foreach_get(field, a)
        return a.reshape(-1, n) if n > 1 else a

    faces = me.polygons
    start = get(faces, 'loop_start')
    verts = get(me.vertices, 'co', 3, 'f4')
    links = get(me.loops, 'vertex_index')
    clay = np.array([bool(m and m.name.startswith('fired_')) for m in me.materials])
    sel = (get(faces, 'loop_total') == 4) & clay[get(faces, 'material_index')]
    ids = start[sel, None] + np.arange(4)
    a, b, c, d = verts[links[ids]].transpose(1, 0, 2)
    w = np.linalg.norm(b - a, axis=1)
    h = np.linalg.norm((c + d - a - b) / 2, axis=1)
    tile = ((w > .034) & (w < .39) & (h > .223) & (h < .53) &
            (np.abs(b[:, 2] - a[:, 2]) < .007) & (c[:, 2] - b[:, 2] > .038) &
            (get(faces, 'normal', 3, 'f4')[sel, 2] > .52))
    returns = ((w > .034) & (w < .39) & (h > .016) & (h < .044) &
               (np.abs(b[:, 2] - a[:, 2]) < .003) & (c[:, 2] - b[:, 2] > .013))
    st = np.zeros((len(links), 3), dtype='f4')
    st[ids[tile]] = ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))
    st[ids[returns], 2] = -1
    attr = me.attributes.get(COURSE) or me.attributes.new(COURSE, 'FLOAT_VECTOR', 'CORNER')
    attr.data.foreach_set('vector', st.ravel())
    me.update()
    return int(tile.sum()), int(returns.sum())


class Surface(Grass):
    """Extend the material upstream of the existing Principled surface."""
    def __init__(self, mat, key, frame):
        super().__init__(mat)
        self.key = key
        self.cm = self.upstream(self.bs, 'Base Color')
        if not isinstance(self.cm, bpy.types.NodeSocket):
            self.cm = tuple(self.cm)
        self.r = self.upstream(self.bs, 'Roughness')
        self.nor = self.upstream(self.bs, 'Normal', False) or None
        self.p.node.label = 'Stone and clay • metres'
        self.island = self.p.node.outputs['Random Per Island']
        self.frame = frame

    def xyz(self):
        if not hasattr(self, '_xyz'):
            p = self.vec('SUBTRACT', self.p, tuple(self.frame.translation))
            def dot(i):
                n = self.N('VectorMath', 0, 0, 'Facade axis')
                n.operation = 'DOT_PRODUCT'
                self.C(n, 0, p)
                self.C(n, 1, tuple(self.frame.col[i][:3]))
                return n.outputs['Value']
            self._xyz = (dot(0), dot(1), self.split(p)[2])
        return self._xyz

    def field(self, x, y, z):
        n = self.N('CombineXYZ', 0, 0)
        for j, a in enumerate((x, y, z)):
            self.C(n, j, a)
        return n.outputs[0]

    def mineral(self, scale=1.):
        # The luminance distribution of this scan has a median of .460,
        # with 95% of the samples in .27–.69. Its colour is deliberately
        # discarded. The material in the source determines the stone hue.
        name = 'rough_concrete_albedo.jpg'
        path = PBR / name
        if not path.is_file():
            return self.noise(self.p, 45., 3, 'Stone aggregate')
        n = self.N('TexImage', 0, 0, 'Aggregate • vein-free scan')
        n.image = bpy.data.images.load(str(path), check_existing=True)
        n.projection = 'BOX'
        n.projection_blend = .23
        self.C(n, 'Vector', self.vec('SCALE', self.p, scale))
        l = self.N('RGBToBW', 0, 0)
        self.C(l, 0, n.outputs['Color'])
        return l.outputs[0]

    def mask(self, arg, lo, hi, feather=.025):
        return self.math('MULTIPLY', self.band(arg, lo - feather, lo), self.band(arg, hi, hi + feather, 1, 0))

    def stone(self, role):
        b, m, N = self.band, self.math, self.noise
        academy = self.key == 'K01'
        white = self.k in ('limestone', 'cream', 'marble', 'whitepanel')
        grain = self.mineral(.643 if academy else .351)
        trace = N(self.p, 5.8 if academy else 2.84, 3.6, 'Weathered mineral inclusions', .16)
        drips = N(self.vec('MULTIPLY', self.p, (10.8, 10.8, .96)), 1., 3,
                  'Rain below the cornice', .188)
        if academy:
            # Keep the limestone legible under sun and the tablet slightly
            # paler than the dentil band. The lettering is separate geometry.
            ratio = {'limestone': (.774, .814, .872), 'marble': (.804, .842, .891),
                     'cream': (.868, .897, .934), 'whitepanel': (.814, .847, .891)}[self.k]
            self.dye(ratio)
            self.dye(b(self.island, 0, 1, .926, 1.052))
            self.dye(b(grain, .29, .651, .764, 1.149))
            self.dye(b(trace, .312, .686, .845, 1.095))
            x, y, z = self.xyz()
            # Deposits are concentrated just under actual horizontal lips.
            a = self.mask(z, 10.73, 10.959, .068)
            c = self.mask(z, 9.621, 9.781, .117)
            ledge = m('MAXIMUM', a, c)
            rain = m('MULTIPLY', b(drips, .51, .674), b(ledge, 0, 1, .079, .29))
            self.dye((.36, .383, .408), rain, 'Streaks on the upper stone courses')
            if self.k == 'limestone':
                # The old mineral wash breaks along the one exposed nose
                # in photos/07. Keep the recessed sign and shafts intact.
                point = m('MULTIPLY_ADD', trace, .192, 10.827)
                lip = b(m('ABSOLUTE', m('SUBTRACT', z, point)), .011, .057, 1., 0.)
                pit = N(self.p, 11.48, 2.6, 'Open pores at the drip edge', .263)
                loss = m('MULTIPLY', lip, b(pit, .481, .684, 0., .728))
                self.dye((.211, .201, .192), loss)
            self.r = self.mix(self.r, b(grain, .28, .664, .83, .446), .499 if self.k == 'marble' else .34)
            self.bump(grain, .283, .00195, 'Shell fragments in pale stone')
            if self.k == 'marble':
                self.C(self.bs, 'Coat Weight', self.band(trace, .27, .66, .024, .069))
        else:
            # Old library dressed granite is warm grey and its inset panels
            # are a similar stone, with distinctly finer tooling.
            if role == 'tablet':
                ratio = (.459, .449, .451)
            elif role == 'carved':
                ratio = (.541, .513, .481)
            elif self.key == 'K04':
                ratio = (.743, .722, .701) if white else (.973, .922, .906)
            else:
                ratio = (.784, .812, .884) if not white else (.69, .733, .768)
            self.dye(ratio)
            self.dye(b(self.island, .05, .96, .918, 1.066))
            self.dye(b(grain, .329, .599, .715, 1.18))
            self.dye(b(trace, .297, .701, .78, 1.146))
            self.dye((.681, .647, .605), b(drips, .507, .69, 0, .48))
            self.r = self.mix(self.r, b(grain, .302, .646, .842, .412), .444)
            self.bump(grain, .284, .0038, 'Tool grain')
            if role in ('stand', 'stair', 'shaft'):
                self.terrace(role, trace)
        if self.k == 'limestone' and role in ('tablet', 'carved'):
            # Reduce the old white-stone sheen on the warm cut relief.
            self.C(self.bs, 'Specular IOR Level', .244)

    def terrace(self, role, trace):
        m, b = self.math, self.band
        x, y, z = self.xyz()
        if role == 'shaft':
            self.dye((.576, .591, .618), b(z, .62, 1.18, .59, 0.))
            self.dye((.456, .461, .471), b(z, 3.553, 3.95, 0., .384))
            return
        if role == 'stand':
            front = m('MULTIPLY', b(y, -4.084, -4.153), self.mask(z, -.03, .632))
            upper = m('MULTIPLY', b(y, -4.114, -4.174), self.mask(z, 3.997, 4.786))
            extent = m('MAXIMUM', front, upper)
            scale = 24. / 31.90
        else:
            extent = m('MULTIPLY', self.mask(y, -8.34, -1.912), self.mask(z, -.01, 3.283))
            extent = m('MULTIPLY', extent, self.mask(x, -3.007, 3.007))
            scale = 6. / 5.994
        station = m('MULTIPLY', x, scale)
        edge = m('ABSOLUTE', m('SUBTRACT', station, m('ROUND', station)))
        joint = m('MULTIPLY', b(edge, .003, .019, 1, 0), extent)
        self.dye((.384, .394, .417), joint, 'Recessed cross joints on long treads')
        self.dye(b(trace, .292, .724, .894, 1.08), extent)
        self.r = self.mix(self.r, .789, joint)
        self.bump(m('SUBTRACT', 1., joint), .327, .0027, 'Softened stone arris')

    def random(self, x, y, z, label):
        n = self.N('TexWhiteNoise', 0, 0, label)
        n.noise_dimensions = '3D'
        self.C(n, 'Vector', self.field(x, y, z))
        return n.outputs['Value']

    def brick(self):
        # red_brick_03 has five brick lengths and fourteen courses. Shift
        # albedo, tangent normals and roughness together by whole units.
        m, b = self.math, self.band
        images = [n for n in self.n.ns if n.type == 'TEX_IMAGE' and n.image and
                  n.image.name.startswith('red_brick_03_')]
        albedo = next((n for n in images if '_albedo' in n.image.name), None)
        if not albedo:
            return
        uv = self.upstream(albedo, 'Vector')
        if self.key == 'K01':
            # Five brick courses between each of the model's 477 mm reveals.
            # The scan's first bed joint lies .073 courses below its origin.
            uv = self.vec('MULTIPLY', uv, (1, .095 / .0954, 1))
            uv = self.vec('ADD', uv, (0, (5 - .073 - .511 / .0954) / 14, 0))
            for n in images:
                self.C(n, 'Vector', uv)
        offset = self.vec('ADD', uv, (.4, 6. / 14., 0.), 'Two stretchers and six courses')
        phase = b(self.noise(self.p, .457, 3, 'Repointed areas', .218), .456, .549)
        for n in images:
            patch = self.N('TexImage', 0, 0, 'Parallel brick bond')
            patch.image = n.image
            patch.interpolation = n.interpolation
            self.C(patch, 'Vector', offset)
            old = n.outputs['Color']
            targets = [link.to_socket for link in old.links]
            new = self.mix(old, patch.outputs['Color'], phase)
            for dst in targets:
                self.n.links.new(new, dst)
            if n == albedo:
                base = new
        # Neutral mortar and the warm body are measurable in the original
        # linear scan, even when the final output is greyscale Qing brick.
        ch = self.N('SeparateColor', 0, 0, 'Clay / lime')
        self.C(ch, 0, base)
        ratio = m('DIVIDE', ch.outputs[1], m('ADD', ch.outputs[0], .0018))
        mortar = b(ratio, .627, .858)
        u, v, _ = self.split(uv)
        row = m('FLOOR', m('MULTIPLY_ADD', v, 14., .073))
        shift = m('ADD', m('FRACT', m('MULTIPLY', row, .5)), .074)
        col = m('FLOOR', m('MULTIPLY_ADD', u, 5., shift))
        kiln = self.random(col, row, 13., 'Tone per stretcher')
        body = m('SUBTRACT', 1., mortar)
        if self.key == 'K01':
            self.dye((.911, .983, 1.037))
            self.dye((.549, .552, .564), mortar, 'Recessed grey lime mortar')
            self.dye(b(kiln, .031, .97, .862, 1.157), body)
            self.bump(body, .297, .0074, 'Grey brick standing proud')
        else:
            colour = (.954, .971, .984) if self.key == 'K04' else (.886, .823, .814)
            self.dye(colour)
            self.dye(self.mix((.746, .823, .912), (1.243, 1.167, 1.074), kiln), body)
            self.cm = self.mix(self.cm, (.233, .193, .158), m('MULTIPLY', .364, mortar),
                               label='Warm lime between fired units')
            # The old material displaced the bright joints towards the lens.
            binder = self.n.ns.get('Brick and recessed binder')
            if binder:
                self.C(binder, 'Height', body)
                self.C(binder, 'Distance', .0104)
        self.r = self.mix(self.r, .867, m('MULTIPLY', .426, mortar))

    def covering(self):
        m, b = self.math, self.band
        gym = self.key == 'K05'
        self.dye((.82, .968, 1.173) if gym else (.839, .878, .914))
        if self.k == 'gymtile':
            # The sloped interlocks are thin cylinders on the original
            # roof. Retain their real sections and match the new clay.
            self.dye((1.018, 1.089, 1.256))
            self.r = self.mix(self.r, .561, .42)
            return
        st = self.N('Attribute', 0, 0, 'Existing tile course • corners')
        st.attribute_name = COURSE
        u, v, tag = self.split(st.outputs['Vector'])
        face = m('MAXIMUM', tag, 0.)
        toe = m('LESS_THAN', tag, -.5)
        side = m('MINIMUM', u, m('SUBTRACT', 1., u))
        groove = m('MULTIPLY', face, b(side, .008, .071, 1., 0.))
        lap = m('MULTIPLY', face, b(v, .765, .989))
        shade = m('MAXIMUM', m('MULTIPLY', groove, .427), m('MULTIPLY', lap, .538))
        self.dye((.262, .271, .302), m('MAXIMUM', shade, m('MULTIPLY', .635, toe)),
                 'Sheltered butt and side channels')
        lip = m('MULTIPLY', face, b(v, .0, .115, .162, .0))
        self.dye((1.821, 1.859, 1.898), lip)
        self.r = self.mix(self.r, .823, shade)
        crown = m('MULTIPLY', face, m('MULTIPLY', u, m('SUBTRACT', 1., u)))
        self.bump(crown, .451, .042 if gym else .026, 'Slight transverse crown')

    def glazing(self, role):
        m, b = self.math, self.band
        x, y, z = self.xyz()
        # Each front is one continuous glass sheet with separate muntins.
        # The pane boundaries below coincide with their exact positions.
        if role == 'pair':
            head = m('GREATER_THAN', z, 8.016)
            half = m('SUBTRACT', m('ABSOLUTE', x), 1.057)
            cols = m('MULTIPLY_ADD', head, 1 / .829, 1 / .829)
            col = m('FLOOR', m('MULTIPLY', half, cols))
            seed = self.random(col, head, m('GREATER_THAN', x, 0.), 'Two transoms and their fanlights')
        elif role == 'lancet':
            bay = m('ROUND', m('MULTIPLY', x, 1 / 3.776))
            u = m('MULTIPLY_ADD', bay, -3.776, x)
            col = m('FLOOR', m('MULTIPLY_ADD', u, 7 / 2.484, 3.5))
            row = m('FLOOR', m('MULTIPLY', m('SUBTRACT', z, 8.601), 1 / .848))
            row = m('ADD', m('MINIMUM', row, 2), m('GREATER_THAN', z, 10.94284))
            seed = self.random(col, row, bay, 'Seven lights between the arches')
        elif role in ('east', 'west'):
            ox, oy, c, s, start, step, _, r = _wing(role == 'east')
            u = m('MULTIPLY_ADD', m('SUBTRACT', x, ox), c, m('MULTIPLY', m('SUBTRACT', y, oy), s))
            u = m('SUBTRACT', u, start)
            bay = m('FLOOR', m('MULTIPLY', u, 1. / step))
            rel = m('SUBTRACT', m('MULTIPLY_ADD', bay, -step, u), step*.5)
            col = m('FLOOR', m('MULTIPLY_ADD', rel, 3. / r, 3.))
            row = m('FLOOR', m('MULTIPLY', m('SUBTRACT', z, 3.906), 4. / (9.037-r-3.906)))
            row = m('ADD', m('MINIMUM', row, 4), m('GREATER_THAN', z, 9.037-.48*r))
            seed = self.random(col, row, bay, 'Reading room • six lights to a bay')
        elif role == 'fan':
            bay = m('ROUND', m('MULTIPLY', x, 1 / 10.372))
            u = m('MULTIPLY_ADD', bay, -10.372, x)
            col = m('FLOOR', m('MULTIPLY_ADD', u, 5 / 5.381, 2.5))
            row = m('FLOOR', m('MULTIPLY', m('SUBTRACT', z, 6.973), 4 / 3.134))
            seed = self.random(col, row, bay, 'Five lights below each gable')
        elif role == 'zenith':
            col = m('FLOOR', m('MULTIPLY_ADD', x, 54 / 25.746, 27.))
            row = m('GREATER_THAN', z, 14.683 - 2.26 * 4.82 / 8.829 + .069)
            seed = self.random(col, row, 8., 'Ventilating roof lights')
        else:
            seed = self.island
        trans = next((n for n in self.n.ns if n.type == 'BSDF_TRANSPARENT'), None)
        mix = self.out.inputs['Surface'].links[0].from_node
        if not trans or mix.type != 'MIX_SHADER':
            return
        sky = role == 'zenith'
        low = {'pair': (.752, .812, .862), 'lancet': (.679, .738, .778),
               'fan': (.562, .634, .714), 'zenith': (.653, .779, .842)}.get(role, (.807, .866, .889))
        high = (.873, .916, .959) if role == 'fan' else (.971, .991, .997)
        old = self.upstream(trans, 0)
        self.C(trans, 0, self.mult(old, self.mix(low, high, seed), label='Tint within surviving panes'))
        # Keep the existing Fresnel and shadow-ray mask in the light path.
        gain = b(seed, 0., 1., 1.289, 1.849) if sky else b(seed, 0., 1., .881, 1.383)
        self.C(mix, 0, m('MULTIPLY', self.upstream(mix, 0), gain, limit=True))
        self.r = self.mix(self.r, b(seed, 0., 1., .054, .143), .436)
        self.dye((.882, .97, .989) if sky else (.972, .988, 1.))

    def ivy(self):
        # Each folded leaf already has geometry, material and transmission.
        # Give the foliage nearest the wall a cooler, darker pigment than
        # on the protruding shoots. No additional strands or shadow rays.
        m, b = self.math, self.band
        depth = b(self.xyz()[1], -.225, -.56, 0., .24)
        shoot = self.noise(self.vec('MULTIPLY', self.p, (1.38, 1.38, .433)), 1.,
                           3.2, 'Trailing shoots at the wing eaves', .287)
        light = b(m('MULTIPLY_ADD', shoot, .76, depth), .308, .662)
        pigment = self.mix((.401, .51, .643), (1.041, 1.086, 1.047), light)
        pigment = self.mult(pigment, b(self.island, .013, .986, .785, 1.18))
        self.dye(pigment)
        tr = next((n for n in self.n.ns if n.type == 'BSDF_TRANSLUCENT'), None)
        if tr:
            self.C(tr, 0, self.mult(self.upstream(tr, 0), pigment))
        self.r = self.mix(self.r, b(light, 0., 1., .785, .461), .36)

    def small(self, role):
        b = self.band
        grit = self.noise(self.p, 36., 2.3, 'Fine pits and oxidation')
        if role == 'script':
            self.dye(self.mix((.493, .514, .552), (1.07, 1.013, 1.016), grit))
            self.r = b(grit, .262, .744, .334, .637)
            self.bump(grit, .287, .00139, 'Weathered black finish')
        elif role == 'slot':
            self.dye((.214, .23, .25))
            self.dye(b(grit, .28, .72, .78, 1.17))
        elif role == 'timber':
            self.dye((.824, .86, .911))
            self.dye(b(self.island, 0, 1, .888, 1.087))
            self.r = self.mix(self.r, b(grit, .291, .734, .266, .522), .44)
        elif role == 'coping':
            # In the photograph the gable is brick-coloured up to its
            # coping. The stone at the bottom of the arches stays grey.
            high = b(self.xyz()[2], 9.75, 10.04)
            cap = self.mult((.126, .063, .048), b(grit, .272, .711, .74, 1.197))
            self.cm = self.mix(self.cm, cap, self.math('MULTIPLY', .858, high))
        elif role == 'arch':
            self.dye((.642, .761, .832))
            self.dye(b(self.island, .03, .97, .784, 1.139))
            self.dye(b(grit, .274, .739, .82, 1.097))
        elif role == 'header':
            self.cm = self.mult((.15, .054, .037), b(self.island, 0, 1, .763, 1.217))
            self.dye(b(grit, .28, .713, .76, 1.249))
            self.dye(b(self.mineral(.48), .24, .68, .789, 1.149))
            self.r = b(grit, .277, .72, .846, .692)
            self.bump(grit, .241, .0038, 'Fired header')

    def apply(self, role):
        if role == 'brick':
            self.brick()
        elif role in ('stone', 'carved', 'tablet', 'stair', 'stand', 'shaft'):
            self.stone(role)
        elif role == 'clay':
            self.covering()
        elif role in ('pair', 'lancet', 'east', 'west', 'fan', 'zenith', 'lights'):
            self.glazing(role)
        elif role == 'ivy':
            self.ivy()
        else:
            self.small(role)
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        if self.nor is not None:
            self.C(self.bs, 'Normal', self.nor)
        # In particular retain OutputAOV nodes in the source: the camera
        # response uses a sample-filtered distance to the first surface.
        self.mat['heritage_finish'] = role


class Relief:
    """Small closed profiles and casts. One added mesh per camera setup."""
    def __init__(self):
        self.v, self.f, self.id, self.sm = [], [], [], []
        self.slots = {}

    def emit(self, mat, points, faces, smooth=0):
        start = len(self.v)
        self.v.extend(points)
        slot = self.slots.setdefault(mat, len(self.slots))
        for j, loop in enumerate(faces):
            self.f.append(tuple(start + i for i in loop))
            self.id.append(slot)
            self.sm.append(j < smooth)

    def fillet(self, mat, x, span, back, face):
        # A moulding described from bottom to top, including the drip nose.
        p = [(back, face[0][1]), *face, (back, face[-1][1])]
        n = len(p)
        side = [(i, i+n, n+(i+1) % n, (i+1) % n) for i in range(n)]
        pts = [(x + a, y, z) for a in (-span/2, span/2) for y, z in p]
        self.emit(mat, pts, side + [tuple(range(n)), tuple(reversed(range(n, 2*n)))])

    def block(self, mat, x, w, front, back, low, high):
        self.fillet(mat, x, w, back, [(front, low), (front, high)])

    def panel(self, mat, poly, front, back):
        n = len(poly)
        if sum(x * zz - xx * z for (x, z), (xx, zz) in zip(poly, poly[1:] + poly[:1])) < 0:
            poly = list(reversed(poly))
        pts = [(x, y, z) for y in (front, back) for x, z in poly]
        sides = [(i, i+n, n+(i+1) % n, (i+1) % n) for i in range(n)]
        self.emit(mat, pts, sides + [tuple(range(n)), tuple(reversed(range(n, 2*n)))])

    def band(self, mat, x, z, rx, rz, dr, front, back, a=0., b=pi, n=28):
        arcs = [a + i * (b - a) / n for i in range(n+1)]
        outer = [(x + (rx+dr)*cos(t), z + (rz+dr)*sin(t)) for t in arcs]
        inner = [(x + rx*cos(t), z + rz*sin(t)) for t in reversed(arcs)]
        self.panel(mat, outer + inner, front, back)

    def rings(self, mat, p, n):
        top = len(p) - n
        side = [(j+i, j+(i+1) % n, j+n+(i+1) % n, j+n+i)
                for j in range(0, top, n) for i in range(n)]
        self.emit(mat, p, side + [tuple(reversed(range(n))), tuple(range(top, top+n))], len(side))

    def turn(self, mat, x, y, profile, n=36, towards=False):
        p = []
        for r, z in profile:
            for i in range(n):
                a = 2*pi*i/n
                px, py = r*cos(a), r*sin(a)
                p.append((x + px, -z, y + py) if towards else (x + px, y + py, z))
        self.rings(mat, p, n)

    def coil(self, mat, points, radius, n=6):
        seq = [Vector(v) for v in points]
        profile = []
        for i, centre in enumerate(seq):
            t = (seq[min(i+1, len(seq)-1)] - seq[max(0, i-1)]).normalized()
            u = Vector((0, -1, 0)).cross(t).normalized()
            v = t.cross(u)
            r = radius * (1.0 - .235 * i / (len(seq)-1))
            for j in range(n):
                a = 2*pi*j/n
                profile.append(centre + u * (r*cos(a)) + v * (r*sin(a)))
        self.rings(mat, profile, n)

    def leaf(self, mat, x, y, z, dx, dz, width, relief, slope=0.):
        # Rounded tip, tapering stem and a narrow raised central vein.
        length = hypot(dx, dz)
        p = []
        section = [(-.82, -.16), (.82, -.16), (1., .33), (.62, .65),
                   (.22, .54), (0, 1.), (-.22, .54), (-.62, .65), (-1., .33)]
        for t, taper in ((0., .18), (.38, .786), (.73, 1.), (.93, .63), (1., .098)):
            for u, v in section:
                s = u * taper * width
                p.append((x + t*dx - s*dz/length, y + slope*t*dz - v*relief*taper,
                          z + t*dz + s*dx/length))
        self.rings(mat, p, len(section))

    def install(self, owner, frame, materials, key):
        if not self.f:
            return
        name = 'Heritage • ' + key + ' • relief'
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for slot in self.slots:
            me.materials.append(materials[slot])
        me.polygons.foreach_set('material_index', np.asarray(self.id, dtype='i4'))
        me.polygons.foreach_set('use_smooth', np.asarray(self.sm, dtype=bool))
        me.update()
        obj = bpy.data.objects.new(name, me)
        owner.users_collection[0].objects.link(obj)
        obj.matrix_world = frame
        return obj


def _academy(q):
    # Five pairs of little metal fixing discs above and below the inscription.
    for i in range(-2, 3):
        for side in (-1, 1):
            for z in (8.938, 9.519):
                q.turn('pin', 1.21*i + side*.031, z,
                       [(.016, .517), (.016, .524), (.0113, .526), (.0091, .531)], 10, True)

    q.fillet('ivory', 0., 5.56, -.482,
             [(-.551, 9.681), (-.562, 9.693), (-.574, 9.72), (-.609, 9.735), (-.609, 9.773)])
    for i in range(-26, 27):
        q.block('pale', i * .1026, .056, -.581, -.506, 9.613, 9.707)
    q.fillet('ivory', 0., 5.594, -.468,
             [(-.598, 8.738), (-.595, 8.774), (-.576, 8.781), (-.56, 8.798), (-.53, 8.81)])
    # The actual columns continue behind the entablature. Add the visible
    # necking immediately under its soffit, with two small ovolo mouldings.
    for s in (-1, 1):
        x = s * 2.348
        q.turn('pale', x, -.139, [(.202, 8.329), (.218, 8.337), (.221, 8.349),
               (.219, 8.365), (.207, 8.372), (.208, 8.492), (.223, 8.496),
               (.224, 8.516), (.236, 8.525), (.255, 8.548), (.26, 8.565), (.259, 8.582)])
        q.block('ivory', x, .564, -.423, .145, 8.567, 8.626)
        # The recessed loggia has shallow elliptical arches, not a round
        # arch over the glazing. Keep the original opening and its fanlight.
        x = s * 1.057
        q.band('ivory', x, 8.462, .83, .298, .101, 1.228, 1.315)
        q.band('ivory', x, 8.466, .913, .381, .027, 1.207, 1.258)
        q.panel('ivory', [(x-.059, 8.769), (x+.059, 8.769), (x+.081, 8.917),
                            (x+.04, 8.949), (x-.04, 8.949), (x-.081, 8.917)], 1.183, 1.304)
        for xx in (s * 3.36, s * 3.906):
            # Narrow console fascias sweep across the rough support blocks.
            # Leave the sides of the stepped bracket visible from the west.
            nose = [(-.676, 8.87), (-.681, 8.946), (-.747, 9.088), (-.84, 9.373),
                    (-.959, 9.743), (-1.035, 9.989), (-1.036, 10.171)]
            q.fillet('ivory', xx, .266, -.604, nose)
            q.fillet('ivory', xx, .179, -.576,
                     [(-.657, 8.782), (-.677, 8.796), (-.676, 8.877)])
            q.fillet('ivory', xx, .297, -.882,
                     [(-1.038, 10.159), (-1.058, 10.186), (-1.058, 10.232)])
            for d in (-1, 1):
                q.fillet('pale', xx + d*.106, .024, -.621,
                         [(y-.01, h+.012) for y, h in nose[:-1]])
                pts = []
                for k in range(25):
                    a = k * 3.11 * pi / 24
                    r = .057 - .046 * k / 24
                    pts.append((xx + d*(.061 + r*cos(a)), -1.042, 10.096 + r*sin(a)))
                q.coil('pale', pts, .0122)
            q.leaf('pale', xx, -.976, 9.807, .0, .165, .043, .038, slope=-.31)
    # Deep upper arris, stepped soffit and fine fluting between the parapets.
    q.fillet('ivory', 0, 9.608, -.867,
             [(-.971, 10.649), (-.991, 10.694), (-1.032, 10.712),
              (-1.075, 10.724), (-1.087, 10.762)])
    for i in range(28):
        q.block('ivory', -4.571 + i * 9.142 / 27, .154, -.969, -.807, 10.199, 10.251)
    q.fillet('ivory', 0, 5.575, -.348, [(-.408, 11.037), (-.422, 11.069), (-.422, 11.102)])
    for i in range(-29, 30):
        if abs(i) >= 2:
            q.block('pale', i*.092, .038, -.397, -.349, 11.094, 11.435)
    # A single small blank cartouche interrupts the upper flutings.
    for size, y in ((.156, -.412), (.129, -.426)):
        p = [(-.72, -1), (.72, -1), (1, -.72), (1, .72),
             (.72, 1), (-.72, 1), (-1, .72), (-1, -.72)]
        q.panel('ivory', [(x*size, 11.254 + z*size) for x, z in p], y, -.355 if size>.15 else -.389)
    q.block('ivory', 0, 5.561, -.428, -.313, 11.402, 11.488)


def _cap(q, x):
    # The two ionic spirals and the central boss already exist. Add the fan
    # leaves, the smaller returning scrolls and the three oval beads seen in
    # the detail of libO4_00. Front is negative y.
    z = 9.963
    q.fillet('carved', x, 1.042, -.202,
             [(-.277, z+.297), (-.303, z+.327), (-.308, z+.36), (-.332, z+.377),
              (-.339, z+.399), (-.328, z+.424)])
    q.fillet('carved', x, .923, -.163,
             [(-.243, z-.389), (-.282, z-.377), (-.297, z-.35), (-.279, z-.327)])
    for j in range(-3, 4):
        a = j * .252
        q.leaf('carved', x+.032*sin(a), -.253, z+.016,
               .248*sin(a), .299*cos(a), .032 if j else .043, .087)
    for s in (-1, 1):
        points = [(x+s*.196, -.277, z+.198), (x+s*.179, -.278, z+.089)]
        for j in range(23):
            a = -j * 3.13 * pi / 22
            r = .093 - .076*j/22
            points.append((x+s*(.087+r*cos(a)), -.286, z-.055+r*sin(a)))
        q.coil('carved', points, .024, 7)
        for i in range(4):
            q.leaf('carved', x+s*(.264-.011*i), -.244, z-.319+.071*i,
                   s*.095, .142, .035, .061)
    for j in (-1, 0, 1):
        xx = x + j * .155
        q.turn('carved', xx, z-.234, [(.068, .225), (.069, .268), (.049, .294), (.018, .305)], 12, True)
        pts = [(xx+.072*cos(a*pi/9), -.272, z-.234+.082*sin(a*pi/9)) for a in range(19)]
        q.coil('carved', pts, .014)


def _library(q):
    # The original radius, bed joints and brick reveals stay put. Extend
    # individual splayed headers by 9–22 mm to cast short, distinct shadows.
    for x in (-3.776, 0., 3.776):
        z = 10.297
        for j, (r, w, depth) in enumerate(((1.259, .098, .059), (1.379, .064, .101), (1.465, .153, .069))):
            for i in range(38):
                step = (pi - .034) / 38
                a = .017 + step * i
                lift = .0148 + .0059 * sin(7.31*i+3.1*j+x)
                q.band('header', x, z, r+.002, r+.002, w-.004,
                       -depth-lift, -depth+.009, a+.0039, a+step-.0039, 2)
        q.fillet('carved', x, 3.084, -.125,
                 [(-.194, 8.449), (-.22, 8.461), (-.22, 8.493),
                  (-.243, 8.507), (-.243, 8.531), (-.224, 8.551)])
    for x in (-5.664, -1.888, 1.888, 5.664):
        _cap(q, x)
    # On the retreating wings only the widest ring is resolved. Align the
    # bed joints of that ring to the original spokes in libraries.arch_sash.
    for east in (False, True):
        ox, oy, c, s, start, step, count, r = _wing(east)
        first = len(q.v)
        n = max(18, round(31*r))
        delta = (pi-.034) / n
        for j in range(count):
            x = start + step * (j+.5)
            for i in range(n):
                a = .017 + delta*i
                q.band('header', x, 9.037-r, r+.225, r+.225, .149,
                       -.083-.005*sin(4.*x+i*1.476), -.056, a+.004, a+delta-.004, 2)
        for i in range(first, len(q.v)):
            x, y, z = q.v[i]
            q.v[i] = (ox+c*x-s*y, oy+s*x+c*y, z)


def _gym(q):
    # Diamond-shaped openings beneath the coping in refs/photos/20.jpg.
    # Inset dark faces and thin brick jambs avoid altering the sealed shell.
    for s in (-1, 1):
        for a in (4.247, 5.173, 6.087, 14.897):
            x = a*s
            z = 9.791
            def diamond(r):
                return [(x-r, z), (x, z-r), (x+r, z), (x, z+r)]
            outer, inner = diamond(.145), diamond(.096)
            for j in range(4):
                q.panel('vent', [outer[j-1], outer[j], inner[j], inner[j-1]], -.041, .012)
            q.panel('recess', inner, -.011, .013)
    # Jointed slab ends above the platform. The pier positions and railing
    # on the original gym are untouched.
    step = 31.90 / 24
    for j in range(-12, 12):
        q.fillet('shelf', (j+.5)*step, step-.011, -4.165,
                 [(-4.211, 4.658), (-4.256, 4.69), (-4.257, 4.753), (-4.241, 4.773)])


def _layout(tree):
    # Keep every output (including the camera AOV) and arrange by dependency.
    dependencies = {}
    for link in tree.links:
        dependencies.setdefault(link.from_node, []).append(link.to_node)
    rank, row = {}, {}
    def depth(n):
        if n not in rank:
            rank[n] = 1 + max((depth(v) for v in dependencies.get(n, ())), default=-1)
        return rank[n]
    for n in tree.nodes:
        d = depth(n)
        n.location = (1370 - d * 294, 525 - row.get(d, 0))
        row[d] = row.get(d, 0) + {'BSDF_PRINCIPLED': 845, 'TEX_IMAGE': 348,
                                   'TEX_NOISE': 487, 'NEW_GEOMETRY': 349}.get(n.type, 299)


def _centres(obj, frame):
    me = obj.data
    points = np.empty(3 * len(me.vertices), dtype='f4')
    starts = np.empty(len(me.polygons), dtype='i4')
    indices = np.empty(len(me.loops), dtype='i4')
    me.vertices.foreach_get('co', points)
    me.polygons.foreach_get('loop_start', starts)
    me.loops.foreach_get('vertex_index', indices)
    pos = points.reshape(-1, 3)[indices]
    c = np.add.reduceat(pos, starts, axis=0, dtype='f8')
    c /= np.diff(np.append(starts, len(pos)))[:, None]
    origin = frame.inverted_safe() @ obj.matrix_world
    return (c @ np.array(origin.to_3x3()).T + np.array(origin.translation)).T


def _assign(obj, part, frame, finish):
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    me = obj.data
    old = np.empty(len(me.polygons), dtype='i4')
    me.polygons.foreach_get('material_index', old)
    after = old.copy()
    allow = True
    special = {}
    if part in ('academy', 'hall', 'gym', 'stack'):
        x, y, z = _centres(obj, frame)
        if part == 'academy':
            # Do not recolour the classrooms and the other wings of the
            # large monolithic Academy mesh behind the front loggia.
            allow = (np.abs(x) < 11.9) & (y < 5.3) & (z > 2.)
            special['glazing'] = ('pair', (np.abs(y-1.392) < .007) & (np.abs(x) < 1.921))
        elif part == 'hall':
            allow = (np.abs(x) < 10.51) & (y < .922)
            special['limestone'] = ('tablet', (np.abs(x) < 5.092) & (np.abs(y+.176) < .036) &
                                    (np.abs(z-7.881) < .418))
            special['glazing'] = ('lancet', (np.abs(y-.199) < .005) & (np.abs(x) < 5.033) &
                                  (z > 8.595) & (z < 11.545))
        elif part == 'stack':
            east = obj.name.startswith('老馆 | 东翼')
            ox, oy, c, s, start, step, n, r = _wing(east)
            along = (x-ox)*c+(y-oy)*s
            across = (y-oy)*c-(x-ox)*s
            pane = ((np.abs(across-.199) < .005) & (along > start) &
                    (along < start+step*n) & (z > 3.901) & (z < 9.041))
            special['glazing'] = ('east' if east else 'west', pane)
        else:
            special['glazing'] = ('fan', (np.abs(y-.184) < .005) & (z > 6.969) & (z < 10.109))
    counts = (0, 0)
    if part == 'roof':
        counts = _courses(me)
    for i, src in enumerate(list(me.materials)):
        if not src:
            continue
        name = src.name.partition('.')[0]
        role = None
        if part == 'roof':
            if name.startswith(('fired_buff', 'fired_oxide')):
                role = 'clay'
        elif part == 'ivy':
            if name.startswith('fol_'):
                role = 'ivy'
        elif name == 'glazing':
            role = 'zenith' if part == 'skylight' else 'lights'
        elif name in ('oxblood', 'rosebrick'):
            role = 'brick'
        elif part == 'academy':
            role = {'historicSlab': 'brick', 'marble': 'stone', 'cream': 'stone',
                    'limestone': 'stone', 'whitepanel': 'stone', 'wood': 'timber',
                    'ink': 'script', 'plinth': 'slot'}.get(name)
        elif name in ('granite', 'limestone', 'layerstone'):
            role = part if part in ('shaft', 'stand') else (
                'stair' if part == 'hall' and name == 'granite' else 'stone')
        elif name == 'stone' and part == 'hall':
            role = 'stair'
        elif name == 'floorstone' and part == 'stand':
            role = 'stand'
        elif name == 'gymtile':
            role = 'clay'
        elif part == 'gym':
            role = {'historicSlab': 'coping', 'red': 'arch', 'redwood': 'arch'}.get(name)
        if role is None:
            continue
        selected = (old == i) & allow
        if name in special:
            detail, where = special[name]
            detail_mask = selected & where
            if detail_mask.any():
                after[detail_mask] = len(me.materials)
                me.materials.append(finish(src, detail))
            selected &= ~where
        if selected.any():
            mat = finish(src, role)
            if selected.sum() == (old == i).sum():
                me.materials[i] = mat
            else:
                after[selected] = len(me.materials)
                me.materials.append(mat)
    if np.any(after != old):
        me.polygons.foreach_set('material_index', after)
    me.update()
    return counts


def add(sc, cam, spec):
    key = spec.get('key')
    if key not in FACADES or sc.get('heritage_facade'):
        return
    owner = sc.objects.get(next(iter(FACADES[key])))
    if owner is None or owner.type != 'MESH':
        return
    frame = _front(owner, key)
    if frame is None:
        print('HERITAGE', key, 'no matching entrance datum, source unchanged', flush=True)
        return
    instances = {}
    def finish(src, role):
        if (src, role) not in instances:
            mat = src.copy()
            mat.name = src.name + '.' + key + '.' + role
            Surface(mat, key, frame).apply(role)
            _layout(mat.node_tree)
            instances[src, role] = mat
        return instances[src, role]

    meshes = tiles = returns = 0
    for name, part in FACADES[key].items():
        # The shaft is a hidden, direct input of the gym's scatter node.
        obj = bpy.data.objects.get(name) if part == 'shaft' else sc.objects.get(name)
        if not obj or obj.type != 'MESH' or not obj.data.polygons:
            continue
        _assign(obj, part, frame, finish)
        meshes += 1
        roof = sc.objects.get(ROOF + name)
        if roof and part in ('hall', 'stack', 'skylight', 'end'):
            t, r = _assign(roof, 'roof', frame, finish)
            tiles += t
            returns += r
            meshes += 1
    q = Relief()
    mats = bpy.data.materials
    if key == 'K01':
        _academy(q)
        slots = {'pin': mats['agedbronze'], 'ivory': finish(mats['limestone'], 'stone'),
                 'pale': finish(mats['marble'], 'stone')}
    elif key == 'K04':
        _library(q)
        slots = {'carved': finish(mats['limestone'], 'carved'), 'header': finish(mats['cream'], 'header')}
    else:
        _gym(q)
        slots = {'vent': finish(mats['red'], 'arch'), 'recess': mats['iron'],
                 'shelf': finish(mats['layerstone'], 'stand')}
        for j in range(8):
            ivy = bpy.data.objects.get('西体 | 檐下爬山虎 ' + str(j+1))
            if ivy and ivy.get('asset') == 'wgIvy' + str(j):
                _assign(ivy, 'ivy', frame, finish)
                meshes += 1
    q.install(owner, frame, slots, key)
    sc['heritage_facade'] = key
    print('HERITAGE', key, meshes, 'meshes', len(instances), 'surfaces',
          tiles, 'tiles', returns, 'returns', len(q.f), 'relief faces', flush=True)
