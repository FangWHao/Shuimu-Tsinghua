"""The October forecourt on Qinghua Road, in Machine's surveyed local metres.

Only the short stretch at the Engineering Building is dressed here.  The live
traffic pass precedes this one.  Its fitted bicycles are donors, never unhidden.
"""
from math import atan, cos, pi, radians
from random import Random

import bmesh
import bpy
from mathutils import Matrix, Vector

from film_chamber8 import Skin
from film_inside import Detail
from motion import curves, loop, plot


O = Vector((-237.7023179221, -134.5252343751, 0.))
A = radians(3.397)
R = Matrix.Rotation(A, 3, 'Z')
PITS = ((-9.68, -4.68), (9.71, -4.62), (-16.88, -4.69))
GRADE = .071
SLOPE = .01584
EDGE = -6.754
X0, X1 = -19.5, 17.4


def _clear(sc):
    """Keep the survey scatter, including its attributes, outside this bay."""
    remove = ('thu_tree_pit', 'guard_green', 'light_old', 'board1', 'bench_wood',
              'study_sunhat', 'groom_sunhat', 'seated05_', 'bike_', 'ebike_')
    total = 0
    tr = R.inverted().to_4x4() @ Matrix.Translation(-O)
    for ob in sc.objects:
        if (ob.type != 'MESH' or 'instance_count' not in ob or
                not ob.get('asset', '').startswith(remove)):
            continue
        mat = tr @ ob.matrix_world
        ids = []
        for v in ob.data.vertices:
            q = mat @ v.co
            if X0 < q.x < X1 and -6.45 < q.y < 0:
                ids.append(v.index)
        if not ids:
            continue
        total += len(ids)
        if len(ids) == len(ob.data.vertices):
            ob.hide_render = ob.hide_viewport = True
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        mesh = bmesh.new()
        mesh.from_mesh(ob.data)
        mesh.verts.ensure_lookup_table()
        bmesh.ops.delete(mesh, geom=[mesh.verts[i] for i in ids], context='VERTS')
        mesh.to_mesh(ob.data)
        mesh.free()
        ob.data.update()
        ob['instance_count'] = len(ob.data.vertices)
    # Two old plinths are baked into a larger parking slab, separate from
    # the lamp and bench scatter. Recess only their exposed upper vertices.
    paving = sc.objects['停放区划线、硬化与灯座']
    if paving.data.users > 1:
        paving.data = paving.data.copy()
    mat = tr @ paving.matrix_world
    inv = mat.inverted()
    for v in paving.data.vertices:
        q = mat @ v.co
        if (q.z > .0694 and
                ((abs(q.x+4.09) < .25 and abs(q.y+5.16) < .25) or
                 (abs(q.x-14.125) < 1.05 and abs(q.y+4.737) < .42))):
            q.z = .066
            v.co = inv @ q
    paving.data.update()
    return total


def _stone(name, color, kind):
    mat = bpy.data.materials.new('M01 • ' + name)
    mat.use_nodes = True
    s = Skin(mat)
    n, b, m = s.noise, s.band, s.math
    lot = s.p.node.outputs['Random Per Island']
    aggregate = n(s.p, 164., 2.13, 'Coarse grains', .17)
    wash = n(s.p, 2.75, 3.34, 'Uneven drying between joints', .231)
    body = s.mult(color, b(lot, 0., 1., .861, 1.103))
    body = s.mult(body, b(aggregate, .24, .764, .63, 1.319))
    body = s.mult(body, b(wash, .26, .723, .766, 1.136))
    rough = b(aggregate, .182, .757, .823, .584)
    if kind == 'walk':
        co = s.N('TexCoord', 0, 0, 'Door centre').outputs['Object']
        x, y, z = s.split(co)
        through = b(m('ABSOLUTE', x), 1.27, 3.74, 1., 0.)
        use = n(s.vec('MULTIPLY', co, (1.38, .489, 1.)), 1., 3., 'Paths to the stair', .39)
        swept = m('MULTIPLY', through, b(use, .23, .717, .24, 1.))
        body = s.mult(body, (1.116, 1.121, 1.116), swept)
        rough = m('MULTIPLY_ADD', swept, -.156, rough)
    elif kind == 'rim':
        z = s.split(s.p)[2]
        soil = m('MULTIPLY', b(z, .084, .158, 1., 0.), b(wash, .29, .72, .75, .08))
        body = s.mult(body, (.47, .429, .41), soil)
    s.set('Base Color', body)
    s.set('Roughness', rough)
    s.micro(aggregate, .00338, .316)
    s.arrange()
    return mat.name


def _edge_wear(sc):
    # The existing coarse asphalt and surveyed road paint stay in place.
    # A discontinuous band of fines collects at the north edge of the road.
    road = sc.objects['主路系统']
    slot = next(a for a in road.material_slots if 'bitumen' in a.material.name
                or a.material.name == 'asphalt')
    mat = slot.material.copy()
    mat.name = 'M01 • 清华路 • north gutter'
    slot.link = 'OBJECT'
    slot.material = mat
    s = Skin(mat)
    m, b, n = s.math, s.band, s.noise
    local = s.vec('SUBTRACT', s.p, tuple(O))
    x, y, _ = s.split(local)
    along = m('MULTIPLY_ADD', y, R[1][0], m('MULTIPLY', x, R[0][0]))
    across = m('MULTIPLY_ADD', y, R[1][1], m('MULTIPLY', x, R[0][1]))
    edge = m('SUBTRACT', m('MULTIPLY_ADD', along, SLOPE, EDGE), across)
    patch = b(m('ABSOLUTE', along), 15.5, 17.4, 1., 0.)
    fine = n(s.p, 6.541, 3.52, 'Washed-out fines', .267)
    loose = b(n(s.p, .634, 2.36, 'Patches of silt'), .278, .684, .13, .729)
    zone = m('MULTIPLY', b(edge, .153, .719, 1., 0.), b(edge, -.1, .05))
    grime = m('MULTIPLY', m('MULTIPLY', zone, patch),
              m('MULTIPLY', loose, b(fine, .29, .707, .3, 1.)))
    col = s.mult(s.upstream(s.bs, 'Base Color'), (.594, .497, .431), grime)
    # Wheel polish follows the measured longitudinal slope, with no hard stripes.
    track = b(m('ABSOLUTE', m('SUBTRACT', edge, 1.349)), .12, .988, 1., 0.)
    patina = m('MULTIPLY', m('MULTIPLY', track, patch), loose)
    s.set('Base Color', s.mult(col, (.88, .873, .86), patina))
    s.set('Roughness', m('MULTIPLY_ADD', patina, -.102, s.upstream(s.bs, 'Roughness')))
    s.arrange()


def _piece(d, material, top, floor=.039):
    """Vertical-sided cut stone with four counter-clockwise top corners."""
    i = len(d.vertices)
    d.vertices.extend((x, y, floor) for x, y, z in top)
    d.vertices.extend(top)
    d.face(material, [i+3, i+2, i+1, i])
    d.face(material, [i+4, i+5, i+6, i+7])
    for a in range(4):
        j, k = i+a, i+(a+1) % 4
        d.face(material, [j, k, k+4, j+4])


def _forecourt(sc):
    block = _stone('步道透水砖', 'a59c90', 'walk')
    joint = _stone('填砂', '766e65', 'bed')
    kerb = _stone('侧石', 'b7b0a4', 'rim')
    loam = _stone('银杏穴', '544538', 'bed')
    rng = Random(1933149)
    walk = Detail('M01 · 铺砖与步道', O, A)
    bed = Detail('M01 · 垫砂', O, A)
    rim = Detail('M01 · 树池与缓坡侧石', O, A)
    y0 = -5.85
    bed.box(joint, ((X0+X1)*.5, y0*.5, .04972), (X1-X0, -y0, .04))

    # Centre the running bond on the stair axis. Stop cut pavers just under
    # the tree surrounds so that no bright triangles survive in the soil.
    count = 0
    for j in range(39):
        y = y0 + .15*j
        for i in range(-66, 59):
            x = .3*i + .15*(j % 2)
            l, r = max(x, X0), min(x+.3, X1)
            if r-l < .04:
                continue
            if any(px-1.155 < l and r < px+1.155 and py-.849 < y and y+.15 < py+.849
                   for px, py in PITS):
                continue
            gap = rng.uniform(.00258, .00383)
            h = GRADE + rng.uniform(-.00018, .00013)
            walk.box(block, ((l+r)*.5, y+.075, h-.011),
                     (r-l-gap, .15-gap, .022))
            count += 1

    # Front edge of the old asphalt lies slightly oblique to the building.
    # The outside course is cut to fit it. The entrance has a low crossing.
    def lip(x):
        return .094 + .061*max(0., min(1., (abs(x)-3.3)/1.8))

    def pt(x, t, dz=0.):
        return (x, y0+t*(EDGE+SLOPE*x+.176-y0),
                GRADE+t*(lip(x)-GRADE)+dz)

    def front(x, back, dz=0.):
        return (x, EDGE+SLOPE*x+back, lip(x)+dz)

    for i in range(41):
        a, b = X0+i*.9, X0+(i+1)*.9
        _piece(bed, joint, [front(a, -.02, -.003), front(b, -.02, -.003),
                            front(b, .176, -.003), front(a, .176, -.003)])
        a += .0025
        b -= .0025
        _piece(rim, kerb, [front(a, -.021), front(b, -.021),
                           front(b, .174), front(a, .174)])
    for i in range(123):
        left, right = X0+i*.3, X0+(i+1)*.3
        a, b = left+.00156, right-.00156
        for j in range(4):
            # Split the bed on the same grid as the stones. A single slab
            # would bridge the change in grade at either end of the ramp.
            t, u = j*.25, (j+1)*.25
            _piece(bed, joint, [pt(left, u, -.0015), pt(right, u, -.0015),
                                pt(right, t, -.0015), pt(left, t, -.0015)])
            t, u = j*.25+.002, (j+1)*.25-.002
            _piece(walk, block, [pt(a, u), pt(b, u), pt(b, t), pt(a, t)])
    for x, y in PITS:
        bed.box(loam, (x, y, .072), (2.123, 1.504, .024))
        for sign in (-1, 1):
            for i in range(3):
                rim.box(kerb, (x+(i-1)*2.38/3, y+sign*.8125, .112),
                        (2.38/3-.0039, .135, .1))
            for i in (-1, 1):
                rim.box(kerb, (x+sign*1.1225, y+i*.3725, .112),
                        (.135, .741, .1))
    bed.finish(sc)
    walk.finish(sc, .00086).modifiers[-1].segments = 1
    rim.finish(sc, .0043).modifiers[-1].segments = 2
    return count+492


def _parking(sc):
    # Relative scale and colours follow the cluster at left of the open
    # door in front.png. Keep the opposite wall and all the steps free.
    dark = {'paint_547c71': 'paint_23272b', 'paint_e1d4b2': 'paint_353436'}
    silver = {'paint_ae352b': 'paint_e6eaeb', 'paint_b44136': 'paint_bed4df'}
    steel = {'paint_ae352b': 'paint_23272b', 'paint_b44136': 'paint_353436'}
    mint = {'paint_4596cc': 'paint_20ae96', 'paint_198dd0': 'paint_12a78f'}
    bikes = (
        ('bike_city', -9.18, -1.24, -24., dark),
        ('bike_shared3', -7.53, -1.43, -16., {}),
        ('bike_ride', -6.596, -1.397, -37., steel),
        ('bike_ride', -5.966, -1.638, -28., silver),
        ('bike_shared2', -4.62, -1.548, -7., mint),
    )
    for i, (key, x, y, yaw, colors) in enumerate(bikes):
        src = next(a for a in bpy.data.objects if a.get('asset') == key
                   and a.type == 'MESH' and 'instance_count' not in a)
        ob = bpy.data.objects.new('M01 · 倚车 %d' % (i+1), src.data)
        sc.collection.objects.link(ob)
        for slot in ob.material_slots:
            if slot.material.name in colors:
                target = colors[slot.material.name]
                slot.link = 'OBJECT'
                slot.material = bpy.data.materials[target]
        ob.location = O + R @ Vector((x, y, GRADE-.00055))
        ob.rotation_euler.z = A + pi + radians(yaw)


def _rider(sc, cam, spec, col, tag, donor, beat, lane, factor, phase):
    """One clock drives the road distance, tyres, cranks, shoes and clothing."""
    source = sc.objects[donor + ' • 单车 · 清华路']
    sign = 1 if factor > 0 else -1
    speed = abs(factor)
    start = spec['start']
    offsets = (-3, spec['count']+3)
    keys = [start+k for k in offsets]

    # Keep the stereo pass-by cue at its nominated frame through lens edits.
    sc.frame_set(start+beat)
    c = R.inverted() @ (cam.matrix_world.translation - O)
    d = R.inverted() @ (cam.matrix_world.to_quaternion() @ Vector((0., 0., -1.)))
    cx = c.x + (lane + SLOPE*c.x - c.y) * d.x / (d.y - SLOPE*d.x)
    step = source['m/s'] * factor * cos(atan(SLOPE)) / 24.
    root = bpy.data.objects.new('M01 · 过路 ' + tag, None)
    col.objects.link(root)
    root.empty_display_size = .1
    root.rotation_euler.z = A + atan(SLOPE) - sign*pi/2
    root['beat'] = beat
    root['pace'] = speed
    path = []
    for offset in offsets:
        x = cx + step*(offset-beat)
        path.append(O + R @ Vector((x, lane+SLOPE*x, .0853)))
    plot(root, keys, {('location', i): [pt[i] for pt in path] for i in range(3)})

    def duplicate(src, parent):
        obj = src.copy()
        obj.name = root.name + ' / ' + src.name.rsplit(' | ', 1)[-1]
        obj.parent = parent
        col.objects.link(obj)
        obj.hide_render = obj.hide_viewport = False
        if src.animation_data and src.animation_data.action:
            obj.animation_data_clear()
            curve = next(curves(src))
            assert (curve.data_path, curve.array_index) == ('rotation_euler', 0)
            times = [1.+phase+(k-beat)*speed for k in offsets]
            plot(obj, keys, {('rotation_euler', 0): [curve.evaluate(t) for t in times]})
        if src.data.shape_keys:
            obj.data = src.data.copy()
            key = obj.data.shape_keys
            assert key != src.data.shape_keys and not key.use_relative
            rate = next(curves(src.data.shape_keys))
            key.animation_data_clear()
            for sample in rate.keyframe_points:
                t, v = sample.co
                key.eval_time = v
                key.keyframe_insert('eval_time', frame=start+beat+(t-1.-phase)/speed)
            loop(next(curves(key)))
            obj.cycles.use_deform_motion = True
        obj.cycles.use_motion_blur = True
        obj.cycles.motion_steps = 2
        for sub in src.children:
            duplicate(sub, obj)

    for src in source.children:
        duplicate(src, root)


def add(sc, cam, spec):
    if spec.get('key') != 'M01' or sc.get('street149'):
        return
    removed = _clear(sc)
    _edge_wear(sc)
    pavers = _forecourt(sc)
    _parking(sc)
    col = bpy.data.collections.new('M01 · 过路')
    sc.collection.children.link(col)
    _rider(sc, cam, spec, col, '东行', '001', 10, -14.12, 4.87, 3.8)
    _rider(sc, cam, spec, col, '西行', '007', 24, -8.45, -4.53, 16.1)
    sc.frame_set(spec['start'])
    sc['street149'] = 1
    print('STREET149', removed, 'old points replaced,', pavers,
          'pavers, three trees, five parked bicycles, two riders', flush=True)
