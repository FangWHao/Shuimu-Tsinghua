"""Camera-department additions for the two existing library interiors.

The Yifu grid is the 15 by 15 lantern in libraries.yifu_shell. The Kaifeng
screen is the 480-blade cylinder in modern.kf_interior. Work in the two
architects' coordinate systems, never in camera or pixel coordinates.
Reference photographs in refs/libraries_photos/yifu-library{0,3}.png and
refs/modern_photos/K_{05,06,07}.jpg informed finishes and hardware. Small
construction details and finish colours are visual estimates. All changes
are made to the current take in memory.
"""
from math import cos, sin, pi, tau, radians, sqrt, atan2
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

from film_academy_finish import PBR, Relief, Surface, _layout


WING = '逸夫馆 | 主体 · 北翼书库与三联窄窗'
STAIR = '逸夫馆 | 目录厅 · 主楼梯与悬挑梯段'
DESK = '逸夫馆 | 中庭 · 目录桌与开架阅览'
FLOOR = '扇形通廊 | 地板与楼梯'
SCREEN = '内院 | 垂直木格栅与金属收边'
DOME = '玻璃穹顶 | 环梁、撑杆与细百叶'
BLADE = 'Kaifeng veneer strip'


def _axes(sc, key):
    if key == 'I08':
        ob = sc.objects['逸夫馆 | 东门 · 独立砖拱与通高玻璃']
        angle = 93.75
    else:
        ob = sc.objects[FLOOR]
        angle = 2.119642640613
    frame = Matrix.Rotation(radians(angle), 4, 'Z')
    frame.translation = ob.matrix_world.translation
    return frame


class Finish(Surface):
    def coat(self, weight, roughness):
        self.C(self.bs, 'Coat Weight', weight)
        self.C(self.bs, 'Coat Roughness', roughness)

    def patch(self, image, coords, label):
        tex = self.N('TexImage', 0, 0, label)
        tex.image = bpy.data.images.load(str(PBR / image), check_existing=True)
        self.C(tex, 'Vector', coords)
        mono = self.N('RGBToBW', 0, 0)
        self.C(mono, 0, tex.outputs['Color'])
        return mono.outputs[0]

    def projected(self, position, start, pitch):
        m = self.math
        a = m('MULTIPLY_ADD', position, 1 / pitch, -start / pitch)
        f = m('FRACT', a)
        return m('FLOOR', a), f, m('MINIMUM', f, m('SUBTRACT', 1., f))

    def diffuser(self, sun):
        # The reference shows a soft penumbra at the opal infill behind
        # the deep mullions. Attenuate its existing emittance across each
        # individual bay. The sun vector is local to the roof grid.
        m, b = self.math, self.band
        x, y, _ = self.xyz()
        nx, u, du = self.projected(x, -13.8955, 28.029 / 15)
        ny, v, dv = self.projected(y, 7.9825, 27.821 / 15)
        batch = self.random(nx, ny, 64., 'Opal batches')
        def lit(f, step, component):
            along = f if component < 0 else m('SUBTRACT', 1., f)
            reach = .16 + min(.285, .265 * abs(component) / (step * max(sun.z, .21)))
            return b(along, .027, reach, .71, 1.)
        clear = m('MULTIPLY', lit(u, 1.869, sun.x), lit(v, 1.855, sun.y))
        edge = b(m('MINIMUM', du, dv), .033, .181, .77, 1., 'Grid return')
        centre = b(m('MAXIMUM', m('ABSOLUTE', m('SUBTRACT', x, .119)),
                     m('ABSOLUTE', m('SUBTRACT', y, 21.893))), 6.75, 14.02, 1., .77)
        white = m('MULTIPLY', m('MULTIPLY', edge, centre),
                  m('MULTIPLY', clear, b(batch, 0., 1., .952, 1.055)))
        frost = self.noise(self.p, 28.6, 2., 'Etched surface')
        self.cm = self.mix((.455, .558, .672), (.795, .827, .873),
                           b(white, .25, 1.025))
        self.C(self.bs, 'Emission Color', self.cm)
        self.C(self.bs, 'Emission Strength', m('MULTIPLY', b(white, .19, 1.04, .481, 1.029),
                                             b(frost, .2, .8, .977, 1.024)))
        self.r = b(frost, .24, .79, .344, .49)
        self.bump(frost, .165, .00058)

    def yifu_floor(self):
        # The original joint faces are at 1.209 m centres. Roll the tile
        # edge into those exact joints. Avoid inventing a second grid.
        m, b = self.math, self.band
        x, y, z = self.xyz()
        nx, _, du = self.projected(x, -11.81, 1.209)
        ny, _, dv = self.projected(y, 12.304, 1.209)
        index = self.random(nx, ny, 11., 'Separate honed slabs')
        limits = m('MULTIPLY', self.mask(x, -11.81, 11.87, .016),
                   self.mask(y, 12.304, 32.607, .016))
        inside = m('MULTIPLY', limits, self.mask(z, 5.08, 5.12, .009))
        edge = b(m('MINIMUM', du, dv), .001, .011, 1., 0.)
        cut = m('MULTIPLY', inside, edge, label='Edge break at the existing grout')
        stone = self.mineral(.465)
        shade = self.mix((.138, .153, .167), (.25, .266, .279), b(stone, .226, .701))
        tile = self.mult(shade, b(index, 0., 1., .903, 1.09), inside)
        self.cm = self.mix(self.cm, tile, .615)
        self.dye((.858, .958, 1.066))
        self.dye((.749, .746, .747), cut)
        sheen = self.noise(self.p, .784, 3, 'Traffic polish')
        self.r = self.mix(self.r, m('MULTIPLY_ADD', cut, .148, b(sheen, .21, .78, .265, .394)), .74)
        self.coat(.083, .238)
        self.bump(m('SUBTRACT', stone, m('MULTIPLY', cut, 2.51)), .226, .00172)

    def parapet(self, role):
        m, b = self.math, self.band
        x, y, z = self.xyz()
        surface = self.mineral(.784)
        self.dye(b(surface, .259, .68, .918, 1.07))
        self.bump(surface, .123, .00107, 'Small pores in the finish')
        variation = self.noise(self.field(x, y, m('MULTIPLY', z, 1.927)), .861, 3, 'Hand finish')
        if role == 'parapet':
            self.dye((.873, .867, .839))
            self.dye(b(variation, .21, .74, .962, 1.046))
            self.r = b(surface, .19, .71, .446, .607)
            self.coat(.083, .347)
        else:
            # Lift the return side of the cast floor plates.
            normal = self.split(self.p.node.outputs['True Normal'])[2]
            underside = b(normal, -.4, -.97)
            self.dye((1.107, 1.137, 1.185), underside)
            self.dye(b(variation, .217, .765, .957, 1.041))

    def veneer(self):
        # Per-blade metres wrap over the narrow edge and continue down
        # both broad sides. The serial is a whole number even on a bevel.
        m, b = self.math, self.band
        attr = self.N('Attribute', 0, 0, 'Local measure of the oak blades')
        attr.attribute_name = BLADE
        u, z, index = self.split(attr.outputs['Vector'])
        index = m('ROUND', index)
        sheet = self.random(index, 19., 5., 'Flitch')
        grain = self.random(index, 27., 852., 'Veneer offset')
        uv = self.field(m('MULTIPLY_ADD', u, .878, grain),
                        m('MULTIPLY_ADD', z, .393, sheet), 0.)
        oak = self.patch('wood_table_001_albedo.jpg', uv, 'Long cut veneer')
        # Linear luminance quantiles of the 1K scanned finish are
        # .007, .017 and .035. Use its pores, not the dark stain.
        shade = b(oak, .008, .033, .898, 1.151)
        self.cm = self.mix((.437, .281, .145), (.587, .414, .249), sheet)
        self.dye((.938, .901, .871), m('LESS_THAN', m('MODULO', index, 7.), .4))
        self.dye(shade)
        # Narrow splices at the three actual supporting ring heights.
        # The ring shadows and occlusion come from the existing mesh.
        joint = None
        for level in (7.174, 11.251, 16.199):
            off = m('ABSOLUTE', m('SUBTRACT', z, level))
            joint = off if joint is None else m('MINIMUM', joint, off)
        seam = b(joint, .005, .019, 1., 0., 'End joint')
        self.dye((.601, .573, .545), seam)
        self.r = m('MULTIPLY_ADD', seam, .094, b(oak, .009, .031, .509, .362))
        self.coat(.119, .287)
        self.bump(m('SUBTRACT', shade, m('MULTIPLY', seam, .58)), .136, .00086)

    def ring(self):
        # Joints fall between luminaires. The grain follows the annular
        # panels rather than cutting straight across the opening.
        m, b = self.math, self.band
        x, y, _ = self.xyz()
        az = m('ARCTAN2', y, x)
        scale = m('SQRT', m('MULTIPLY_ADD', x, x, m('MULTIPLY', y, y)))
        section, along, edge = self.projected(az, -pi - pi / 48, tau / 24)
        salt = self.random(m('MODULO', section, 24.), 12., 919., 'Annular joinery')
        uv = self.field(m('MULTIPLY_ADD', scale, .714, salt),
                        m('MULTIPLY_ADD', along, 1.176, salt), 0.)
        oak = self.patch('wood_table_001_albedo.jpg', uv, 'Ring soffit veneer')
        self.cm = self.mix((.363, .222, .125), (.441, .294, .171), salt)
        self.dye(b(oak, .008, .033, .873, 1.125))
        reveal = b(edge, .0017, .006, 1., 0.)
        self.dye((.29, .27, .226), reveal)
        self.r = b(oak, .007, .033, .517, .393)
        self.bump(m('SUBTRACT', b(oak, .008, .031), reveal), .108, .00084)

    def glass(self, role):
        # Keep the original Fresnel and shadow branches. The diffuse
        # metal-oxide film is weaker in the interior partition.
        tr = next(n for n in self.n.ns if n.type == 'BSDF_TRANSPARENT')
        vlt = self.upstream(tr, 0)
        dust = self.noise(self.p, 4.82, 2., 'Polished glass')
        if role == 'dome':
            tint = self.mix((.813, .866, .903), (.919, .959, .986), self.island)
            self.r = self.mix(self.r, self.band(dust, .18, .78, .056, .112), .61)
        else:
            tint = self.mix((.884, .906, .909), (.95, .962, .971), self.island)
            self.r = self.mix(self.r, self.band(dust, .207, .814, .049, .108), .49)
        self.C(tr, 0, self.mix(vlt, tint, .41))

    def metal(self, role):
        b = self.band
        polish = self.noise(self.p, 6.67, 3, 'Powder coat' if role == 'enamel' else 'Satin finish')
        if role == 'enamel':
            # Baked white finish on structural spokes and their cast hubs.
            self.cm = self.mix((.673, .711, .738), (.803, .805, .782), self.island)
            self.r = b(polish, .164, .767, .288, .413)
            self.C(self.bs, 'Metallic', .071)
            self.nor = None
            self.coat(.166, .236)
        elif role == 'louvre':
            self.cm = self.mix((.409, .457, .512), (.634, .657, .682), self.island)
            self.C(self.bs, 'Metallic', .687)
            self.r = b(polish, .17, .756, .307, .441)
        elif role == 'stack':
            # The dark powder-coated sheet metal immediately below the
            # camera needs a broad sheen instead of exposed mirror metal.
            self.C(self.bs, 'Metallic', .386)
            self.r = b(polish, .19, .786, .321, .426)
            self.coat(.087, .344)
            self.dye((.846, .944, 1.028))
            self.dye(b(self.island, 0., 1., .926, 1.065))
        else:
            self.dye(b(polish, .166, .777, .918, 1.074))
            self.r = self.mix(self.r, b(polish, .16, .787, .302, .463), .472)
        self.bump(polish, .121, .00038)

    def furniture(self, role):
        b = self.band
        if role in ('wool', 'lamp', 'walnut'):
            seed = self.N('ObjectInfo', 0, 0, 'Individual furniture').outputs['Random']
        if role == 'wool':
            point = self.N('TexCoord', 0, 0, 'Object space').outputs['Object']
            _, y, z = self.split(point)
            pile = self.noise(self.p, 82., 2, 'Twill')
            # Separate the narrow upholstered welt from the flat pile.
            m = self.math
            border = b(m('ABSOLUTE', m('SUBTRACT', y, .21)), .002, .012, 1., 0.)
            welt = m('MULTIPLY', border, b(z, .523, .578))
            self.dye(self.mix((.911, .89, .866), (1.11, 1.148, 1.19), seed))
            self.dye(b(pile, .218, .752, .841, 1.163))
            self.dye((.673, .701, .716), welt)
            self.C(self.bs, 'Sheen Weight', .265)
            self.C(self.bs, 'Sheen Roughness', .667)
            self.bump(m('MULTIPLY_ADD', welt, 2., pile), .149, .00133)
        elif role == 'lamp':
            shade = self.noise(self.p, 3.721, 2, 'Hand-blown opal glass')
            self.cm = self.mix(self.cm, self.mix((.024, .123, .052), (.049, .223, .089), seed), .596)
            self.r = b(shade, .183, .827, .137, .221)
            self.coat(.637, .13)
            self.C(self.bs, 'Emission Color', self.cm)
            self.C(self.bs, 'Emission Strength', b(seed, 0., 1., .091, .245))
            # There is already a source inside the lamp. Do not register
            # each glass panel as another light in the sampling tree.
            self.mat.cycles.emission_sampling = 'NONE'
        elif role == 'terminal':
            # Six 374 mm displays above the return slots. The header
            # and search field are large enough to resolve at this lens.
            m = self.math
            x, _, z = self.xyz()
            _, u, _ = self.projected(x, -8.49 - 3.117/2, 3.117)
            centre = self.mask(u, .461, .539, .002)
            field = m('MULTIPLY', centre, self.mask(z, 6.576, 6.607, .006))
            lcd = self.mix((.124, .221, .295), (.022, .102, .129),
                           self.mask(z, 6.659, 6.731, .004))
            self.cm = self.mix(lcd, (.668, .738, .726), field)
            self.C(self.bs, 'Emission Color', self.cm)
            self.C(self.bs, 'Emission Strength', b(self.island, 0., 1., .218, .472))
            self.r = .249
            self.coat(.22, .171)
        elif role == 'binding':
            self.dye(self.mix((.837, .87, .841), (1.113, 1.091, .997), self.island))
            self.r = b(self.island, 0., 1., .428, .663)
            self.C(self.bs, 'Sheen Weight', .094)
        elif role == 'walnut':
            polish = self.noise(self.p, 2.71, 3, 'Used writing surface')
            self.dye(self.mix((.895, .857, .831), (1.118, 1.116, 1.131), seed))
            self.dye((1.066, 1.167, 1.199))
            self.r = self.mix(self.r, b(polish, .244, .717, .217, .376), .674)
            self.coat(.211, b(polish, .277, .716, .164, .273))
        else:
            raise ValueError('Unknown library finish ' + role)

    def apply(self, role, sun):
        self.p.node.label = 'Building coordinates • m'
        if role == 'diffuser':
            self.diffuser(sun)
        elif role == 'floor':
            self.yifu_floor()
        elif role in ('parapet', 'soffit'):
            self.parapet(role)
        elif role == 'veneer':
            self.veneer()
        elif role == 'fascia':
            self.ring()
        elif role in ('dome', 'sash'):
            self.glass(role)
        elif role in ('enamel', 'louvre', 'stack', 'fitting'):
            self.metal(role)
        elif role == 'beds':
            self.dye((.447, .553, .469))
            self.dye(self.band(self.noise(self.p, 16., 2), .212, .712, .741, 1.199))
        elif role == 'reveal':
            self.cm = self.mix(self.cm, (.751, .774, .781), .414)
            self.r = self.band(self.mineral(.518), .228, .668, .262, .433)
        else:
            self.furniture(role)
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        if self.nor is not None:
            self.C(self.bs, 'Normal', self.nor)
        elif self.bs.inputs['Normal'].is_linked:
            self.n.links.remove(self.bs.inputs['Normal'].links[0])
        _layout(self.mat.node_tree)


class Set:
    def __init__(self, sc, frame, spec):
        from rig import solar
        self.sc, self.frame, self.key = sc, frame, spec['key']
        self.sun = frame.to_3x3().transposed() @ solar(spec['h'], spec['day'])
        self.palette = {}
        self.targets = set()

    def material(self, base, role):
        ident = base.name, role
        if ident not in self.palette:
            mat = base.copy()
            mat.name = base.name + '.in9.' + role
            mat['library_finish'] = role
            Finish(mat, self.key, self.frame).apply(role, self.sun)
            self.palette[ident] = mat
        return self.palette[ident]

    def treat(self, ob, roles):
        if isinstance(ob, str):
            ob = self.sc.objects[ob]
        for j, src in enumerate(list(ob.data.materials)):
            if src and (role := roles.get(src.name)):
                ob.data.materials[j] = self.material(src, role)
                self.targets.add(ob.name)

    def prototype(self, asset, roles):
        for ob in self.sc.objects:
            if ob.get('asset') == asset and ob.type == 'MESH' and ob.data.polygons:
                self.treat(ob, roles)
                return ob

    def local_verts(self, obj):
        xyz = np.empty((len(obj.data.vertices), 3), dtype='f4')
        obj.data.vertices.foreach_get('co', xyz.reshape(-1))
        transform = np.asarray(self.frame.inverted_safe() @ obj.matrix_world)
        return xyz @ transform[:3, :3].T + transform[:3, 3]


class Details(Relief):
    """Machined fittings and desk accessories, batched in building space."""

    def box(self, mat, centre, width, depth, height, angle=0.):
        x, y, z = centre
        ux, uy = cos(angle) * width / 2, sin(angle) * width / 2
        vx, vy = -sin(angle) * depth / 2, cos(angle) * depth / 2
        points = [(x + i*ux + j*vx, y + i*uy + j*vy, z + h*height/2)
                  for h in (-1, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.emit(mat, points, [(3, 2, 1, 0), (4, 5, 6, 7),
                 (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def mount(self, group, owner, name):
        materials = {mat: bpy.data.materials[mat] for mat in self.slots}
        ob = self.install(group.sc.objects[owner], group.frame, materials, group.key)
        ob.name = name
        ob.data.name = name
        ob['library_detail'] = group.key
        return ob

    def bezel(self, mat, x, y, z, radius, wire, n=16):
        profile = ((radius + wire, z), (radius, z + wire), (radius - wire, z), (radius, z - wire))
        pts = [(x + r*cos(tau*i/n), y + r*sin(tau*i/n), h)
               for r, h in profile for i in range(n)]
        faces = []
        for j in range(4):
            a, b = j*n, (j+1) % 4*n
            for i in range(n):
                k = (i+1) % n
                faces.append((a+i, a+k, b+k, b+i))
        self.emit(mat, pts, faces, len(faces))


def _blades(group):
    """Identify the original boxes by both section and position.

    The horizontal hoops share the brasswood material with the slats.
    Keep them out of the long grain and of the narrow arris bevel.
    """
    ob = group.sc.objects[SCREEN]
    mesh = ob.data
    xyz = group.local_verts(ob)
    x, y, z = xyz.T
    serial = np.rint(np.arctan2(y, x) * 480 / tau).astype('i4') % 480
    angle = serial * (tau / 480)
    radial = x * np.cos(angle) + y * np.sin(angle) - 11.116
    across = -x * np.sin(angle) + y * np.cos(angle)
    edge = np.abs(np.abs(radial) - .07) < .00031
    edge &= np.abs(np.abs(across) - .0205) < .00031
    edge &= (np.abs(z - 2.985) < .00031) | (np.abs(z - 17.225) < .00031)
    vertices = np.flatnonzero(edge).tolist()
    slots = {mesh.materials.find(name) for name in ('brasswood', 'oat')}
    faces = [p.index for p in mesh.polygons if p.material_index in slots and all(edge[i] for i in p.vertices)]
    if len(vertices) != 480 * 8 or len(faces) != 480 * 6:
        raise ValueError('The screen no longer matches the 480 original 140 x 41 mm sections')
    uv = np.column_stack(((radial + .0905) * across / .0205, z, serial))
    uv[~edge] = 0.
    attr = mesh.attributes.new(BLADE, 'FLOAT_VECTOR', 'POINT')
    attr.data.foreach_set('vector', np.ascontiguousarray(uv, dtype='f4').reshape(-1))
    slot = len(mesh.materials)
    mesh.materials.append(group.material(bpy.data.materials['oat'], 'veneer'))
    for p in faces:
        mesh.polygons[p].material_index = slot
    vg = ob.vertex_groups.new(name='Arrises of vertical blades')
    vg.add(vertices, 1., 'REPLACE')
    mod = ob.modifiers.new('Machined arrises • 3 mm', 'BEVEL')
    mod.limit_method = 'VGROUP'
    mod.vertex_group = vg.name
    mod.width = .003
    mod.segments = 2
    mod.harden_normals = True
    mesh.update()
    return len(faces) // 6


def _dome_fittings(q):
    # The original rails are 120-sided hoops. Put the saddle clips on
    # their vertices, where the ring and the square blade actually meet.
    for z in (2.976, 4.527, 7.174, 8.61, 11.251, 12.627, 16.199, 17.249):
        for i in range(60):
            a = tau*i/60
            q.box('bronze', (11.079*cos(a), 11.079*sin(a), z), .115, .061, .074, a)
    for j in range(24):
        a = tau*j/24
        for k in range(1, 5):
            r = 8.671 * k / 5
            z = 18.316 + 2.016 * (1. - (r/8.689)**2)
            q.box('steel', (r*cos(a), r*sin(a), z-.135), .153, .146, .039, a)
        if j % 3 == 0:
            q.box('steel', (8.539*cos(a), 8.539*sin(a), 17.975), .235, .235, .185, a)
    q.turn('steel', 0., 0., [(.149, 17.811), (.266, 17.842), (.304, 17.902),
                            (.304, 18.028), (.261, 18.057)], 24)
    q.turn('iron', 0., 0., [(.092, 17.793), (.111, 17.801), (.111, 17.82)], 16)
    for j in range(48):
        a = tau*j/48
        q.bezel('bronze', 9.498*cos(a), 9.498*sin(a), 17.318, .143, .013)
        if not j % 4:
            x, y = 8.72*cos(a), 8.72*sin(a)
            q.bezel('iron', x, y, 16.457, .144, .016)
            q.turn('steel', x, y, [(.061, 16.802), (.082, 16.825), (.082, 16.884),
                                   (.058, 16.899)], 12)
            q.turn('iron', x, y, [(.056, 17.247), (.104, 17.288), (.104, 17.322)], 12)


def _kaifeng(group):
    n = _blades(group)
    group.treat(SCREEN, {'brasswood': 'fitting', 'oat': 'fascia', 'bronze': 'fitting'})
    group.treat(DOME, {'white': 'enamel', 'nickel': 'louvre', 'steel': 'fitting',
                       'marble': 'reveal', 'glazing': 'dome'})
    group.treat(FLOOR, {'oat': 'fascia', 'plaster': 'soffit'})
    for i in range(4):
        group.prototype('mdbook' + str(i), {'iron': 'stack', 'teal': 'binding',
                        'paper': 'binding', 'bronze': 'fitting', 'gold': 'fitting'})
    # Keep the practical lamps and their falloff. Temper the amber wash
    # now that the timber is a clear-coated, light cut.
    for light in group.sc.objects:
        if light.type != 'LIGHT':
            continue
        if light.name.startswith('凯风 | 木格栅洗墙'):
            light.data.energy *= .846
            light.data.color = (1., .83, .61)
        elif light.name.startswith('凯风 | 阅读区日光扩散'):
            light.data.energy *= 1.087
    q = Details()
    _dome_fittings(q)
    q.mount(group, DOME, '凯风楼 | 穹顶压板、格栅抱箍与灯座')
    return n, len(q.f)

def _planters(group):
    """Supplement the two visible returns, leaving the original ivy intact.

    The 7 by 4 lobes in libraries.cloister have 21 ring points followed
    by two poles. Those poles give a measured planting point and height.
    """
    ob = group.sc.objects[STAIR]
    slot = ob.data.materials.find('plant')
    ids = sorted({i for p in ob.data.polygons if p.material_index == slot for i in p.vertices})
    plants = group.local_verts(ob)[ids].reshape((-1, 23, 3))
    centres = plants[:, -2:, :].mean(axis=1)
    heights = plants[:, -1, 2] - centres[:, 2]
    rng = random.Random(147129)
    q = Details()
    ivies = {'livy4': [], 'livy5': []}
    up = Vector((0., 0., 1.))
    leaves = ('fol_2c4619', 'fol_35501f', 'fol_41591e', 'fol_4e6823', 'fol_5e7228')
    az = group.frame.to_euler().z
    n = 0
    for point, height in zip(centres, heights):
        if abs(point[1] - 32.447) < .004:
            angle = 0.
        elif abs(point[0] - 13.168) < .004:
            angle = -pi/2
        else:
            continue
        n += 1
        along = Vector((cos(angle), sin(angle), 0.))
        outward = Vector((sin(angle), -cos(angle), 0.))
        root = Vector(point)
        if rng.random() < .55:
            # Existing library ivy, placed through the existing full-
            # resolution / viewport switch with its stem inside the soil.
            start = group.frame @ (root + outward*.084 + along*rng.uniform(-.142, .138) + up*.033)
            turn = az + angle + rng.uniform(-.217, .217)
            ivies[rng.choice(tuple(ivies))].append((*start, turn, rng.uniform(.847, 1.047),
                                                      rng.uniform(.859, 1.033), rng.uniform(1.15, 1.774)))
        for _ in range(rng.randint(12, 18)):
            u, v = rng.uniform(-.773, .773), rng.uniform(-.192, .547)
            h = height * sqrt(max(.06, 1.-u*u-v*v))
            # A seven-sided planting lobe sits inside its smooth
            # ellipsoid. Its inscribed section is narrow at the rim.
            # Start inside that section, while keeping each leaf tip
            # at the height of the full canopy.
            radius = sqrt((u*.323/.344)**2 + (v*.147/.169)**2) / cos(pi/7)
            shell = height * min(1.-.415*radius, 2.41*(1.-radius))
            anchor = root + along*(u*.323) + outward*(v*.147)
            start = anchor + up*min(h*.684, shell*.873)
            a = rng.uniform(-1.58, 1.58)
            leaf = (outward*cos(a) + along*sin(a)) * rng.uniform(.079, .16)
            side = (along*cos(a) - outward*sin(a)) * rng.uniform(.037, .068)
            raised = h*.684 + max(rng.uniform(.039, .106), height*.46)
            mid = anchor + leaf*.47 + up*raised
            tip = anchor + leaf + up*(raised - rng.uniform(.024, .114))
            p = [start, mid + side - up*.026, tip, mid - side - up*.021, mid]
            q.emit(rng.choice(leaves), p, [(4, 1, 0), (4, 2, 1), (4, 3, 2), (4, 0, 3)], 4)
    if n != 136:
        raise ValueError('Yifu parapet planting has moved')
    q.mount(group, STAIR, '逸夫馆 | 目录厅栏边小叶')
    for key, stems in ivies.items():
        name = '逸夫馆 | 回廊垂藤 • ' + key
        me = bpy.data.meshes.new(name)
        me.from_pydata([s[:3] for s in stems], [], [])
        for field, vals in [('rot', [(0., 0., s[3]) for s in stems]),
                            ('size', [s[4:] for s in stems])]:
            at = me.attributes.new(field, 'FLOAT_VECTOR', 'POINT')
            at.data.foreach_set('vector', np.asarray(vals, dtype='f4').reshape(-1))
        me.update()
        holder = bpy.data.objects.new(name, me)
        ob.users_collection[0].objects.link(holder)
        holder['asset'] = key
        holder['instance_count'] = len(stems)
        holder.modifiers.new('Scatter', 'NODES').node_group = bpy.data.node_groups['Scatter • ' + key]
    return n, sum(map(len, ivies.values())), len(q.f)


def _landings(q):
    # Slim cap seats and the return lip of each chamfered steel stringer.
    # Use the landing outline in libraries.ysteps, not a rectangle.
    path = [(2.164, 0.), (2.164, 1.793), (1.448, 2.516),
            (-1.449, 2.516), (-2.164, 1.795), (-2.164, 0.)]
    for z in ((5.103+8.876)*.5, (8.876+12.613)*.5):
        for (x, y), (xx, yy) in zip(path, path[1:]):
            u, v = 11.002+(x+xx)*.5, 18.416+(y+yy)*.5
            length = sqrt((xx-x)**2 + (yy-y)**2)
            angle = atan2(yy-y, xx-x)
            q.box('limestone', (u, v, z-.196), length+.016, .176, .057, angle)
            q.box('bronze', (u, v, z+1.006), length+.014, .17, .019, angle)


def _volumes(group):
    # Clear places among the existing notebooks, thermoses, telephones,
    # and desk lamps in reader_modern. Each volume reuses its actual title
    # model at full scale, laid on the 773.5 mm high original writing top.
    owner = group.sc.objects[DESK]
    places = [(0, -7.724, 17.738, -1.482), (3, -3.84, 18.673, 1.725),
              (4, -.543, 21.856, 1.465), (2, 2.101, 18.752, -1.778)]
    for key, x, y, a in places:
        proto = next(o for o in group.sc.objects if o.get('asset') == f'libcover{key}' and o.data.polygons)
        ob = bpy.data.objects.new('逸夫馆 | 案头 • ' + proto.name, proto.data)
        owner.users_collection[0].objects.link(ob)
        centre = Vector((x + .14*sin(a), y - .14*cos(a), 5.103 + .7735 + .0204))
        ob.matrix_world = (group.frame @ Matrix.Translation(centre) @ Matrix.Rotation(a, 4, 'Z')
                           @ Matrix.Rotation(-pi/2, 4, 'X'))
        ob['library_volume'] = key


def _yifu(group):
    n, vines, foliage = _planters(group)
    q = Details()
    _landings(q)
    q.mount(group, STAIR, '逸夫馆 | 悬挑平台压口')
    _volumes(group)
    group.treat(WING, {'daywindow': 'diffuser', 'hardfloor': 'floor', 'charcoal': 'fitting',
                       'steel': 'fitting', 'limestone': 'soffit'})
    group.treat(STAIR, {'white': 'parapet', 'plant': 'beds', 'agedoak': 'walnut', 'glazing': 'sash'})
    group.treat(DESK, {'wood': 'walnut', 'agedoak': 'walnut', 'screen': 'terminal'})
    group.prototype('liblamp', {'gold': 'fitting', 'agedbronze': 'fitting',
                    'paint_4c9636': 'lamp', 'paint_7eb447': 'lamp'})
    for i in range(4):
        group.prototype('libtable' + str(i), {'wood': 'walnut', 'agedoak': 'walnut', 'oak': 'walnut'})
    for i in range(3):
        group.prototype('libtask' + str(i), {'fabric_413f38': 'wool', 'fabric_4b473c': 'wool',
                        'fabric_534b41': 'wool', 'wood': 'walnut', 'agedoak': 'walnut'})
    return n, vines, foliage, len(q.f)


def add(sc, cam, spec):
    key = spec['key']
    if key not in ('I08', 'I09') or sc.get('books_in9') == key:
        return
    group = Set(sc, _axes(sc, key), spec)
    report = _yifu(group) if key == 'I08' else _kaifeng(group)
    sc['books_in9'] = key
    print('BOOKS9', key, len(group.targets), 'mesh sources', len(group.palette),
          'finishes', report, flush=True)
