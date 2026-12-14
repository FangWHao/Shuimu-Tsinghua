"""Runtime inserts for the fourth-building atrium and lecture room 6A103.

Both takes use the original teaching models, actors, fixtures and slides.
Coordinates below are in metres in the atrium grid or relative to the centre
of the projected image in 6A103. Append film_distance8 after this interlude.
"""
from math import cos, sin, pi, radians
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

from film_edu_finish import Parts, Skin, fitting, world_vertices


FOUR = (-64.94943539, 21.42886852, 0.), .057710897
SIX = (147.1504, 18.1797, 2.9319), 3.16895


def _axes(angle):
    c, s = cos(angle), sin(angle)
    return np.array(((c, -s, 0.), (s, c, 0.), (0., 0., 1.)))


def _world(frame, position):
    return Vector(_axes(frame[1]) @ position + frame[0])


def _light(sc, frame, label, pos, target, color, watts, width, height):
    data = bpy.data.lights.new(label, 'AREA')
    data.color = color
    data.energy = watts
    data.shape = 'RECTANGLE'
    data.size, data.size_y = width, height
    data.spread = radians(126.)
    ob = bpy.data.objects.new(label, data)
    sc.collection.objects.link(ob)
    ob.location = _world(frame, pos)
    ob.rotation_euler = (_world(frame, target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def _hide(item):
    item.hide_render = True
    item.hide_viewport = True


def _crop(cloud, keep):
    """Trim point instances in memory, retaining per-point size and rotation."""
    if not keep.any():
        _hide(cloud)
    elif not keep.all():
        bm = bmesh.new()
        bm.from_mesh(cloud.data)
        bm.verts.ensure_lookup_table()
        remove = [bm.verts[int(i)] for i in np.flatnonzero(~keep)]
        bmesh.ops.delete(bm, geom=remove, context='VERTS')
        if cloud.data.users > 1:
            cloud.data = cloud.data.copy()
        bm.to_mesh(cloud.data)
        bm.free()
        cloud.data.update()


def _isolate(sc, building):
    classroom = building.startswith('第六')
    for c in list(sc.collection.children):
        if c.name.startswith(('00 ', '99 ', '98 ')):
            continue
        if c.name.startswith('07 教学与阅览'):
            for other in c.children:
                if other.name != building:
                    _hide(other)
        elif classroom and c.name.startswith('34 校园时光'):
            for sub in c.children:
                if not sub.name.startswith('08 自习与阅读'):
                    _hide(sub)
        elif classroom and c.name.startswith('05 水系与庭园'):
            for sub in c.children:
                if not sub.name.startswith('树冠'):
                    _hide(sub)
        elif not (classroom and c.name.startswith('04 地表与道路')):
            _hide(c)
    if not classroom:
        return
    # Keep the backs of the seated, animated readers. No standing portraits
    # or pedestrian crowds are needed for the projection and desk sightline.
    cam_space = _axes(SIX[1])
    upper = tuple(building + ' | F' + str(i) for i in range(2, 6))
    for layer in (building, '08 自习与阅读', '05 水系与庭园'):
        for ob in list(bpy.data.collections[layer].all_objects):
            if ob.hide_render:
                continue
            if layer == '08 自习与阅读' and not ob.name.startswith(('use_desk', '书本、讲义和电脑')):
                _hide(ob)
                continue
            if ob.type == 'LIGHT' and '6A103' not in ob.name:
                _hide(ob)
                continue
            if ob.type != 'MESH':
                continue
            if ob.name.startswith(upper):
                _hide(ob)
                continue
            if 'rot' not in ob.data.attributes or ob.data.polygons:
                continue
            x, y, z = ((world_vertices(ob) - SIX[0]) @ cam_space).T
            if layer == '05 水系与庭园':
                # The two daylit slots beside the board subtend only a few
                # degrees. Keep a wider margin for crowns and afternoon shade.
                opening = abs(abs(x) - .332*(y+7.7)) < 5.7 + .113*(y+7.7)
                solar = (abs(x - 2.2*y) < 9.) & (y < 24.)
                keep = (y > 1.) & (y < 96.) & (opening | solar)
            elif '木窗与遮阳' in ob.name:
                continue
            else:
                keep = (abs(x) < 4.63) & (y > -8.51) & (y < .77) & (z > -2.6) & (z < 1.88)
            _crop(ob, keep)


def _reader(sc):
    # Exchange the occupied and empty *complete* study positions at either
    # side of the aisle. Both use desk_six and sit_six0 at the same height.
    # The laptop, chair and original seated performance move as a unit.
    a, b = np.array((-3.13, -5.128)), np.array((.82, -4.071))
    shift = _axes(SIX[1]) @ np.array((*(b-a), 0.))
    moved = []
    for o in sc.objects:
        if o.hide_render or o.type != 'MESH' or not o.name.startswith(
                ('学习桌 desk_six', '教室座椅 sit_six0', '书本、讲义和电脑', 'use_desk18_1')):
            continue
        if 'rot' not in o.data.attributes or o.data.polygons:
            continue
        pos = (world_vertices(o) - SIX[0]) @ _axes(SIX[1])
        for center, sign in ((a, 1.), (b, -1.)):
            x, y = (pos[:, :2] - center).T
            mask = (abs(x) < .238) & (y > -.616) & (y < .165) & (pos[:, 2] > -2.29) & (pos[:, 2] < -1.43)
            for i in np.flatnonzero(mask):
                moved.append((o, int(i), sign))
    if len(moved) != 7:
        return
    for ob, i, sign in moved:
        ob.data.vertices[i].co += Vector(sign * shift)
        ob.data.update()


def _finish(src, key):
    kind = src.name.split('.')[0]
    s = Skin(src, key, 'interior')
    if kind == 'glazing':
        # The old scene used the exterior double-pane reflection for single
        # balustrade glass. Retain Fresnel and the transparent shadow path.
        for node in s.n.ns:
            if node.type == 'MATH' and node.operation == 'MULTIPLY_ADD' and node.inputs[0].is_linked:
                if node.inputs[0].links[0].from_node.type == 'FRESNEL':
                    node.inputs[1].default_value = .962
                    node.inputs[2].default_value = .005
            if node.type == 'BSDF_TRANSPARENT':
                node.inputs[0].default_value = (.964, .983, .978, 1.)
            if node.type == 'BUMP':
                node.inputs['Strength'].default_value *= .51
        return s.mat
    if kind.startswith('paint_'):
        wear = s.noise(s.p, 1.77, 3., 'Small differences in the enamel', .08)
        peel = s.noise(s.p, 115., 2., 'Powder coating')
        hand = kind == 'paint_d79c2f'
        s.tint = s.mult(s.tint, s.band(wear, .265, .721, .868, 1.062))
        s.rough = s.band(peel, .268, .743, .226 if hand else .364, .417 if hand else .554)
        s.C(s.bs, 'Metallic', .36 if hand else .108)
        s.C(s.bs, 'Coat Weight', .188 if hand else .109)
        s.bump(peel, .193, .00086, 'Enamel orange peel')
    elif kind == 'slateboard':
        pos = s.vec('MULTIPLY', s.p, (.624, .763, 4.49))
        chalk = s.noise(pos, 1.7, 3., 'Wiped chalk haze', .31)
        s.tint = s.mix(s.tint, '918e79', s.band(chalk, .391, .694, 0., .069))
        s.rough = s.band(chalk, .225, .762, .519, .738)
    else:
        grain = s.noise(s.p, 28., 2.8, 'Decorated plaster')
        cloud = s.noise(s.p, .783, 3.1, 'Painter overlap', .24)
        s.tint = s.mult(s.tint, s.band(cloud, .303, .718, .893, 1.048))
        s.tint = s.mult(s.tint, s.band(grain, .214, .728, .947, 1.049))
        s.rough = s.mix(s.rough, .684, .424)
        s.bump(grain, .276, .0018, 'Fine sand in the paint')
    return s.finish()


def _surfaces(sc, key):
    swaps = {}
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        if key == 'I06' and ob.name.startswith('第四教学楼 | F'):
            tags = ('paint_b6382e', 'paint_b23220', 'paint_d79c2f', 'glazing', 'whitepanel')
        elif key == 'I06' and ob.name.startswith('第四教学楼 | 主体'):
            tags = ('whitepanel',)
        elif key == 'I07' and ob.name.startswith('第六教学楼A区 | F1'):
            tags = ('whitepanel',)
        elif key == 'I07' and ob.name == '原型 | 书写板与屏幕 0':
            tags = ('slateboard',)
        else:
            continue
        for i, src in enumerate(ob.data.materials):
            if src and src.name in tags:
                if src not in swaps:
                    swaps[src] = _finish(src, key)
                ob.data.materials[i] = swaps[src]
    return len(swaps)


def _soft_edges(sc):
    # Roll the painted edges only. Keep the disconnected glass sheets,
    # printed signs and the walkway geometry out of the bevel operation.
    for o in sc.objects:
        if o.type != 'MESH' or not o.name.startswith('第四教学楼 | F'):
            continue
        ids = {i for i, m in enumerate(o.data.materials) if m and 'interior • paint_' in m.name}
        if not ids:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        edges = [e for e in bm.edges if e.is_manifold and
                 all(f.material_index in ids for f in e.link_faces)]
        if edges:
            bmesh.ops.bevel(bm, geom=edges, offset=.0033, segments=2,
                            affect='EDGES', clamp_overlap=True)
            bm.to_mesh(o.data)
            o.data.update()
        bm.free()


def _courtyard(sc):
    # The early atrium file only contains a ground plane past the west and
    # south windows. Reuse the measured trees from the same campus assembly.
    source = Path(__file__).resolve().parents[1] / 'stage' / 'classes03.blend'
    species = ('原型 | 国槐型 • 近景2', '原型 | 国槐型 • 近景1', '原型 | 秋色槭 • 近景1')
    with bpy.data.libraries.load(str(source), link=False) as (lib, selected):
        selected.objects = list(species)
    for k, p, angle, scale in (
            (0, (-5.635, -18.635, .041), -.7793, (.7432, .8095, .782)),
            (1, (-5.923, -23.627, .041), -.1698, (.7019, .7517, .701)),
            (1, (-1.220, -28.907, .041), -1.1845, (.7937, .679, .792)),
            (2, (-18.134, -26.928, .041), -2.215, (.6767, .6205, .683))):
        ob = bpy.data.objects.new('I06 • 窗外 ' + species[k][5:], selected.objects[k].data)
        ob.location = _world(FOUR, p)
        ob.rotation_euler.z = angle
        ob.scale = scale
        sc.collection.objects.link(ob)


def _oak():
    s = Skin(bpy.data.materials['brasswood'], 'I06', 'oak')
    v = s.vec('MULTIPLY', s.p, (22., 22., 1.07))
    grain = s.noise(v, 1.81, 3., 'Quarter-sawn oak', .101)
    s.tint = s.mix('b5895f', 'dfbc8c', s.band(grain, .24, .77))
    s.tint = s.mult(s.tint, s.band(s.island, .03, .972, .836, 1.062))
    s.rough = s.band(grain, .232, .68, .414, .553)
    s.bump(grain, .122, .00072, 'Open grain')
    return s.finish()


def _gallery(sc, q, z, level):
    # The school's renovation photographs show oak screening beside the
    # scarlet stair. The existing gallery wall runs from -3.5965 to 2.7985.
    q.basis((0., 0., z), (1., 0.))
    q.box('slot', 10.704, -.399, 1.962, .025, 6.304, 3.626)
    for i in range(86):
        q.box('oak', 10.732, -.399+(i-42.5)*.073, 1.96, .042, .056, 3.60)
    # Separate stamped rim and recessed diffuser in the soffit. Two of
    # the downlights graze the ribs of the wall across the atrium.
    for x, y in ((12.13, -2.312), (12.13, .212), (11.68, -11.72),
                 (14.01, -11.72), (16.97, -11.72)):
        for mat, r, bottom, top in (('cap', .081, 3.778, 3.794),
                                    ('slot', .067, 3.772, 3.781),
                                    ('lamp', .047, 3.769, 3.775)):
            q.sweep(mat, y, r, ((x, bottom, pi/2), (x, top, pi/2)))
        if x == 12.13 and level in (1, 2):
            data = bpy.data.lights.new('I06 • 洗墙灯', 'SPOT')
            data.color = (1., .779, .55)
            data.energy = 11.6
            data.spot_size, data.spot_blend = radians(68), .763
            data.shadow_soft_size = .049
            lamp = bpy.data.objects.new(data.name, data)
            sc.collection.objects.link(lamp)
            lamp.location = _world(FOUR, (x, y, z+3.707))
            aim = _world(FOUR, (10.739, y, z+1.636))
            lamp.rotation_euler = (aim-lamp.location).to_track_quat('-Z', 'Y').to_euler()


def _atrium(sc):
    _soft_edges(sc)
    _courtyard(sc)
    q = Parts({'cap': fitting('Satin bronze clips', '80664a', 'b19671', .313, .677),
               'slot': fitting('Inset light channel', '3f302b', '604740', .37, .436),
               'oak': _oak(), 'lamp': bpy.data.materials['light'],
               'plate': fitting('Level plate', '423735', '61483d', .387, .496)})
    letters = fitting('Porcelain numeral', 'c0b49d', 'fff4dd', .418, .057)
    for level in (1, 2, 3):
        z = .591 + 3.984 * level
        _gallery(sc, q, z, level)
        # Two clamps at each end of a rail pane. The runs and clearances
        # follow guardrail() in education.py, including its 34 mm joint.
        for x, y, axis, length in (
                (14.111, -6.033, (0., 1.), 8.341),
                (20.417, -6.033, (0., 1.), 8.341),
                (17.313, -10.323, (1., 0.), 6.267),
                (17.313, -1.843, (1., 0.), 6.267)):
            q.basis((x, y, z), axis)
            n = round(length / 1.49)
            for i in range(n):
                for side in (-1, 1):
                    u = length * ((i+.5+side*.5)/n - .5) - side*.043
                    for h in (.225, .846):
                        q.box('cap', u, 0., h, .061, .035, .044)
        q.basis((0., 0., z), (1., 0.))
        q.box('slot', 14.23, -6.084, -.155, .021, 8.301, .019)
        q.box('plate', 14.241, -10.375, 1.668, .024, .239, .296)
        data = bpy.data.curves.new('Level', type='FONT')
        data.body, data.size = str(level+1), .259
        data.align_x, data.align_y = 'CENTER', 'CENTER'
        data.extrude, data.resolution_u = .002, 4
        data.materials.append(letters)
        num = bpy.data.objects.new('I06 • 层号 ' + str(level+1), data)
        sc.collection.objects.link(num)
        num.location = _world(FOUR, (14.253, -10.375, z+1.668))
        num.rotation_euler = (pi/2, 0., FOUR[1]+pi/2)
        # Recess the existing luminous strip into an aluminium extrusion.
        theta = -np.arctan2(2.043, 3.586)
        c, s = cos(theta), sin(theta)
        q.origin = np.array((13.819, -7.97, z+2.5955))
        q.axes = np.array(((1., 0., 0.), (0., c, s), (0., -s, c)))
        q.box('slot', 0., 0., 0., .058, 4.151, .084)
        for end in (-2.068, 2.068):
            q.box('cap', .01, end, 0., .082, .045, .087)
    q.link(sc, 'I06 • 玻璃夹与红梯灯槽', *FOUR)


def _chalk(sc):
    """A few chalk strokes in the revealed strips beside the lowered screen."""
    q = Parts({'chalk': bpy.data.materials['chalkdust']})
    rng = np.random.default_rng(6103)

    def stroke(x, z, path, width=.007):
        pts = np.array(path) + (x, z)
        pts += rng.uniform(-.0018, .0018, pts.shape)
        for a, b in zip(pts, pts[1:]):
            dx, dz = b-a
            side = np.array((-dz, dx)) * (.5*width / np.hypot(dx, dz))
            q.face('chalk', [q.vertex(np.array((u, .1363, h)))
                             for u, h in (a-side, b-side, b+side, a+side)])

    glyphs = {
        'z': [[(.007,.077), (.063,.078), (.005,.006), (.07,.009)]],
        'x': [[(.004,.082), (.027,.049), (.061,.003)], [(.06,.079), (.036,.04), (.002,0.)]],
        'y': [[(.012,.082), (.004,.018), (.026,.008), (.052,.038), (.068,.077),
               (.047,-.024), (.021,-.049), (.001,-.042)]],
        'b': [[(.013,.114), (.003,.01), (.028,.07), (.051,.075), (.063,.046),
               (.044,.014), (.023,.008), (.008,.016)]],
        '=': [[(0.,.033), (.065,.034)], [(.002,.061), (.066,.061)]]}
    for row, expression in enumerate(('z=xy', 'y=b', 'z=bx')):
        for j, letter in enumerate(expression):
            for segment in glyphs[letter]:
                stroke(-2.314+j*.122, .289-row*.207+.004*j, segment)
    # Opposite normal sections of the saddle, z = +/- x^2.
    for dz in (-1., 1.):
        stroke(2.034, -.024, [(t*.249, .25*dz*t*t) for t in np.linspace(-1., 1., 21)])
    stroke(2.034, -.024, [(-.274, 0.), (.281, 0.)], .0048)
    stroke(2.034, -.024, [(0., -.284), (0., .294)], .0048)
    q.link(sc, 'I07 • 板书与截线', *SIX)


def _mounts(sc):
    # The projected screen is 182 mm forward of the original head box.
    # A drop cassette bridges that space while the masking edge stays clear
    # of the projected title. Its bottom weight is part of the base model.
    q = Parts({'case': fitting('Roller housing', 'afada3', 'd3d1c5', .426, .29),
               'trim': fitting('Graphite trim', '332f2d', '514d47', .376, .33),
               'arm': fitting('Speaker brackets', '3d4142', '595959', .376, .573)})
    q.box('case', 0., .103, .97, 3.452, .204, .104)
    q.box('trim', 0., .005, .924, 3.314, .024, .014)
    for sign in (-1, 1):
        q.box('trim', 1.724*sign, .102, .972, .036, .213, .109)
        q.box('case', 2.03*sign, .357, .981, .105, .043, .186)
        # The speakers flank the wall. Support each from its inside edge,
        # leaving the window glass and classroom clock unobstructed.
        q.box('arm', 2.589*sign, .36, .922, .114, .043, .214)
        q.box('arm', 2.686*sign, .323, .924, .249, .059, .054)
        for z in (.82, 1.0103):
            rings = []
            for y, radius in ((.109, .085), (.088, .085), (.080, .079),
                              (.080, .073), (.092, .069), (.109, .069)):
                rings.append([q.vertex(np.array((sign*2.82775 + radius*cos(a),
                                                y, z + radius*sin(a))))
                              for a in np.arange(24)*pi/12.])
            for i, row in enumerate(rings):
                prev = rings[i-1]
                for j in range(len(row)):
                    q.face('trim', [prev[j-1], prev[j], row[j], row[j-1]])
    q.link(sc, 'I07 • 幕筒与音箱托架', *SIX)


def _ruling(sc, spec):
    # Trace one actual straight ruling on the 17 x 17 projected grid.
    # These are the classroom page's original surface-to-screen coordinates.
    def project(x):
        y = 3./8
        return np.array((.631+.323*x+.231*y, -.147+.069*x-.119*y+.163*x*y))*1.168
    a, b = project(-1.), project(1.)
    d = b-a
    length = np.linalg.norm(d)
    mat = bpy.data.materials.new('I07 • 课件批注')
    mat.use_nodes = True
    tree = mat.node_tree
    emit = tree.nodes.new('ShaderNodeEmission')
    emit.inputs[0].default_value = (1., .494, .137, 1.)
    emit.inputs[1].default_value = 1.53
    out = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    tree.links.new(emit.outputs[0], out.inputs['Surface'])
    q = Parts({'ink': mat})
    q.face('ink', [q.vertex(np.array((x, 0., z))) for x, z in
                   ((0.,-.005), (length,-.005), (length,.005), (0.,.005))])
    line = q.link(sc, 'I07 • 直母线', _world(SIX, (a[0], -.0104, a[1])))
    line.rotation_euler = (0., -np.arctan2(d[1], d[0]), SIX[1])
    q = Parts({'ink': mat})
    q.face('ink', [q.vertex(np.array((.014*cos(t), 0., .014*sin(t))))
                   for t in np.arange(20)*pi/10.])
    tip = q.link(sc, 'I07 • 课件光标', angle=SIX[1])
    for ob in (line, tip):
        ob.visible_shadow = False
        ob.visible_diffuse = False
    for f in range(-2, spec['count']+2):
        t = min(1., max(0., (f-3.)/36.))
        t = .016 + .984*t*t*(3.-2.*t)
        x, z = a+t*d
        tip.location = _world(SIX, (x, -.0118, z))
        line.scale.x = t
        line.keyframe_insert('scale', index=0, frame=spec['start']+f)
        tip.keyframe_insert('location', frame=spec['start']+f)


def _lecture(sc, spec):
    _reader(sc)
    _mounts(sc)
    _chalk(sc)
    _ruling(sc, spec)
    # Diffuse screen return on the desks, aimed out into the audience.
    _light(sc, SIX, 'I07 • 幕布反光', (0., -.074, -.015), (0., -4.274, -1.032),
           (.471, .769, 1.), 13.6, 3.15, 1.77)


def add(sc, cam, spec):
    key = spec.get('key')
    if key not in ('I06', 'I07') or sc.get('class_in9'):
        return
    _isolate(sc, '第四教学楼' if key == 'I06' else '第六教学楼A区')
    materials = _surfaces(sc, key)
    if key == 'I06':
        _atrium(sc)
    else:
        _lecture(sc, spec)
    sc['class_in9'] = key
    print('CLASS_IN9', key, materials, 'refinished materials', flush=True)
