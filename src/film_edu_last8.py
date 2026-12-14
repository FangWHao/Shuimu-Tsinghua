"""Small measured hardware corrections in the assembly for J05, J07 and J08.

Run after film_facade_polish and before film_distance8. Dimensions are metres.
Keep the authored stone, curtains, sheet overlaps and roof drainage maps.
"""
from math import cos, sin, pi, radians, atan2

import bpy
import bmesh
import numpy as np

from film_edu_finish import Parts, fitting, world_vertices


def _subset(mesh, key):
    slots = [i for i, m in enumerate(mesh.materials) if m and m.name.split('.')[0] == key]
    return np.unique([i for p in mesh.polygons if p.material_index in slots for i in p.vertices])


def _plaza(sc):
    o = next(o for o in sc.objects if o.name.startswith('新学堂 | 人字铺装'))
    angle = radians(-86.96608)
    c, s = cos(angle), sin(angle)
    axes = np.array(((c, -s, 0.), (s, c, 0.), (0., 0., 1.)))
    v = (world_vertices(o) - o.location[:]) @ axes
    steel = _subset(o.data, 'steel')
    q = Parts({'foot': fitting('Brushed sockets', '746d60', 'c1beb4', .36, .75),
               'lid': fitting('Folded lamp bronze', '3b3027', '6e6053', .388, .673),
               'hem': fitting('Burnished rim', '604a35', '927658', .295, .756)})

    # These two flights turn a corner. The stock supports were arrayed on the
    # incline rather than on the actual treads. Centre every shoe on stone,
    # retaining the original rail, its slope and the width of the passage.
    legs = 0
    for turn, runs, spans in (
            (False, (-91.531, -82.965), (-11.872, -1.733, 11.065, 21.855, 34.377)),
            (True, (48.634, 40.051), (-75.110, -63.125, -51.163, -39.463))):
        axis = np.array((-1., 0.) if turn else (0., 1.))
        for half, run in enumerate(runs):
            base = -.076 + half * 1.5575
            for span in spans:
                start = np.array((run, span) if turn else (span, run))
                for i, (tread, adjust) in enumerate(((1, .035), (4, .107), (6, -.097), (9, 0.))):
                    distance = .093 + 1.682 * i
                    xy = start + axis * distance
                    leg = steel[np.linalg.norm(v[steel, :2] - xy, axis=1) < .041]
                    if len(leg) != 18:
                        continue
                    floor = base + tread * 3.115 / 18
                    if half == 1 and i == 3:
                        floor += .004  # upper landing finish
                    top = base + .98 + (distance + adjust + .187) * 1.5395 / 5.456
                    v[leg, :2] += axis * adjust
                    v[leg, 2] = np.where(v[leg, 2] > floor + .45, top - .012, floor - .006)
                    x, y = xy + axis * adjust
                    q.sweep('foot', y, .091, ((x, floor-.004, pi/2), (x, floor+.021, pi/2)))
                    q.sweep('foot', y, .055, ((x, floor+.016, pi/2), (x, floor+.073, pi/2)))
                    legs += 1
    # Preserve the previous interludes' UV and corner attributes. Only the
    # vertices of the vertical steel supports move in this in-memory copy.
    copied = o.data.copy()
    local = v @ axes.T
    for i in steel:
        copied.vertices[int(i)].co = local[i]
    copied.update()
    o.data = copied

    # The original opal glass projected through the flat top by 15 mm. A
    # folded lid sits on the four existing frame rails, with a turned edge.
    lanterns = v[_subset(o.data, 'terracotta')].reshape(-1, 8, 3).mean(axis=1)
    for x, y, z in lanterns:
        q.basis((x, y, z - 3.036), (1., 0.))
        q.box('hem', 0., 0., 7.366, 1.453, 1.453, .035)
        lower, upper = [[q.vertex(np.array((a*r, b*r, h)))
                         for a, b in ((-1,-1), (1,-1), (1,1), (-1,1))]
                        for r, h in ((.754, 7.378), (.481, 7.462))]
        q.face('lid', lower[::-1])
        q.face('lid', upper)
        for i in range(4):
            q.face('lid', [lower[i-1], lower[i], upper[i], upper[i-1]])
    q.link(sc, 'J05 • 踏步柱脚与方灯折边顶盖', tuple(o.location), angle)
    return {'feet': legs, 'caps': len(lanterns)}


def _hinge(sc, q, proto, pos, yaw, scale, degrees):
    """Replace a single cassette, moving just its upper centre lite."""
    w, _, h = scale
    sash = [i for f in proto.data.polygons
            if proto.data.materials[f.material_index].name.startswith('stockpane')
            and abs(f.center.x) < .01 and f.center.z > .268 for i in f.vertices]
    if len(sash) != 4:
        return False
    mesh = proto.data.copy()
    win = bpy.data.objects.new('J07 • 印刷厂上悬窗', mesh)
    win.location = pos
    win.rotation_euler.z = yaw
    win.scale = scale
    sc.collection.objects.link(win)
    angle = radians(degrees)
    c, s = cos(angle), sin(angle)
    width, drop = .484 * w, .204 * h
    pivot = .493 * h
    for i in sash:
        p = mesh.vertices[int(i)].co
        t = drop if p.z < .4 else 0.
        p.x *= .484 / .516
        p.y = -.143 - t*s
        p.z = (pivot - t*c) / h
    mesh.update()
    # The hinge lugs bind to the steel head. The stiles and bottom rail
    # rotate with the glass, leaving an actual opening over the transom.
    q.basis(pos, (cos(yaw), sin(yaw)))
    for sign in (-1, 1):
        q.box('rim', sign * .39 * width, -.135, pivot + .016, .099, .078, .044)
    q.origin += np.array((0., -.143, pivot)) @ q.axes
    q.axes = np.array(((1., 0., 0.), (0., c, -s), (0., s, c))) @ q.axes
    for sign in (-1, 1):
        q.box('rim', sign * width/2, 0., -drop/2, .036, .058, drop + .026)
    for z in (0., -drop):
        q.box('rim', 0., 0., z, width + .003, .057, .033)
    return True


def _north(sc):
    # Existing façade point transforms pick the exact modules. Leave every
    # other instance and the shared prototypes alone, including distant wings.
    stops = {(565, 20): 24, (568, 15): 18, (576, 20): 16,
             (587, 15): 27, (590, 20): 22, (598, 15): 15}
    q = Parts({'rim': fitting('Anodised window', '6e726d', 'a9a9a2', .336, .691)})
    opened = 0
    for ob in list(sc.objects):
        if ob.type != 'MESH' or not ob.name.startswith('modern') or ob.hide_render:
            continue
        cloud = ob.data
        if cloud.edges or 'rot' not in cloud.attributes or 'size' not in cloud.attributes:
            continue
        proto = bpy.data.objects.get('原型 | ' + ob.name.split()[0])
        if not proto:
            continue
        moved = []
        for i, p in enumerate(world_vertices(ob)):
            angle = stops.get((round(p[0]), round(p[2])))
            if not angle or not 395.3 < p[1] < 396.5:
                continue
            scale = cloud.attributes['size'].data[i].vector[:]
            yaw = cloud.attributes['rot'].data[i].vector.z
            if _hinge(sc, q, proto, p, yaw, scale, angle):
                moved.append(i)
        if moved:
            points = bmesh.new()
            points.from_mesh(cloud)
            points.verts.ensure_lookup_table()
            bmesh.ops.delete(points, geom=[points.verts[i] for i in moved], context='VERTS')
            ob.data = cloud.copy()
            points.to_mesh(ob.data)
            points.free()
            ob.data.update()
            opened += len(moved)
    q.link(sc, 'J07 • 活扇边框与铰座')

    # The foreground warehouse already has mapped ponding and 1.075 m laps.
    # Complete just the bare inside corner where the felt should turn up.
    q = Parts({'cove': fitting('Mineral upstand', '373432', '65635d', .78, .026),
               'cap': fitting('Counterflashing', '736f67', 'a6a29b', .426, .639)})
    corner = np.array((560.0218, 380.2753))
    for end in ((535.3168, 379.1428), (563.6712, 301.8282)):
        dist = np.linalg.norm(end - corner)
        u = (end - corner) / dist
        side = 1 if u[0] < 0. else -1
        q.basis((*corner, 20.947), u)
        # Miter both leaves at their shared return. Stop before the fourth
        # façade, which stays well outside this camera's field of view.
        section = ((-.006,-.005), (.248,-.005), (.234,.026), (.042,.193),
                   (.033,.247), (-.006,.247))
        if side < 0:
            section = section[::-1]
        rings = [[q.vertex(np.array((x(y), y*side, z))) for y, z in section]
                 for x in (lambda y: y+.002, lambda y: min(dist-.09, 23.9))]
        q.face('cove', rings[0][::-1])
        q.face('cove', rings[1])
        for i in range(len(section)):
            q.face('cove', [rings[0][i-1], rings[0][i], rings[1][i], rings[1][i-1]])
        q.box('cap', 11.983, .022*side, .247, 23.828, .061, .057)
    q.link(sc, 'J07 • 屋面收口与泛水压条')
    return {'hinged': opened, 'returns': 2}


def _museum(sc):
    # All 24 steel head plates ended up buried above the underside at 14.955.
    # Lower the plate, and keep the filler inside the brushed stone drum rim.
    pier = bpy.data.objects['原型 | 艺博门廊包石柱']
    mesh = pier.data.copy()
    for i in _subset(mesh, 'steel'):
        v = mesh.vertices[int(i)].co
        if v.z > 15.:
            v.z -= .235
    for i in _subset(mesh, 'joint'):
        v = mesh.vertices[int(i)].co
        if v.z > 12.36:
            v.z = 12.346
    mesh.update()
    pier.data = mesh

    east = next(o for o in sc.objects if o.name.startswith('艺术博物馆 | 南北翼'))
    q = Parts({'hem': fitting('Sandstone coping', '897c69', 'b9a896', .414, .534),
               'rim': fitting('Lobby pressure plate', '756858', 'b8ae99', .378, .647)})
    # Folded cover and drip over the end walls and their returns into the
    # central slot. Keep the relief lettering and the stone courses exposed.
    for lo, hi, side in ((-29.213, -2.039, -1), (6.729, 29.173, 1)):
        mid = (lo+hi)/2
        q.box('hem', 77.333, mid, 25.188, .512, hi-lo+.077, .056)
        q.box('hem', 77.579, mid, 25.134, .018, hi-lo+.084, .071)
        line = hi if side < 0 else lo
        q.box('hem', 54.42, line+side*.237, 25.185, 45.306, .557, .056)
        q.box('hem', 54.42, line-side*.031, 25.132, 45.302, .019, .071)
    for j in range(-3, 4):
        q.box('rim', 31.845, j * 16.471/8, 9.745, .071, .062, 10.935)
    q.box('rim', 32.056, 0., 4.342, .047, 8.932, .122)
    q.link(sc, 'J08 • 檐口滴边与门厅玻璃压盖', tuple(east.location), atan2(.030934, .9995215))
    return {'pier_caps': 24, 'drips': 4, 'glazing_bars': 8}


def add(sc, cam, spec):
    key = spec.get('key')
    fn = {'J05': _plaza, 'J07': _north, 'J08': _museum}.get(key)
    if fn is None or sc.get('edu_last8'):
        return
    changes = fn(sc)
    sc['edu_last8'] = key
    print('EDU_LAST8', key, changes, flush=True)
