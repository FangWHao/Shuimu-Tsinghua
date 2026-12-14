"""Material pass for the Concert, North and Gallery takes.

The loaded unit is treated as a working copy. The camera, render settings,
source images and instance counts are left alone. Distances are metres.
"""
from pathlib import Path

import bpy
import numpy as np

from film_grasslight import Grass


PBR = Path(__file__).resolve().parents[1] / 'assets' / 'pbr'
FRAME = 'Built courses and panes'
GLASS = {'glazing', 'coatglass', 'darkglazing', 'window', 'glassblue', 'stockpane'}
STONES = {'roseStone', 'roseDark'}
BRICK = {'claretbrick', 'rohmbrick'}


def _scope(key, name):
    # Isolate changes from other buildings and from the interior collections.
    if key == 'J05':
        if name.startswith('新学堂 | 人字铺装'):
            return {'floorstone', 'granite', 'terracotta'}
        if name.startswith('新清华学堂 | 西入口'):
            return GLASS | {'agedbronze'}
        if name.startswith(('新清华学堂 | 赭红', '蒙民伟音乐厅 | 十五折面',
                            '蒙民伟音乐厅 | 退台屋面', '剧场 | 后台配楼',
                            '清华大学校史馆 | 拱门')):
            return GLASS | {'terracotta'}
    elif key == 'J07':
        if name.startswith(('原型 | modern', '原型 | wing')):
            return {'stockpane', 'depthbox0', 'depthbox1', 'depthbox2', 'depthbox3', 'depthbox4'}
        if name.startswith('印刷厂  ·'):
            return {'cool', 'whitepanel', 'felt', 'rooflight', 'parapet'}
        if name.startswith(('蒙民伟 · ', '蒙民伟科技大楼 · U', '罗姆 | 深窗',
                            '罗姆 | 底层单元', '罗姆 | 高窗', '罗姆电子工程馆 | 砖墙')):
            return GLASS | BRICK | {'warmGranite'}
    elif key == 'J08':
        if name.startswith(('艺术博物馆 | 南北翼', '钢柱与包石列柱 |',
                            '原型 | 艺博门廊包石柱')):
            return STONES | GLASS | {'mortar', 'floorstone'}
        if name.startswith('展厅与挑空 | 可步行层板'):
            return {'white'}
    return set()


def _frame(mesh, names, column):
    """Interpolate a horizontal and vertical coordinate on each real panel.

    The hall has tapered triangular faces. The museum has alternating raised
    courses laid in front of a full-height substrate. Following the builders'
    actual dimensions avoids a second, unrelated grid over the existing joints.
    """
    nf, nl = len(mesh.polygons), len(mesh.loops)
    co = np.empty((len(mesh.vertices), 3), np.float32)
    loops = np.empty(nl, np.int32)
    start = np.empty(nf, np.int32)
    slots = np.empty(nf, np.int32)
    normals = np.empty((nf, 3), np.float32)
    mesh.vertices.foreach_get('co', co.ravel())
    mesh.loops.foreach_get('vertex_index', loops)
    mesh.polygons.foreach_get('loop_start', start)
    mesh.polygons.foreach_get('material_index', slots)
    mesh.polygons.foreach_get('normal', normals.ravel())
    face = np.repeat(np.arange(nf), np.diff(np.append(start, nl)))
    xy = co[loops, :2]
    tangent = np.stack((-normals[:, 1], normals[:, 0]), axis=-1)
    tangent /= np.maximum(.001, np.linalg.norm(tangent, axis=1, keepdims=True))
    u = (tangent[face] * xy).sum(axis=1)
    z = co[loops, 2]
    left = np.minimum.reduceat(u, start)
    low = np.minimum.reduceat(z, start)
    width = np.maximum(.001, np.maximum.reduceat(u, start) - left)
    height = np.maximum(.001, np.maximum.reduceat(z, start) - low)
    su, sv = 1 / width, 1 / height
    offset = np.zeros(nf, np.float32)
    use = np.zeros(nf, bool)
    for i, name in enumerate(names):
        if name not in STONES | GLASS | {'terracotta', 'warmGranite'}:
            continue
        ids = slots == i
        use |= ids
        if name in STONES:
            su[ids] = 1 / 1.029
            offset[ids] = .503 if name == 'roseDark' else .006
            sv[ids] *= np.maximum(1., np.rint(height[ids] / .295))
        elif name in ('terracotta', 'warmGranite'):
            pitch = .337 if name == 'terracotta' else 1.095
            su[ids] *= np.maximum(1., np.rint(width[ids] / 1.53))
            sv[ids] *= np.maximum(1., np.rint(height[ids] / pitch))
    use &= (np.abs(normals[:, 2]) < .93) & (width > .16) & (height > .11)
    # In particular skip the individual facets of the cylindrical stone rings.
    seed = np.random.default_rng(1395).uniform(.01, 1., nf) * use
    out = np.empty((nl, 3), np.float32)
    out[:, 0] = (u - left[face]) * su[face] + offset[face]
    out[:, 1] = (z - low[face]) * sv[face]
    out[:, 2] = seed[face]
    if column:
        # The library columns have 32 polygon sides, but the real stone drums
        # have only a handful of joints. Unwrap the angle within each polygon,
        # including the pair of corners straddling the principal-value cut.
        angle = np.arctan2(xy[:, 1], xy[:, 0])
        anchor = angle[start][face]
        angle = anchor + (angle - anchor + np.pi) % (2 * np.pi) - np.pi
        ring = np.rint((low[face] - .288) / .286)
        out[:, 0] = angle * (6 / (2 * np.pi)) + (ring % 2) * .5
        out[:, 1] = (z - .288) / .286
        out[:, 2] = .571
    attr = mesh.attributes.get(FRAME) or mesh.attributes.new(FRAME, 'FLOAT_VECTOR', 'CORNER')
    attr.data.foreach_set('vector', out.ravel())
    mesh.update()


class Finish(Grass):
    def __init__(self, material, shot, column):
        super().__init__(material)
        self.shot = shot
        self.column = column
        self.cm = self.upstream(self.bs, 'Base Color')
        self.r = self.upstream(self.bs, 'Roughness')
        self.nor = self.upstream(self.bs, 'Normal', False) or None
        self.x, self.y, self.z = self.split(self.p)
        self.normal = self.p.node.outputs['True Normal']

    def coord(self, *values):
        c = self.N('CombineXYZ', 0, 0)
        for i, val in enumerate(values):
            self.C(c, i, val)
        return c.outputs[0]

    def frame(self):
        n = self.N('Attribute', 0, 0, 'As-built joint layout')
        n.attribute_name = FRAME
        u, v, seed = self.split(n.outputs['Vector'])
        return u, v, seed, self.band(seed, 0., .009)

    def tile(self, name, kind, xyz, planar=False):
        # Use the original RGB albedo as a neutral luminance texture on stone.
        # Only data maps have a linear transfer function.
        filename = name + '_' + kind + '.jpg'
        im = bpy.data.images.get(filename)
        if not im:
            im = bpy.data.images.load(str(PBR / filename), check_existing=True)
            if kind != 'albedo':
                im.colorspace_settings.name = 'Non-Color'
        if not all(im.size):
            raise RuntimeError('Cannot decode ' + filename)
        n = self.N('TexImage', 0, 0, filename)
        n.image = im
        if not planar:
            n.projection = 'BOX'
            n.projection_blend = .24
        self.C(n, 'Vector', xyz)
        if kind != 'albedo':
            return n.outputs['Color']
        grey = self.N('RGBToBW', 0, 0, 'Mineral luminance')
        self.C(grey, 0, n.outputs['Color'])
        return grey.outputs[0]

    def jitter(self, u, v, w=0.):
        m = self.math
        n = self.N('TexWhiteNoise', 0, 0, 'Individual panels')
        self.C(n, 0, self.coord(m('FLOOR', u), m('FLOOR', v), w))
        return n.outputs[0]

    def gap(self, u, width):
        m = self.math
        a = m('FRACT', u)
        return self.band(m('MINIMUM', a, m('SUBTRACT', 1., a)), 0., width, 1., 0.)

    def plane(self, x, y, east, north):
        # Transform the surveyed axes, not the camera projection.
        m = self.math
        a = m('SUBTRACT', self.x, x)
        b = m('SUBTRACT', self.y, y)
        u = m('MULTIPLY_ADD', a, east, m('MULTIPLY', b, north))
        v = m('MULTIPLY_ADD', a, -north, m('MULTIPLY', b, east))
        return u, v

    def cladding(self):
        m, b, n, v = self.math, self.band, self.noise, self.vec
        stone = self.k in STONES
        u, h, seed, use = self.frame()
        # Keep the rose bands aligned with the modelled 10 mm mortar courses.
        # Each panel has its own colour and polish while the broad rain marks
        # continue through several courses.
        if self.column:
            seed = self.N('ObjectInfo', 0, 0, 'Stone column').outputs['Random']
            u = m('MODULO', m('ADD', u, 12.), 6.)
        tile = self.jitter(u, h, seed)
        if stone:
            if self.column:
                tint = (.641, .848, 1.38) if self.k == 'roseStone' else (.91, 1.265, 1.98)
                level = b(tile, .015, .985, .891, 1.111)
            else:
                tint = (.597, .774, 1.24) if self.k == 'roseStone' else (.778, 1.038, 1.64)
                level = b(tile, .015, .985, .815, 1.18)
            source, low, high = 'rock_surface', .082, .183
            q = v('MULTIPLY', self.p, (.32, .32, .819))
        else:
            tint = (.755, .619, .464)
            level = b(tile, .026, .974, .858, 1.112)
            source, low, high = 'concrete_floor_worn_02', .124, .19
            q = v('MULTIPLY', self.p, (.327, .327, .566))
        # The texture supplies aggregate frequency and relief only. The fired
        # clay and stone colour still comes from the respective original shader.
        grain = self.tile(source, 'albedo', q)
        rough = self.tile(source, 'rgh', q)
        relief = b(grain, low, high)
        weather = n(v('MULTIPLY', self.p, (1.76, 1.76, .135)), .493, 3.3,
                    'Vertical runoff over the panels', .135)
        exposure = n(self.p, .139, 4., 'Quarry and firing batches', .13)
        stain = b(m('MULTIPLY_ADD', weather, .57, m('MULTIPLY', exposure, .43)),
                  .342, .665, .835, 1.078)
        self.dye(tint)
        self.dye(level)
        self.dye(stain)
        self.dye(b(relief, 0., 1., .776 if stone else .861, 1.168 if stone else 1.12))
        vertical = self.gap(u, .041 if stone else .021)
        bed = self.gap(h, .048 if stone else .095)
        joint = m('MULTIPLY', m('MAXIMUM', bed, vertical), use)
        self.dye((.436, .437, .431) if stone else (.449, .445, .432), joint)
        self.r = self.mix(self.r, b(rough, .762, .915, .419, .817), .51)
        self.r = m('MULTIPLY_ADD', tile, -.061, self.r)
        self.bump(m('SUBTRACT', 1., joint), .44, .0055, 'Recessed panel joints')

    def floor(self):
        m, b = self.math, self.band
        if self.shot == 'J05':
            # Local axes recovered from the first tread. The top landing is a
            # 1.347 m grid, each half flight has nine staggered 1.276 m treads.
            x, y = self.plane(17.5817, -66.6558, .052929, -.998598)
            top = b(self.z, 3.163, 3.1659)
            level = m('ROUND', m('MULTIPLY_ADD', self.z, 1 / .17308, -.2201 / .17308))
            offset = m('MULTIPLY_ADD', m('MODULO', level, 2.), .639, .094)
            a = m('MULTIPLY', m('SUBTRACT', x, offset), 1 / 1.276)
            step = m('MULTIPLY_ADD', b(level, 8., 9.), 3.3, m('MULTIPLY', level, .587))
            d = m('MULTIPLY_ADD', m('SUBTRACT', y, step), 1 / .587, level)
            u = self.mix(a, m('MULTIPLY_ADD', x, 1 / 1.347, -.041 / 1.347), top)
            v = self.mix(d, m('MULTIPLY_ADD', y, 1 / 1.347, -13.445 / 1.347), top)
        else:
            x, y = self.plane(638.314, -46.3575, .9995215, .030934)
            u = m('MULTIPLY', x, 1 / 1.0125)
            v = m('MULTIPLY', y, 1 / .81)
        slab = self.jitter(u, v)
        # The granite scan contains five slabs per side, with the first joint
        # 97 pixels into its 1024-pixel width. Shuffle whole slabs, not joints.
        ix = m('FLOOR', m('MULTIPLY', slab, 5.))
        iy = m('FLOOR', m('MULTIPLY', self.jitter(v, u, 1.), 5.))
        uv = self.coord(m('MULTIPLY_ADD', m('ADD', u, ix), .2, .09473),
                        m('MULTIPLY', m('ADD', v, iy), .2))
        grain = self.tile('granite_tile_04', 'albedo', uv, True)
        rough = self.tile('granite_tile_04', 'rgh', uv, True)
        salt = b(grain, .074, .201)
        wear = self.noise(self.p, .141, 4., 'Runoff and foot traffic', .271)
        joint = m('MAXIMUM', self.gap(u, .018), self.gap(v, .018))
        self.dye((.858, .913, .943) if self.shot == 'J05' else (.847, .892, .977))
        self.dye(b(slab, .025, .981, .816, 1.171))
        self.dye(b(salt, 0., 1., .832, 1.164))
        self.dye(b(wear, .311, .688, .807, 1.134))
        self.dye((.634, .616, .608), joint)
        self.r = self.mix(self.r, b(rough, .676, .877, .283, .782), .69)
        self.C(self.bs, 'Specular IOR Level', .386)
        self.bump(m('SUBTRACT', 1., joint), .49, .0046, 'Recessed stone joint')

    def brick(self):
        # The existing red_brick_03 set includes a metre-mapped normal,
        # roughness and colour texture. Do not rescale the brick courses to
        # the screen. Batches, brick piers and rain traces survive at 100 m.
        m, b, v = self.math, self.band, self.vec
        clay = self.tile('smooth_concrete_floor', 'albedo',
                         v('MULTIPLY', self.p, (.244, .244, .427)))
        local = b(clay, .03, .085)
        courses = self.noise(v('MULTIPLY', self.p, (.258, .258, .953)), .769, 3.,
                             'Differences in clay firing', .18)
        trickle = self.noise(v('MULTIPLY', self.p, (1.85, 1.85, .114)), .467, 3.,
                             'Narrow streaks below coping', .21)
        zone = b(m('MULTIPLY_ADD', local, .422, m('MULTIPLY', courses, .578)),
                 .312, .683)
        if self.k == 'claretbrick':
            self.dye(self.mix((.598, .639, .704), (1.134, 1.091, 1.074), zone))
        else:
            self.dye(self.mix((.547, .617, .646), (1.079, .981, .92), zone))
        # A thin horizontal interruption at the actual floor slabs. These
        # intervals come from the Mong facade assembly, not the frame size.
        if self.k == 'claretbrick':
            floor = m('MULTIPLY_ADD', self.z, 1 / 4.365, -5.039 / 4.365)
            belt = self.gap(floor, .031)
            self.dye((.715, .697, .668), m('MULTIPLY', belt, b(self.z, 2., 4.)))
        self.dye(b(trickle, .291, .676, .785, 1.114))
        self.r = self.mix(self.r, b(local, 0., 1., .842, .551), .51)
        self.C(self.bs, 'Specular IOR Level', .327)

    def roof(self):
        m, b = self.math, self.band
        u, v = self.plane(533.2186, 394.3516, .999586, .028762)
        span = m('MULTIPLY', v, 1 / .982)
        # Staggered end laps of the sealed sheets on the print works.
        course = self.jitter(0., span)
        end = m('MULTIPLY_ADD', u, 1 / 8.1, course)
        lap = m('MAXIMUM', self.gap(span, .063), self.gap(end, .009))
        roll = self.jitter(end, span)
        uv = self.coord(m('MULTIPLY', u, .147), m('MULTIPLY', v, .163))
        weather = self.tile('concrete_floor_worn_02', 'albedo', uv, True)
        crust = b(weather, .119, .191)
        self.dye(b(roll, .02, .976, .795, 1.174))
        self.dye(b(crust, 0., 1., .771, 1.174))
        self.dye((.61, .63, .65), lap)
        self.r = self.mix(self.r, b(crust, 0., 1., .402, .893), .47)
        self.bump(lap, .52, .0071, 'Sealed sheet overlaps')

    def secondary(self):
        m, b, v = self.math, self.band, self.vec
        k = self.k
        if k == 'mortar':
            self.dye((.526, .576, .702))
            return
        if k == 'agedbronze':
            oxide = self.noise(v('MULTIPLY', self.p, (1.27, 1.27, .224)), 1.61, 3.7,
                               'Weathered bronze', .16)
            self.dye(self.mix((.516, .539, .494), (1.051, 1.016, .906), b(oxide, .269, .697)))
            self.r = self.mix(self.r, b(oxide, .314, .679, .683, .276), .67)
            return
        rough = self.tile('rough_concrete', 'albedo', v('SCALE', self.p, .344))
        pores = b(rough, .277, .617)
        runoff = self.noise(v('MULTIPLY', self.p, (1.825, 1.825, .149)), .883, 3.7,
                            'Fine rain tracks', .135)
        self.dye(b(pores, 0., 1., .801, 1.161))
        if k == 'white':
            # A shaded grid of limestone panels beneath the gallery wings.
            # Select just the soffit, leaving the upper floors alone.
            x, y = self.plane(638.314, -46.3575, .9995215, .030934)
            nz = self.split(self.normal)[2]
            zone = b(nz, -.98, -.91, 1., 0.)
            zone = m('MULTIPLY', zone, b(m('ABSOLUTE', m('SUBTRACT', self.z, 15.12)),
                                         .21, .34, 1., 0.))
            u, h = m('MULTIPLY', x, 1 / 1.35), m('MULTIPLY', y, 1 / .97)
            slab = self.jitter(u, h)
            tint = self.mix((.397, .372, .358), (.696, .649, .622), slab)
            self.dye(tint, zone)
            seam = m('MULTIPLY', zone, m('MAXIMUM', self.gap(u, .023), self.gap(h, .027)))
            self.dye((.472, .467, .422), seam)
            self.bump(m('SUBTRACT', 1., seam), .39, .0059, 'Soffit joint')
        elif k == 'warmGranite':
            u, h, seed, area = self.frame()
            self.dye(self.mix((.518, .546, .566), (.869, .887, .89), self.jitter(u, h, seed)))
            seam = m('MULTIPLY', area, m('MAXIMUM', self.gap(u, .026), self.gap(h, .031)))
            self.dye((.536, .529, .526), seam)
        elif k == 'granite':
            self.dye((.829, .831, .879))
        else:
            # The near concrete walls below the roof collect streaks from the
            # coping, and are progressively cleaner lower down the facade.
            fall = b(self.z, 14.1, 22., .142, 1.)
            self.dye(b(runoff, .317, .659, .527, 1.085), fall)
            self.dye((.824, .848, .885))
        self.r = self.mix(self.r, b(pores, 0., 1., .816, .48), .387)

    def room(self):
        # The low building facing the camera uses the existing aperture.space
        # ray/room intersection. Place fittings at that depth so the parallax
        # follows the camera; the outer glass and physical blinds still work.
        hit = self.n.ns.get('Room intersection')
        if not hit:
            return
        m, b = self.math, self.band
        x, y, z = self.split(hit.outputs[0])
        seed = self.N('ObjectInfo', 0, 0, 'Room tenancy').outputs['Random']
        other = m('FRACT', m('MULTIPLY_ADD', seed, 7.832, .311))
        wall = b(y, 1.12, 2.17)
        # Muted daylight entering from adjacent bays.
        falloff = b(z, -.94, .73, .849, 1.283)
        self.dye(self.mix((.817, .917, 1.071), (1.104, 1.031, .912), seed))
        self.dye(falloff)
        side = m('MULTIPLY_ADD', seed, .839, -.431)
        width = m('ABSOLUTE', m('SUBTRACT', x, side))
        notice = m('MULTIPLY', b(width, .316, .342, 1., 0.),
                   b(m('ABSOLUTE', m('SUBTRACT', z, .074)), .163, .18, 1., 0.))
        notice = m('MULTIPLY', notice, m('MULTIPLY', wall, b(other, .47, .66)))
        self.cm = self.mix(self.cm, self.mix('514a3c', '847961', other), notice)
        bookcase = m('MULTIPLY', b(x, .347, .402), b(z, .129, .179, 1., 0.))
        bookcase = m('MULTIPLY', bookcase, m('MULTIPLY', wall, b(seed, .15, .45)))
        self.dye((.421, .374, .34), bookcase)
        strip = self.gap(m('MULTIPLY_ADD', z, 4.114, .52), .092)
        self.dye((.27, .235, .205), m('MULTIPLY', strip, bookcase))
        self.C(self.bs, 'Emission Color', self.cm)
        strength = self.upstream(self.bs, 'Emission Strength')
        daylight = b(seed, .014, .977, .053, .633)
        self.C(self.bs, 'Emission Strength', m('ADD', strength, daylight))

    def glass(self):
        m, b = self.math, self.band
        u, v, panel, valid = self.frame()
        obj = self.N('ObjectInfo', 0, 0, 'Window module').outputs['Random']
        # The corner attribute stays within its pane. Object random separates
        # the instances of the same window, including each opening fanlight.
        seed = m('FRACT', m('MULTIPLY_ADD', obj, 13.73, m('MULTIPLY', panel, 3.358)))
        seed2 = m('FRACT', m('MULTIPLY_ADD', seed, 9.342, .412))
        def curve(x):
            return m('MULTIPLY', x, m('SUBTRACT', 1., x))
        bow = m('MULTIPLY', valid, m('ADD', curve(u), curve(v)))
        tension = b(seed2, .03, .94, .19, .697)
        self.bump(bow, tension, .0162, 'Glass deflection at mullions')
        film = self.noise(self.p, 1.866, 2.7, 'Polish and drying marks', .245)
        self.r = m('MULTIPLY_ADD', b(film, .277, .628), .027, b(seed, .023, .963, .031, .126))
        border = m('MULTIPLY', valid, m('MAXIMUM', self.gap(u, .05), self.gap(v, .053)))
        out = self.out.inputs['Surface']
        sh = out.links[0].from_node if out.is_linked else None
        if self.k in ('glazing', 'coatglass', 'stockpane') and sh and sh.type == 'MIX_SHADER':
            # Preserve the actual rooms and interior lights behind the original
            # thin-glass Fresnel layer. Only modulate the coating and its tint.
            mask = self.upstream(sh, 0)
            if self.k == 'stockpane':
                strength = b(seed2, .054, .925, .861, 1.683)
            else:
                strength = b(seed2, .023, .919, 1.06, 1.836 if self.k == 'glazing' else 1.451)
            self.C(sh, 0, m('MULTIPLY', mask, strength, limit=True))
            self.dye(self.mix((.648, .862, .989), (.943, .979, 1.019), seed))
            for tr in list(self.n.ns):
                if tr.type != 'BSDF_TRANSPARENT':
                    continue
                if self.k == 'stockpane':
                    tint = self.mix((.662, .782, .893), (.938, .973, .993), seed)
                    self.C(tr, 0, self.mix(self.upstream(tr, 0), tint, .851))
                else:
                    tint = self.mix((.673, .735, .802), (.987, .994, .997), seed)
                    self.C(tr, 0, self.mult(self.upstream(tr, 0), tint))
        else:
            hall = self.shot == 'J05'
            deep = '0d2740' if hall else '192e3b'
            sky = '1d5274' if hall else '4a6d7b'
            self.cm = self.mix(self.cm, self.mix(deep, sky, seed), .833 if hall else .708)
            self.C(self.bs, 'Metallic', b(seed2, .11, .895, .538, .817))
            self.C(self.bs, 'Coat Weight', b(seed, .037, .977, .222, .537))
            self.C(self.bs, 'Coat Roughness', b(film, .218, .817, .049, .119))
            if self.k == 'darkglazing' and sh and sh.type == 'MIX_SHADER':
                self.C(sh, 0, b(seed2, .037, .963, .108, .263 if hall else .395))
        self.dye((.47, .519, .562), border)

    def apply(self):
        k = self.k
        if k in STONES or k == 'terracotta':
            self.cladding()
        elif k in BRICK:
            self.brick()
        elif k in GLASS:
            self.glass()
        elif k.startswith('depthbox'):
            self.room()
        elif k == 'floorstone':
            self.floor()
        elif k == 'felt':
            self.roof()
        else:
            self.secondary()
        self.C(self.bs, 'Base Color', self.cm)
        self.C(self.bs, 'Roughness', self.r)
        if self.nor is not None:
            self.C(self.bs, 'Normal', self.nor)
        self.arrange()


def add(sc, cam, spec):
    key = spec['key']
    if key not in ('J05', 'J07', 'J08') or sc.get('masonry_unit'):
        return
    swaps, touched = {}, set()
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or not obj.data.polygons:
            continue
        keys = _scope(key, obj.name)
        mesh = obj.data
        if not keys or mesh in touched:
            continue
        names = [a.name.partition('.')[0] if a else '' for a in mesh.materials]
        active = keys.intersection(names)
        if not active:
            continue
        column = obj.name.startswith('原型 | 艺博门廊包石柱')
        if active & (STONES | GLASS | {'terracotta', 'warmGranite'}):
            _frame(mesh, names, column)
        for i, name in enumerate(names):
            if name not in active:
                continue
            original = mesh.materials[i]
            slot = (original, column)
            if slot not in swaps:
                if not original.node_tree or not any(n.type == 'BSDF_PRINCIPLED'
                                                     for n in original.node_tree.nodes):
                    continue
                mat = original.copy()
                Finish(mat, key, column).apply()
                mat.name = name + '.' + key + ('.drum' if column else '')
                swaps[slot] = mat
            mesh.materials[i] = swaps[slot]
        touched.add(mesh)
    sc['masonry_unit'] = key
    print('MASONRY', key, len(touched), 'meshes', sorted(m.name for m in swaps.values()), flush=True)

