"""Close the visible slab edges and finish the metalwork in J08 and J05.

Runs on the loaded stage after film_edu_last8. The original panel attributes,
glass layers, fitted rails, column heads and sculpted lettering are retained.
"""
from math import atan2, cos, pi, radians, sin, tau

import bpy
from mathutils import Matrix, Vector

from film_chamber8 import Skin
from film_inside import Detail
from film_edu_finish import fitting
from film_facade_polish import FRAME, _frame


def _object(sc, prefix):
    return next(o for o in sc.objects if o.type == 'MESH' and o.name.startswith(prefix))


def _copy(o, key, name):
    slot = next(s for s in o.material_slots if s.material and
                s.material.name.partition('.')[0] == key)
    mat = slot.material.copy()
    mat.name = name
    slot.material = mat
    return Skin(mat)


def _local(s, origin, angle):
    x, y, z = s.split(s.vec('SUBTRACT', s.p, tuple(origin)))
    m = s.math
    c, u = cos(angle), sin(angle)
    return (m('MULTIPLY_ADD', x, c, m('MULTIPLY', y, u)),
            m('MULTIPLY_ADD', y, c, m('MULTIPLY', x, -u)), z)


def _stripe(s, x, c, inner, outer):
    return s.band(s.math('ABSOLUTE', s.math('SUBTRACT', x, c)), inner, outer, 1., 0.)


def _annulus(d, mat, x, y, profile, n=28):
    """Turn a closed cross section, leaving the light aperture open."""
    base = len(d.vertices)
    for r, z in profile:
        for i in range(n):
            a = tau*i/n
            d.vertices.append((x+r*cos(a), y+r*sin(a), z))
    for j in range(len(profile)):
        a = base+j*n
        b = base+((j+1) % len(profile))*n
        for i in range(n):
            k = (i+1) % n
            d.face(mat, [a+i, a+k, b+k, b+i], True)


def _gallery_eaves(sc, wall, a):
    """One return course below the existing first joint at 15.219 m.

    The slab stops 6 mm shy of the east wall and 83 mm short of the south
    reveal. The north return actually stands proud by 46 mm. Keep the
    structural slab and fold the last course just past each of those edges.
    """
    shell = Detail('J08 · 东翼折返包石', wall.location, a)
    bead = Detail('J08 · 廊下滴槽和压边', wall.location, a)
    stone = next(m.name for m in wall.data.materials if m.name.startswith('roseStone.'))
    metal = fitting('TAM edge bronze', '554b3f', '998976', .469, .614).name
    shade = fitting('TAM open joint', '302d2b', '514740', .721, .096).name
    for lo, hi, sy in ((-29.213, -2.039, -1), (6.729, 29.173, 1)):
        edge = hi if sy < 0 else lo
        mid = (lo+hi)*.5
        n = hi-lo
        # The veneer is flush with the face above. A fine dark gasket is
        # visible between it and the existing first raised (darker) course.
        shell.box(stone, (77.517, mid, 15.086), (.046, n, .252))
        bead.box(shade, (77.525, mid, 15.216), (.029, n, .0089))
        bead.box(metal, (77.483, mid, 14.951), (.114, n, .019))
        bead.box(shade, (77.399, mid, 14.952), (.048, n, .012))
        side = edge if sy == -1 else 6.681
        length = 77.494-31.794
        cx = 77.494-length/2
        shell.box(stone, (cx, side+sy*.051, 15.094), (length, .102, .268))
        bead.box(shade, (cx, side+sy*.017, 15.232), (length, .034, .009))
        bead.box(metal, (cx, side+sy*.058, 14.951), (length, .116, .019))
        bead.box(shade, (cx, side+sy*.147, 14.952), (length, .053, .012))
    # Wrap the visible horizontal return at the short wall below the slot.
    # Its open top would otherwise show sky through the hollow shaft.
    bead.box(metal, (60.826, 5.481, 15.412), (7.945, 2.524, .034))
    bead.box(metal, (64.796, 5.481, 15.389), (.019, 2.529, .049))
    bead.box(metal, (60.826, 4.218, 15.389), (7.952, .018, .05))
    for i in range(1, 8):
        bead.box(shade, (56.852+i*.993, 4.222, 15.41), (.012, .037, .038))
    ob = shell.finish(sc, .0038)
    _frame(ob.data, ['roseStone'], False)
    bead.finish(sc, .00146).modifiers[-1].segments = 2


def _gallery_light(sc, wall, a):
    # At the water court the recessed lights are flush with the underside.
    # An annular lip catches a small sky return around each existing diffuser.
    dark = fitting('TAM lamp socket', '282521', '52473e', .473, .517).name
    ring = fitting('TAM lamp trim', '817b70', 'c5b9a4', .32, .71).name
    d = Detail('J08 · 水庭筒灯嵌圈', wall.location, a)
    # The old continuous strips ran through the middle of every lens and
    # 2.67 m into open air over the slot. Seat them against the soffit and
    # divide each one at the two circular openings along its length.
    court = _object(sc, '钢柱与包石列柱 | 南向水庭')
    mesh = court.data
    datum = Matrix.Translation(wall.location) @ Matrix.Rotation(a, 4, 'Z')
    to_local = datum.inverted() @ court.matrix_world
    from_local = to_local.inverted()
    joint = mesh.materials.find('joint')
    strips = {i for f in mesh.polygons if f.material_index == joint for i in f.vertices}
    for i in strips:
        p = to_local @ mesh.vertices[i].co
        if p.x < 31.77 or not 14.91 < p.z < 14.944:
            continue
        if abs(abs(p.y)-25.908) < .002:
            p.y = 18.319 if p.y > 0 else -18.319
        elif abs(abs(p.y)-4.028) < .002:
            if p.y > 0:
                p.y = 6.846
        else:
            continue
        p.z += .031
        mesh.vertices[i].co = from_local @ p
    mesh.update()
    for i in range(3, 9):
        x = 7.978+8.1*i
        for side in (-1, 1):
            for lo, hi in ((18.583, 22.363), (22.627, 25.908)):
                d.box('joint', (x, side*(lo+hi)*.5, 14.959), (.028, hi-lo, .029))
        for y in (-22.495, -18.451, 18.451, 22.495):
            _annulus(d, dark, x, y, ((.087, 14.916), (.119, 14.916),
                                     (.124, 14.956), (.093, 14.956)))
            _annulus(d, ring, x, y, ((.113, 14.915), (.131, 14.915),
                                     (.139, 14.922), (.137, 14.957),
                                     (.127, 14.957)))
    d.finish(sc)
    # Retain the metric panel map in white.J08. The much darker, warmer
    # figure of the suspended panels is visible in modern_photos/A_04.
    floor = _object(sc, '展厅与挑空 | 可步行层板')
    s = _copy(floor, 'white', 'J08 • 天井廊底')
    m, b = s.math, s.band
    x, _, z = _local(s, wall.location, a)
    nz = s.split(s.p.node.outputs['Normal'])[2]
    soffit = m('MULTIPLY', _stripe(s, z, 14.955, .024, .05), b(nz, -.985, -.90, 1., 0.))
    soffit = m('MULTIPLY', soffit, b(x, 30., 32.))
    mottling = s.noise(s.vec('MULTIPLY', s.p, (.87, 2.82, 1.)), 1.51, 3.4,
                       'Bed of the sediment', .286)
    tint = s.mix((.721, .636, .548), (1.043, .958, .883), b(mottling, .273, .716))
    s.set('Base Color', s.mult(s.upstream(s.bs, 'Base Color'), tint, soffit))
    s.arrange()


def _gallery_sign(wall, a):
    """Restrict the brushed cut edges to the three sets of raised letters."""
    selected = []
    orientation = Matrix.Rotation(-a, 3, 'Z')
    for alloy in ('steel', 'agedbronze'):
        i = wall.data.materials.find(alloy)
        mat = wall.data.materials[i].copy()
        mat.name = 'J08 • 东墙字面 ' + alloy
        s = Skin(mat)
        m, b = s.math, s.band
        nx, ny, _ = s.split(s.p.node.outputs['Normal'])
        front = b(m('MULTIPLY_ADD', nx, cos(a), m('MULTIPLY', ny, sin(a))), .26, .94)
        polish = s.noise(s.vec('MULTIPLY', s.p, (6.7, 5.2, 167.)), 1., 2.33,
                         'Anisotropic finish along the face')
        edge = (.355, .402, .438) if alloy == 'steel' else (.449, .411, .368)
        face = (.85, .926, 1.029) if alloy == 'steel' else (1.094, 1.015, .948)
        tint = s.mix(edge, face, front)
        s.set('Base Color', s.mult(s.upstream(s.bs, 'Base Color'), tint))
        r = s.mix(.468, b(polish, .209, .721, .398, .219), front)
        s.set('Roughness', r)
        s.set('Metallic', b(front, 0., 1., .597, .74))
        s.arrange()
        wall.data.materials.append(mat)
        count = 0
        for p in wall.data.polygons:
            if p.material_index != i:
                continue
            q = orientation @ (wall.matrix_world @ p.center - wall.location)
            if q.x > 77.427 and 19.55 < q.z < 21.76:
                p.material_index = len(wall.data.materials)-1
                count += 1
        selected.append(count)
    wall.data.update()
    # Isolated rain tracks below the cap and the lower edges of the signs.
    # Height and width are measured in the same local axes as the lettering.
    for key in ('roseStone', 'roseDark'):
        s = _copy(wall, key, 'J08 • 东翼粉砂岩 ' + key)
        m, b = s.math, s.band
        x, y, z = _local(s, wall.location, a)
        end = b(x, 77.512, 77.532)
        first = m('MULTIPLY', _stripe(s, y, -14.68, 3.01, 3.62),
                  _stripe(s, z, 19.687, .16, .915))
        second = m('MULTIPLY', _stripe(s, y, 17.754, 5.24, 6.47),
                   _stripe(s, z, 19.384, .197, 1.172))
        lead = m('MAXIMUM', b(z, 23.929, 25.165), m('MAXIMUM', first, second))
        fine = s.noise(s.vec('MULTIPLY', s.p, (2.06, 5.174, .147)), 1.23, 3.47,
                       'Broken tracks below the parapet', .156)
        trace = m('MULTIPLY', m('MULTIPLY', end, lead), b(fine, .489, .708, 0., .495))
        s.set('Base Color', s.mult(s.upstream(s.bs, 'Base Color'), (.69, .662, .631), trace))
        s.set('Roughness', m('MULTIPLY_ADD', trace, .136, s.upstream(s.bs, 'Roughness')))
        s.arrange()
    return selected


def _gallery_pool(sc, wall, a):
    # This shallow, sheltered reflecting pool inherited the open-water
    # surface. Keep the same moving wave trains with lower in-court gain.
    court = _object(sc, '钢柱与包石列柱 | 南向水庭')
    s = _copy(court, 'water', 'J08 • 水庭静水')
    m, b = s.math, s.band
    x, y, z = _local(s, wall.location, a)
    rim = m('MINIMUM', m('SUBTRACT', 70.052, x), m('SUBTRACT', -12.718, y))
    bump = s.n.ns['Moving water • millimetre deflection']
    body = s.upstream(bump, 'Height')
    shelter = m('MULTIPLY', b(y, -31., -18., .435, .216), b(rim, .01, .48, .31, 1.))
    height = m('MULTIPLY', body, shelter)
    dy = m('ADD', y, 24.38)
    for centre in (56.7, 64.8):
        dx = m('SUBTRACT', x, centre)
        dist = m('SQRT', m('MULTIPLY_ADD', dx, dx, m('MULTIPLY', dy, dy)))
        contact = b(dist, .885, .917, 1., 0.)
        height = m('MULTIPLY_ADD', m('MULTIPLY', contact, contact), .00185, height)
    s.C(bump, 'Height', height)
    s.set('Base Color', s.mix(s.upstream(s.bs, 'Base Color'), '203934', .756))
    s.set('Transmission Weight', .156)
    s.set('Roughness', b(rim, .031, .842, .0331, .0196))
    pier = bpy.data.objects['原型 | 艺博门廊包石柱']
    s = _copy(pier, 'nickel', 'J08 • 包石柱脚')
    m, b = s.math, s.band
    x, y, z = _local(s, wall.location, a)
    pool = m('MULTIPLY', _stripe(s, x, 60.826, 8.921, 9.462),
             _stripe(s, y, -24.38, 1., 3.))
    noise = s.noise(s.p, 9.47, 2.76, 'Evaporation line on brushed sleeves', .18)
    height = m('MULTIPLY_ADD', noise, .027, z)
    band = m('MULTIPLY', pool, b(height, .107, .184, 1., 0.))
    salt = m('MULTIPLY', pool, _stripe(s, height, .144, .004, .015))
    color = s.mult(s.upstream(s.bs, 'Base Color'), (.659, .654, .682))
    color = s.mult(color, (.419, .484, .435), band)
    s.set('Base Color', s.mult(color, (1.521, 1.443, 1.282), salt))
    s.set('Roughness', m('MULTIPLY_ADD', band, -.115, b(noise, .294, .741, .274, .498)))
    s.arrange()


def _gallery(sc):
    wall = _object(sc, '艺术博物馆 | 南北翼')
    angle = atan2(.030934, .9995215)
    _gallery_eaves(sc, wall, angle)
    _gallery_light(sc, wall, angle)
    counts = _gallery_sign(wall, angle)
    _gallery_pool(sc, wall, angle)
    return {'returns': 4, 'rings': 24, 'sign_faces': counts}


def _register_ceramic(ob, a, lamp=False):
    """Put the finish back on the physical tile beds, including oblique cuts."""
    me = ob.data
    data = me.attributes[FRAME].data
    tr = Matrix.Rotation(-a, 3, 'Z') @ ob.matrix_world.to_3x3()
    slot = next(i for i, mat in enumerate(me.materials) if mat.name.startswith('terracotta.'))
    rows = 0
    for poly in me.polygons:
        if poly.material_index != slot or abs(poly.normal.z) > .97:
            continue
        corners = [tr @ me.vertices[i].co for i in poly.vertices]
        heights = [v.z for v in corners]
        if lamp:
            # The old lamp has sixteen 10 mm seams punched at 352 mm
            # centres. Equal divisions of the overall height drifted off.
            t = [(z-1.8545)/.352 for z in heights]
        else:
            if max(v.y for v in corners) > .695 or max(abs(v.x) for v in corners) > 16.941:
                continue
            low, high = min(heights), max(heights)
            if low >= 6.547 and high <= 15.153 and max(v.y for v in corners) > .001:
                # The cheek is ruled between heights 12.977 and 15.152.
                # Along its inclined bed z + slope*y is constant.
                t = [(v.z-6.548+(15.152-12.977)*v.y/.694)*26/8.604+.015
                     for v in corners]
            elif high-low > 1. and all(abs(v.y) < .001 for v in corners):
                t = [(z-low)*round((high-low)/.315)/(high-low) for z in heights]
            else:
                continue
        for li, v in zip(poly.loop_indices, t):
            data[li].vector.y = v
        rows += 1
    me.update()
    return rows


def _lanterns(sc, plaza, a):
    # The four western lights cross the frame just below eye level. Keep
    # their cages and the folded caps already fitted by film_edu_last8.
    metal = fitting('Seat for the diffuser', '312e29', '716351', .369, .647).name
    oxide = fitting('Blackened straps', '232425', '4b4139', .417, .653).name
    glass = fitting('Milk glass unlit', '999888', 'd8d6c5', .458, 0.).name
    d = Detail('J05 · 方灯内胆与铆接件', plaza.location, a)
    for x in (-6.269, 6.696, 18.428, 31.015):
        y = -84.231
        d.box(oxide, (x, y, 1.491), (1.042, 1.042, .026))
        d.box(metal, (x, y, 7.367), (1.033, 1.033, .061))
        # Inside the existing opal outer shade. No added light source.
        d.spindle(oxide, (x, y, 7.429), (0, 0, 1),
                  ((0., .249), (.134, .228), (.176, .098), (.323, .083)))
        d.spindle(glass, (x, y, 7.722), (0, 0, 1),
                  ((0., .115), (.076, .193), (.646, .196), (.755, .133)))
        d.spindle(metal, (x, y, 8.429), (0, 0, 1),
                  ((0., .229), (.042, .216), (.107, .089), (.389, .071)))
        for j in range(4):
            rot = Matrix.Rotation(j*pi/2, 3, 'Z')

            def pt(u, v, z):
                return Vector((x, y, z)) + rot @ Vector((u, v, 0.))

            d.box(oxide, pt(0., -.561, 7.479), (.152, .025, .132), rot)
            d.box(metal, pt(0., -.609, 8.1155), (.106, .023, .064), rot)
            for u, v, z in ((-.565, -.717, 8.817), (.565, -.717, 8.817),
                            (0., -.624, 8.1155), (0., -.578, 7.48)):
                d.spindle(metal, pt(u, v, z), rot @ Vector((0., 1., 0.)),
                          ((0., .011), (.004, .017), (.022, .017)), 10)
    d.finish(sc, .00168).modifiers[-1].segments = 1

    s = _copy(plaza, 'frosted', 'J05 • 方灯磨砂罩')
    film = s.noise(s.vec('MULTIPLY', s.p, (6.82, 6.82, .863)), 1., 3.85,
                   'Dried rain on the diffuser', .213)
    mix = s.upstream(s.out, 'Surface').node
    s.C(mix, 0, s.band(film, .283, .741, .559, .693))
    s.set('Roughness', s.band(film, .261, .694, .276, .466))
    s.set('Transmission Weight', .843)
    s.arrange()
    s = _copy(plaza, 'terracotta', 'J05 • 方灯陶板')
    z = _local(s, plaza.location, a)[2]
    m, b = s.math, s.band
    wash = s.noise(s.vec('MULTIPLY', s.p, (8.193, 7.65, .954)), 1., 2.61,
                   'Seepage below the lantern', .193)
    exposed = m('MAXIMUM', b(z, 1.772, 2.321, 1., 0.), b(z, 6.688, 7.383))
    splash = m('MULTIPLY', exposed, b(wash, .274, .738, .017, .692))
    s.set('Base Color', s.mult(s.upstream(s.bs, 'Base Color'), (.588, .614, .642), splash))
    s.set('Roughness', m('MULTIPLY_ADD', splash, .117, s.upstream(s.bs, 'Roughness')))
    s.arrange()


def _walk(sc, plaza, a):
    # Individual worn noses follow the two turning flights. The upper
    # landing takes a broad sweep of shoes toward the three entrance doors.
    s = _copy(plaza, 'floorstone', 'J05 • 广场石材磨耗')
    m, b = s.math, s.band
    x, y, z = _local(s, plaza.location, a)
    level = m('MAXIMUM', m('ROUND', m('MULTIPLY_ADD', z, 18/3.115, .076*18/3.115-1.)), 0.)
    offset = m('MULTIPLY_ADD', level, .587, b(level, 8., 9., 0., 3.3))
    south = m('SUBTRACT', m('ADD', y, 91.548), offset)
    west = m('SUBTRACT', m('SUBTRACT', 48.648, x), offset)
    nose = m('MINIMUM', m('ABSOLUTE', south), m('ABSOLUTE', west))
    stair = m('MULTIPLY', b(nose, .033, .233, 1., 0.), b(z, 3.039, 3.042, 1., 0.))
    advance = m('MULTIPLY_ADD', y, -.074, -2.49)
    path = b(m('ABSOLUTE', m('SUBTRACT', x, advance)), 4.7, 14., .623, .0)
    flow = s.noise(s.p, .524, 3.715, 'Swept paths across the forecourt', .319)
    polish = m('MULTIPLY', m('MAXIMUM', path, stair), b(flow, .264, .69, .127, .983))
    rough = s.upstream(s.bs, 'Roughness')
    s.set('Roughness', m('MAXIMUM', .247, m('MULTIPLY_ADD', polish, -.121, rough)))
    s.set('Base Color', s.mult(s.upstream(s.bs, 'Base Color'), (1.141, 1.115, 1.098), polish))
    s.arrange()


def _glass(ob, key, a, fan=False):
    """Reset pane pressure at the actual bars visible in N_05 and N_06."""
    s = _copy(ob, key, 'J05 • ' + ('音乐厅三角窗' if fan else '学堂菱形窗'))
    m, b = s.math, s.band
    _, y, z = _local(s, ob.location, a)
    attr = s.N('Attribute', 0, 0, 'Measured lites')
    attr.attribute_name = FRAME
    u, v, seed = s.split(attr.outputs['Vector'])
    valid = b(seed, 0., .009)
    if fan:
        mask = m('MULTIPLY', b(y, .70, .753, 1., 0.), b(z, 12.961, 12.975))
        mask = m('MULTIPLY', mask, b(z, 15.153, 15.19, 1., 0.))
        lower, higher = .448, .919
    else:
        mask = b(z, 6.95, 7.085)
        lower, higher = .39, .77
    mask = m('MULTIPLY', mask, valid)
    apex = m('SUBTRACT', m('MULTIPLY', v, .5), m('ABSOLUTE', m('SUBTRACT', u, .5)))
    courses = m('ADD', b(v, 0., lower), m('ADD', b(v, lower, higher), b(v, higher, 1.)))
    if fan:
        divisions = m('MULTIPLY', u, 2.)
    else:
        high = b(z, 11., 13.6)
        divisions = m('MULTIPLY_ADD', u, high, u)
        courses = m('MULTIPLY_ADD', high, m('SUBTRACT', m('MULTIPLY', v, 4.), courses), courses)
        # Both half-kites share the central apex, with a cross rail at
        # half height. The side stile ends at the two quarter points.
        side = m('SUBTRACT', m('MINIMUM', v, m('SUBTRACT', 1., v)), m('MULTIPLY', u, .5))
        apex = m('MULTIPLY_ADD', high, m('SUBTRACT', side, apex), apex)

    def sag(t):
        f = m('FRACT', t)
        return m('MULTIPLY', f, m('SUBTRACT', 1., f))

    bow = m('MULTIPLY', sag(courses), sag(divisions))
    bow = m('MULTIPLY', b(apex, .0, .162, 0., 4.), bow)
    node = s.n.ns['Glass deflection at mullions']
    old = s.upstream(node, 'Height')
    s.C(node, 'Height', m('MULTIPLY_ADD', mask, m('SUBTRACT', bow, old), old))
    co = s.N('CombineXYZ', 0, 0, 'Column and lite')
    s.C(co, 0, m('FLOOR', divisions))
    s.C(co, 1, m('FLOOR', courses))
    s.C(co, 2, seed)
    noise = s.N('TexWhiteNoise', 0, 0, 'Coating variation between panes')
    s.C(noise, 'Vector', co.outputs[0])
    batch = noise.outputs[0]
    tint = s.mix((.693, .822, .938), (1.013, 1.152, 1.228), batch)
    s.set('Base Color', s.mult(s.upstream(s.bs, 'Base Color'), tint, mask))
    s.set('Coat Weight', s.mix(s.upstream(s.bs, 'Coat Weight'),
                               b(batch, .016, .954, .263, .414), mask))
    s.arrange()


def _portal(sc, portal, a):
    # The music hall photographs show fine vertical fluting on the outer
    # brass jambs and deeper shadow in the four stepped returns.
    strip = fitting('Entrance cover strip', '745331', 'cca773', .321, .766).name
    dark = fitting('Entrance bronze rebate', '34291e', '715133', .434, .559).name
    d = Detail('J05 · 门套折铜与伸缩缝', portal.location, a)
    for j in range(4):
        x = 9.738-.34*j
        y = -33.8125+.164*j
        height = 4.443-.191*j
        for side in (-1, 1):
            d.box(dark, (x*side, y-.009, 3.111), (.344, .027, .135))
            for k in range(1, 4):
                z = 3.039+height*k/4
                d.box(dark, (x*side, y-.005, z), (.34, .014, .012))
                d.box(dark, ((x-.1735)*side, y+.079, z), (.012, .164, .012))
            d.box(strip, ((x-.163)*side, y-.004, 3.039+height*.5),
                  (.015, .016, height-.033))
        if j == 0:
            for k in range(-8, 9):
                d.box(dark, (k*1.139, y-.006, 3.039+height), (.016, .014, .216))
    for side in (-1, 1):
        for j in range(1, 10):
            d.box(strip, ((6.597+j*.0768)*side, -35.541, 4.666), (.016, .024, 3.215))
        for j in (1, 2):
            d.box(dark, (6.981*side, -35.549, 3.039+j*1.079), (.75, .017, .015))
        d.box(dark, (6.981*side, -35.542, 3.101), (.766, .029, .102))
    d.finish(sc, .00216).modifiers[-1].segments = 1
    # Isolate the broad sheet faces from the gold letters and hardware.
    mesh = portal.data
    src = mesh.materials.find('gold')
    mat = mesh.materials[src].copy()
    mat.name = 'J05 • 拉丝黄铜板'
    mesh.materials.append(mat)
    for face in mesh.polygons:
        if face.material_index == src and face.area > .121:
            face.material_index = len(mesh.materials)-1
    mesh.update()
    s = Skin(mat)
    m, b = s.math, s.band
    x, y, z = _local(s, portal.location, a)
    fine = s.noise(s.vec('MULTIPLY', s.p, (127., 133., 1.327)), 1., 2.4, 'Fine vertical grain')
    touch = s.noise(s.vec('MULTIPLY', s.p, (1.74, 1.645, .416)), 1., 2.82,
                    'Repolished copper sheets', .327)
    foot = m('MULTIPLY', b(z, 3.08, 3.597, 1., 0.), b(touch, .275, .717, .207, .916))
    tint = s.mix((.692, .728, .817), (1.176, 1.147, 1.031), b(touch, .19, .777))
    body = s.mult(s.upstream(s.bs, 'Base Color'), tint)
    s.set('Base Color', s.mult(body, (.519, .477, .39), foot))
    s.set('Roughness', m('MULTIPLY_ADD', foot, .133, b(fine, .213, .726, .221, .421)))
    s.micro(fine, .00032, .142)
    s.arrange()


def _concert(sc):
    plaza = _object(sc, '新学堂 | 人字铺装')
    main = _object(sc, '新清华学堂 | 赭红')
    portal = _object(sc, '新清华学堂 | 西入口')
    music = _object(sc, '蒙民伟音乐厅 | 十五折面')
    a = radians(-86.96608)
    music_angle = a+pi/2+.009953
    columns = _register_ceramic(plaza, a, True)
    panels = _register_ceramic(music, music_angle)
    _lanterns(sc, plaza, a)
    _walk(sc, plaza, a)
    _portal(sc, portal, a)
    _glass(main, 'darkglazing', a)
    _glass(music, 'glassblue', music_angle, True)
    return {'lights': 4, 'lamp_faces': columns, 'concert_tiles': panels}


def add(sc, cam, spec):
    key = spec.get('key')
    op = {'J05': _concert, 'J08': _gallery}.get(key)
    if op is None or sc.get('arts146'):
        return
    report = op(sc)
    sc['arts146'] = key
    print('ARTS146', key, report, flush=True)
