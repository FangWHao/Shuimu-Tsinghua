"""Teaching sequence, pass two, for the 146 s cut.

Run after film_edu_finish and before film_distance8. Everything is made on
the loaded shot. The catalogue, scene lighting and camera are left intact.
"""
from math import cos, sin, pi, radians, atan
from random import Random

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

from film_edu_finish import Parts, Skin, fitting, world_vertices, corner_layer, roof_rays


class Joinery(Parts):
    """Closed sections in the current local frame, plus pitched flat stock."""
    def loft(self, tag, rings):
        old = None
        for pts in rings:
            loop = [self.vertex(np.asarray(p)) for p in pts]
            if old is not None:
                for j in range(len(loop)):
                    self.face(tag, [old[j-1], old[j], loop[j], loop[j-1]])
            else:
                self.face(tag, loop[::-1])
            old = loop
        self.face(tag, old)

    def lathe(self, tag, x, y, zr, n=16):
        self.loft(tag, [[(x+r*cos(2*pi*i/n), y+r*sin(2*pi*i/n), z)
                        for i in range(n)] for z, r in zr])

    def slat(self, tag, x, y, z, w, d, h, angle):
        c, s = cos(angle), sin(angle)
        axes, org = self.axes, self.origin
        self.origin = org + np.array((x, y, z)) @ axes
        self.axes = np.array(((1., 0., 0.), (0., c, s), (0., -s, c))) @ axes
        self.box(tag, 0., 0., 0., w, d, h)
        self.axes, self.origin = axes, org


def _mat(name, lo, hi, r, m=0.):
    return fitting('146 · ' + name, lo, hi, r, m)


def _hardware():
    return {
        'gasket': _mat('密封胶条', '202227', '2f3031', .68),
        'bronze': _mat('氧化铜', '433934', '6e6154', .32, .66),
        'zinc': _mat('咬合板', '837d72', 'b0aca2', .391, .57),
        'edge': _mat('合金边框', '51585a', '666965', .381, .63),
    }


_YAW = radians(183.75)


def _local(ob, pivot):
    return (world_vertices(ob)-np.asarray(pivot)) @ np.asarray(Matrix.Rotation(_YAW, 3, 'Z'))


def _plaza(sc, work, pivot):
    """Correct the clash between two independently surveyed pavement meshes.

    The last course extended 0.39 m *past* the cycle track centre, burying
    both tyres by 106 mm. Pull only its free edge and inlay back onto the
    existing kerb. The underlying asphalt is continuous here, at z = -.055.
    """
    square = next(o for o in sc.objects if o.name.startswith('李文正馆 | 北门方格广场'))
    p = _local(square, pivot)
    sel = np.flatnonzero((p[:, 1] < -22.93) & (np.abs(p[:, 0]) < 9.4))
    if len(sel) == 0 or abs(p[sel, 1].min()+23.163) > .003:
        return
    turn = Matrix.Rotation(_YAW, 3, 'Z')
    step = square.matrix_world.inverted().to_3x3() @ (turn @ Vector((0., .915, 0.)))
    square.data = square.data.copy()
    for i in sel:
        square.data.vertices[int(i)].co += step
    square.data.update()
    # Chamfered edge units, bed and very narrow open joints.
    work.box('joint', .065, -22.303, -.012, 18.646, .114, .118)
    width = (9.391 + 9.261)/19
    for i in range(19):
        x = -9.261 + (i+.5)*width
        profile = [(-22.372, -.061), (-22.372, .034),
                   (-22.357, .051), (-22.245, .051), (-22.245, -.061)]
        work.loft('basalt', [[(s, y, z) for y, z in profile[::-1]]
                             for s in (x-.5*width+.004, x+.5*width-.004)])

    # The tower's old poster case straddles the high square and a low grass
    # verge. Cast a real footing under the far leg. Re-seat the other foot,
    # the A-frame and the reader with the latter's matching hair and jacket.
    work.box('basalt', 10.0384, -17.322, -.047, .413, .503, .194)
    work.box('basalt', 5.6556, -17.322, .042, .413, .503, .016)
    pos = {
        '校园展栏 • 清华园讲堂': (7.847, -17.322, .0495),
        '折展架 • 书展': (-3.153, -18.628, .049),
        'study_jacket': (-4.5632, -20.0236, .0492),
        'jacket': (-4.5632, -20.0236, .0492),
    }
    # The background scatter had three isolated shrubs and long grass
    # sprouting through the red paving. Set the shrubs into a single trough
    # to the side of the entry axis, keeping the circulation route open.
    x, y = -3.923, -7.848
    work.box('gasket', x, y, .093, .731, 1.921, .092)
    work.box('basalt', x, y, .232, .799, 2.039, .224)
    work.box('soil', x, y, .345, .722, 1.965, .032)
    for s in (-1., 1.):
        work.box('bronze', x+s*.382, y, .357, .041, 2.044, .081)
        work.box('bronze', x, y+s*1.002, .357, .731, .041, .081)
    moved = planted = thinned = 0
    for o in list(sc.objects):
        if o.type != 'MESH' or o.hide_render or o.data.edges:
            continue
        name = o.name.rsplit(' × ', 1)[0]
        garden = name.startswith(('自然野草', '枯黄草丛', '阔叶麦冬与蕨', '小叶女贞'))
        if not garden and name not in pos:
            continue
        coords = _local(o, pivot)
        inv = o.matrix_world.inverted()
        if garden:
            inside = ((coords[:, 0] > -9.27) & (coords[:, 0] < 9.4) &
                    (coords[:, 1] > -22.26) & (coords[:, 1] < -.033) & (coords[:, 2] < 0.))
        else:
            inside = np.linalg.norm(coords[:, :2]-pos[name][:2], axis=1) < .02
        picks = np.flatnonzero(inside)
        if not len(picks):
            continue
        mesh = o.data.copy()
        if garden and not name.startswith('小叶女贞'):
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[int(i)] for i in picks], context='VERTS')
            bm.to_mesh(mesh)
            bm.free()
            thinned += len(picks)
        else:
            for i in picks:
                if garden:
                    q = (x, y+(planted-1)*.644, .344)
                    planted += 1
                else:
                    q = (*coords[i, :2], pos[name][2])
                    moved += 1
                mesh.vertices[int(i)].co = inv @ (pivot+turn @ Vector(q))
        mesh.update()
        o.data = mesh
    return len(sel), moved, planted, thinned


def _leaf_litter(sc, pivot):
    """Use the stage's modelled foliage and colours, including the stems."""
    rng = Random(20841)
    leaves = [bpy.data.objects.get('原型 | 落叶 · '+k+'1') for k in ('银杏', '悬铃木', '槐叶')]
    if not all(leaves):
        return 0
    q = Joinery({m.name: m for o in leaves for m in o.data.materials})
    count = 0
    def drop(x, y, z, k, r):
        nonlocal count
        a = rng.random() * 2*pi
        q.basis((x, y, z-.00113*r), (cos(a), sin(a)))
        mesh = leaves[k].data
        v = [q.vertex(np.array(u.co)*r) for u in mesh.vertices]
        for f in mesh.polygons:
            q.face(mesh.materials[f.material_index].name, [v[i] for i in f.vertices])
        count += 1
    for cx, cy, sx, sy, n in ((-5.8,-11.4,1.34,.66,8),(-2.58,-7.47,.346,.57,9),
                             (5.44,-16.85,.59,.92,15),(6.97,-17.21,.776,.61,8),
                             (3.9,-21.68,1.543,.19,14),(-.1,-19.47,1.918,.839,6),
                             (-.14,-11.3,2.31,1.41,9),(-4.26,-16.82,1.59,1.756,6)):
        for i in range(n):
            x, y = rng.gauss(cx,sx), rng.gauss(cy,sy)
            if abs(x)>9.02 or y < -22.16:
                continue
            drop(x, y, .0493, rng.choice((0,0,0,1,2,2)), rng.uniform(.63,1.045))
    for x in (1.3, 2.6, 5.45, 6.57):
        for j in range(rng.randint(3,7)):
            drop(rng.gauss(x,.18),rng.uniform(-22.564,-22.459),-.0548,
                 rng.choice((0,2,2)),rng.uniform(.65,.89))
    q.link(sc,'J04 · 靠路缘与台座的落叶',pivot,_YAW)
    return count


def _rider(sc):
    """Separate two otherwise identical 27-frame pedal cycles.

    Offset the operator, carried items, crank and both reverse-driven pedals
    together. The motion paths, tyre diameters and road speed are unchanged.
    """
    import motion
    bike = next((o for o in sc.objects if o.name == '005 • 单车 · 至善路'), None)
    if bike is None:
        return False
    children = {o.name.split(' | ')[-1]: o for o in bike.children}
    if not {'campus_marine_rides02', 'campus_marine_rides02_items',
            'ride_chain', 'ride3', 'ride3_1', 'ride3_-1'}.issubset(children):
        return False
    crank = children['ride_chain']
    pedals = [o for o in crank.children if 'ride_pedal' in o.name]
    if len(pedals) != 2:
        return False
    targets = [crank, *pedals, children['ride3_1'], children['ride3_-1']]
    for name in ('campus_marine_rides02', 'campus_marine_rides02_items'):
        body = children[name]
        body.data = body.data.copy()
        targets.append(body.data.shape_keys)
    for owner in targets:
        ad = owner.animation_data
        if ad.action.users > 1:
            ad.action = ad.action.copy()
        for curve in motion.curves(owner):
            if curve.data_path not in ('eval_time', 'rotation_euler'):
                continue
            for point in curve.keyframe_points:
                point.co.x -= 8.75
            curve.update()
    # A soft, loaded book bag and metal flask in the leading bicycle's
    # actual wire basket. Base grate z=.697, lip z=.908, inside width .263.
    stock = {'cloth': _mat('书袋帆布', 'b3976f', 'bca587', .77),
             'web': _mat('织带', '544333', '6d513a', .73),
             'cover': _mat('书衣', '643e36', '7a4938', .66),
             'metal': _mat('青瓷杯', '465c56', '61736d', .324, .34),
             'paper': bpy.data.materials['paper'], 'cap': bpy.data.materials['steel']}
    for m in list(stock.values())[:4]:
        # Attach the weave to the bag, so it cannot swim as the bicycle moves.
        tree = m.node_tree
        co = tree.nodes.new('ShaderNodeTexCoord')
        for node in tree.nodes:
            if node.type == 'TEX_NOISE':
                tree.links.new(co.outputs['Object'], node.inputs['Vector'])
                node.inputs['Scale'].default_value = 39.
    q = Joinery(stock)
    loops = []
    for j,(z,w,d) in enumerate(((.6968,.075,.055),(.726,.084,.063),(.793,.082,.071),
                                (.876,.091,.064),(.921,.097,.052),(.937,.096,.055))):
        ring = []
        for i in range(28):
            a = 2*pi*i/28
            u, v = cos(a), sin(a)
            f = lambda t: np.sign(t)*abs(t)**.49
            ring.append((-.041+w*f(u)+.003*sin(3*a+j), .592+d*f(v)+.004*sin(5*a+.63*j),
                         z + j*.0014*sin(2*a+.7)))
        loops.append(ring)
    q.loft('cloth', loops)
    q.box('cover', -.035, .588, .948, .145, .032, .043)
    q.box('paper', -.033, .588, .967, .144, .023, .009)
    for sign in (-1.,1.):
        y = .592+sign*.053
        for x in (-.092,.011):
            q.box('web', x, y, .922, .023, .01, .047)
        profile = [(-.092,.931,pi/2.)]
        for t in np.linspace(pi/2.,-pi/2.,13):
            profile.append((-.0405-.0515*sin(t),.951+.0515*cos(t),t))
        profile.append((.011,.931,-pi/2.))
        q.sweep('web',y,.008,profile)
    q.lathe('metal',.088,.609,[(.697,.032),(.704,.036),(.916,.036),(.93,.031)])
    q.lathe('cap',.088,.609,[(.929,.032),(.946,.032),(.948,.03)])
    bag = q.link(sc, 'J04 · 单车前筐的书袋与随行杯')
    bag.parent = bike
    return True


def _blinds(work):
    """Interior slats in selected rooms. Match the three real mullion grids.

    Avoid the previous pass's opaque roller shades. Larger 58 mm lamellae
    are intentional here. With the camera at 30–36 m they cover 2–3 pixels.
    """
    count = 0
    for start, pitch, depth, settings in (
        (-19.620, 1.2885, .286,
         ((0,4.049,23,29), (1,4.049,24,32), (3,8.333,38,43),
          (1,12.571,19,27), (2,12.571,31,25))),
        (-14.52, 10.403/8, .926,
         ((1,8.333,31,33), (4,8.333,14,51), (0,12.571,39,49), (1,12.571,27,43))),
        (-4.16, 1.664, .984, ((1,12.571,18,37), (2,12.571,22,35))),
        (4.095, 25.789/19, .926, ((2,8.333,29,28), (6,8.333,35,29), (2,12.571,28,46))),
    ):
        for j, top, n, tilt in settings:
            x = start + (j+.5)*pitch
            width = pitch-.098
            # Each cassette runs to the underside of the lintel or slab.
            work.box('edge', x, depth, top-.034, width+.039, .096, .073)
            for side in (-1.,1.):
                px = x + side*width*.373
                work.box('edge', px, depth, top-.093, .039,.075,.058)
                for off in (-.033,.033):
                    work.box('cord', px, depth+off, top-.084-n*.026,
                             .009, .007, n*.052+.044)
            for row in range(n):
                work.slat('linen' if tilt<42 else 'silver', x, depth,
                          top-.119-row*.052, width, .062, .004, radians(-tilt))
            work.box('edge', x, depth, top-.094-n*.052, width+.009,.054,.027)
            count += n
    return count


def _reading_rooms(work):
    """Low shelving, task lights and a few returned books close to the glass.

    The lower two floors have a large double-height opening and stairs on
    the right. Only the tower and left-hand rooms have a floor there.
    """
    rng = Random(11352)
    colours = ('book', 'book', 'paper', 'burnt', 'blue', 'sage', 'linen')
    for x, y, floor, bays in ((-17.575,1.41,.053,3), (-12.263,1.682,4.371,3),
                              (-5.86,1.862,8.651,2), (6.748,1.832,8.651,3)):
        w = .884*bays
        work.box('bronze', x,y,floor+.068,w-.035,.323,.139)
        work.box('wood',x,y+.168,floor+.663,w,.029,1.148)
        for j in range(bays+1):
            work.box('wood',x+.884*j-w/2,y,floor+.664,.034,.363,1.184)
        for row in range(4):
            z = floor+.147+row*.36
            work.box('wood',x,y,z,w+.031,.378,.037)
            if row==3:
                break
            for j in range(bays):
                u = x+.884*j-w/2+.022
                end = u+.836-rng.uniform(.024,.305)
                tag = rng.choice(colours)
                while u+.06 < end:
                    if rng.random()>.43:
                        tag = rng.choice(colours)
                    thick = rng.uniform(.033,.061)
                    height = rng.uniform(.219,.312)
                    work.box(tag, u+thick*.5,y-rng.uniform(.021,.056),z+.018+height*.5,
                             thick-.002,.206,height)
                    u += thick
    # Cables terminate at the ceiling and the pendant body. The central
    # foyer has open air beneath it, so its pendants use the 2-storey height.
    for x, y, ceiling, length, drop in (
            (-17.34,2.521,4.049,2.436,.511), (-17.34,2.521,8.333,2.436,.573),
            (-12.425,2.462,8.333,1.814,.679), (-6.847,2.754,12.571,2.255,.604),
            (-1.693,4.848,8.333,2.577,.967), (1.693,4.848,8.333,2.577,.967),
            (6.674,2.731,12.571,2.174,.645)):
        z = ceiling-drop
        for s in (-1.,1.):
            work.box('edge',x+s*.355*length,y,z+drop*.5,.012,.012,drop+.016)
        work.box('edge',x,y,z,length,.103,.071)
        work.box('diffuser',x,y,z-.05,length-.079,.081,.036)


def _library_entry(work):
    # The central sliding panels are open. Keep the full 3.4 m clear route.
    work.box('bronze', 0.,.638,2.875,7.889,.141,.103)
    work.box('zinc',0.,.564,2.891,7.868,.016,.022)
    work.box('edge',0.,.528,2.901,.321,.076,.092)
    work.box('gasket',0.,.486,2.885,.266,.032,.062)
    for side in (-1.,1.):
        x = side*2.6224
        for sign in (-1.,1.):
            work.box('gasket', x+sign*.872,.596,1.462,.015,.036,2.701)
            work.box('zinc', x+sign*.863,.576,1.462,.009,.016,2.699)
        work.box('bronze',x,.572,.116,1.782,.042,.043)
        # Fine etched registration marks above the existing safety band.
        for j in range(18):
            work.box('paper',x+.09*(j-8.5),.6712,1.423,.036,.002,.026)
        # Cover plates over the real posts and their footings.
        u = -4.102 if side < 0 else 4.11
        work.box('basalt',u,-1.691,.092,.264,.251,.092)
        work.box('bronze',u,-1.691,.169,.167,.169,.14)
        work.box('zinc',u,-1.691,.231,.174,.174,.018)
        work.box('edge',u,-1.754,1.759,.022,.017,2.98)
    work.box('bronze',0.,-.902,.054,3.991,1.786,.014)
    work.box('mat',0.,-.902,.062,3.926,1.731,.013)
    for j in range(13):
        work.box('cord',0.,-.902+(j-6)*.134,.069,3.888,.026,.004)
    # The canopy's rolled lower edge catches a narrow raking highlight.
    work.box('gasket',0.,-2.589,3.484,8.769,.022,.048)
    work.box('zinc',0.,-2.598,3.452,8.776,.022,.022)
    work.box('bronze',0.,-2.592,3.621,8.794,.028,.042)
    for x in (-2.927,-1.464,0.,1.464,2.927):
        work.box('edge',x,-2.596,3.552,.018,.023,.094)
    # Small formed steel caps where the slab projects through the tower.
    for z in (4.371, 8.651, 12.889):
        work.box('edge',-17.043,-.006,z-.307,5.149,.075,.043)
        work.box('zinc',-17.043,-.044,z-.288,5.153,.018,.018)
    # Horizontal gasket returns sit on the metal rails, outside the glass.
    for left, right, y, heights in (
        (-19.62,-14.466,.0495,(1.843,3.633,5.422,7.212,9.002,10.791,12.581)),
        (-14.52,-4.117,.658,(2.192,6.471,10.750)),
        (-4.16,4.16,.700,(5.171,6.911)),
        (-4.16,4.16,.726,(10.77,)),
        (4.095,15.77,.658,(6.471,10.750))):
        for h in heights:
            work.box('gasket', (left+right)*.5,y-.007,h-.026,right-left,.025,.019)
            work.box('edge', (left+right)*.5,y-.014,h+.024,right-left,.031,.015)


def _library(sc):
    facade = next(o for o in sc.objects if o.name.startswith('李文正馆 | 北立面'))
    pivot = facade.location.copy()
    mats = _hardware()
    mats.update(
        basalt=_mat('剁斧石', '786e64', 'a39c90', .746),
        soil=_mat('树池土', '423632', '352e28', .86),
        joint=_mat('分缝', '43413f', '53504d', .713),
        mat=_mat('门垫', '373032', '524243', .914),
        cord=_mat('编带', '53504b', '706a5d', .81),
        linen=_mat('百叶米色', 'aba693', 'c7c4b1', .57, .09),
        silver=_mat('百叶雾灰', '919894', 'adb4af', .52, .19),
        wood=_mat('橡木格栅', '795438', 'ad8056', .525),
        book=_mat('书脊', '6d675d', '978d7c', .632),
        burnt=_mat('书脊砖红', '883c2a', 'a15d43', .636),
        sage=_mat('书脊苔绿', '536353', '7c8465', .729),
        blue=_mat('书脊藏青','2e4759','41596b',.69),
        paper=bpy.data.materials['paper'], diffuser=bpy.data.materials['lantern'])
    q = Joinery(mats)
    plaza = _plaza(sc, q, pivot)
    leaves = _leaf_litter(sc, pivot)
    bike = _rider(sc)
    _library_entry(q)
    count = _blinds(q)
    _reading_rooms(q)
    ob = q.link(sc,'J04 · 首层入口及玻璃后阅览区',pivot,_YAW)
    return dict(plaza=plaza, leaves=leaves, cadence=bike, blades=count, faces=len(ob.data.polygons))


_ONE = radians(92.478)
_PITCH = 3.4118


def _rainwater(roof, work, origin):
    """Route the three intermediate box outlets over piers, clear of glass.

    The generic 15 m gutter spacing puts the middle outlet in front of the
    centre window, and all three old returns die just behind the transoms.
    Keep the old ogee, hooks, tapered collars and the two corner outlets.
    """
    me = roof.data
    rot = Matrix.Rotation(_ONE, 3, 'Z')
    q = (world_vertices(roof)-np.asarray(origin)) @ np.asarray(rot)
    groups = [(45117,-4.5), (45178,-1.5), (45239,4.5)]
    # Do not recut a different LOD of the catalogue.
    if len(q) != 109692:
        return 0
    for i,_ in groups:
        a = q[i:i+8]
        tail = q[i+54:i+61]
        if (abs(a[:,2].min()-12.9555)>.003 or abs(a[:,1].min()+8.7364)>.003 or
                abs(tail[:,1].mean()+7.3554)>.003):
            return 0
    if me.users > 1:
        roof.data = me = me.copy()
    inv = roof.matrix_world.inverted()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    old = []
    for i,pier in groups:
        x = pier*_PITCH
        d = x-q[i:i+8,0].mean()
        for j in range(i,i+26):
            bm.verts[j].co += inv.to_3x3() @ (rot @ Vector((d,0.,0.)))
        old.extend(bm.verts[j] for j in range(i+26,i+61))
        # A pair of swaged 45 degree offsets and an iron boot. The lower
        # collar ends in a receiver set flush with the surveyed z=.047.
        work.basis((x,0.,0.),(0.,1.))
        work.sweep('downpipe',0.,.071,[
            (-8.62,12.946,-pi*.5), (-8.62,12.846,-pi*.5),
            (-8.609,12.787,-1.205),(-8.576,12.739,-.785),
            (-8.348,12.511,-.785),(-8.316,12.463,-1.204),
            (-8.305,12.404,-pi*.5),(-8.305,1.232,-pi*.5)])
        work.basis((0.,0.,0.), (1.,0.))
        work.lathe('edge',x,-8.305,[(.046,.097),(.182,.097),(.204,.082),
                  (1.121,.082),(1.134,.104),(1.223,.104),(1.271,.079)])
        for h in (1.364,3.738,5.192,7.794,9.477,11.947):
            work.box('edge',x,-8.141,h,.057,.308,.063)
            work.box('edge',x,-8.017,h,.167,.045,.126)
            work.lathe('zinc',x,-8.305,[(h-.036,.081),(h+.036,.081)],10)
        work.box('edge',x,-8.31,.057,.364,.346,.024)
        work.box('gasket',x,-8.31,.072,.321,.309,.009)
        for j in (-1,1):
            for k in (.111,.144):
                work.box('downpipe',x+j*k,-8.31,.081,.019,.306,.014)
    bmesh.ops.delete(bm,geom=old,context='VERTS')
    bm.to_mesh(me)
    bm.free()
    me.update()
    return len(groups)


def _flashed_hatch(work):
    # The measured eave plane passes through z=15.50 at y=-2.90.
    # The soft lead skirt overlaps the rolled vertical tile ribs by 70 mm.
    angle = atan(.411)
    work.origin = np.array((-6.31,-2.9,15.504))
    work.axes = np.asarray(Matrix.Rotation(angle,3,'X')).T
    work.box('lead',0.,-.05,.026,1.368,1.571,.143)
    work.box('edge',0.,0.,.15,1.125,1.182,.169)
    work.box('gasket',0.,0.,.239,1.151,1.223,.039)
    work.box('zinc',0.,0.,.274,1.185,1.247,.047)
    work.box('lead',0.,0.,.301,.955,1.016,.009)
    for j in (-1.,1.):
        work.box('zinc',j*.479,0.,.315,.026,1.036,.042)
        work.box('zinc',0.,j*.516,.315,.953,.024,.042)
        work.box('edge',j*.366,.604,.312,.146,.094,.065)
        work.box('edge',j*.095,-.394,.343,.033,.029,.089)
    work.box('edge',0.,-.394,.386,.214,.035,.034)
    work.basis((0.,0.,0.),(1.,0.))


def _weather(roof, origin):
    """Add small, coherent age differences instead of random speckle.

    Follow the actual front pitch, the existing flue centres and two hip
    lines. Each fired tile is one unit. No masking on the zinc roof parts.
    """
    me = roof.data
    p = ((world_vertices(roof)-np.asarray(origin)) @
         np.asarray(Matrix.Rotation(_ONE,3,'Z')))
    ids = np.empty(len(me.loops),np.int32)
    start = np.empty(len(me.polygons),np.int32)
    me.loops.foreach_get('vertex_index',ids)
    me.polygons.foreach_get('loop_start',start)
    count = np.diff(np.r_[start,len(ids)])
    x,y,z = (np.add.reduceat(p[ids],start,axis=0)/count[:,None]).T
    wear = np.zeros(len(z))
    for u, v, w in ((-12.757,-1.48,.61),(-6.31,-2.9,.88),(2.374,-1.48,.55),
                    (17.505,-3.82,.54)):
        dx = x-u
        d = v-y
        trail = np.exp(-(np.abs(dx)-w*.67)**2 / (.093+.026*np.maximum(d,0.)))
        wear += np.where(d>0.,trail*np.exp(-.315*d)*.276,0.)
        wear += np.exp(-((dx/w)**2+(.79*d)**2))*.22
    ridge = np.abs(np.abs(x)-21.86+y)
    wear += np.exp(-ridge**2/.217)*.14
    # A short run of replacement tiles, with an irregular stepped end.
    seam = ((x>7.451+.143*np.sin(y*5.6)) & (x<8.338-.135*np.sin(y*2.87)) &
            (y<-1.27) & (y>-5.707))
    wear -= seam*.141
    wear *= (y<-.29) & (z>13.15)
    coords = np.column_stack((np.clip(1.-wear,.626,1.156),np.zeros_like(wear)))
    corner_layer(me,'146 tile service',np.repeat(coords,count,axis=0))
    n = 0
    for slot in roof.material_slots:
        src = slot.material
        if not src or 'fired_buff' not in src.name:
            continue
        s = Skin(src,'J01','檐角与检修口')
        scale,_ = s.uv('146 tile service')
        s.tint = s.mult(s.tint,scale)
        slot.link = 'OBJECT'
        slot.material = s.finish()
        n += 1
    return n


def _one(sc):
    roof = next(o for o in sc.objects if o.name.startswith('陶瓦 | 第一教学楼'))
    mats = _hardware()
    mats.update(lead=_mat('压延铅皮','504f50','726e69',.521,.453),
                downpipe=_mat('旧落水管','746e5d','8c8373',.416,.481),
                silk=_mat('细麻帘','867760','b2a591',.693),
                cotton=_mat('棉帘','97917e','ccc7b8',.73),
                slub=_mat('蓝灰棉','626e74','8a9196',.749))
    work = Joinery(mats)
    pivot = roof.location.copy()
    down = _rainwater(roof,work,pivot)
    _flashed_hatch(work)
    tones = _weather(roof,pivot)
    # Only empty window bays, clear of the existing folded curtains.
    # Half-lowered cloth screens are visible beyond the opening transoms.
    rooms = ((2,-8,1.027,'silk'), (2,-4,1.673,'slub'), (2,-1,.863,'cotton'),
             (2,0,.724,'cotton'), (2,3,1.255,'silk'), (2,5,1.948,'slub'),
             (1,-8,1.73,'cotton'), (1,0,1.067,'silk'), (0,4,1.711,'silk'))
    for floor,bay,h,material in rooms:
        x, top = bay*_PITCH,4.364+4.167*floor
        for side in (-1.,1.):
            work.box('edge',x+side*1.142,-7.722,top+.009,.048,.214,.101)
        work.box('edge',x,-7.632,top,2.347,.146,.118)
        work.box(material,x,-7.631,top-.5*h,2.217,.018,h)
        work.box('bronze',x,-7.629,top-h,2.242,.041,.052)
    ob = work.link(sc,'J01 · 东立面雨水管、窗帘与瓦面检修口',pivot,_ONE)
    return dict(outlets=down, weather=tones, blinds=len(rooms),faces=len(ob.data.polygons))


def _fan(work, x, y, z):
    """A dark intake, a rolled circular shroud and a light wire guard."""
    work.lathe('gasket',x,y,[(z-.006,.383),(z+.077,.383)],24)
    work.lathe('edge',x,y,[(z+.075,.373),(z+.102,.341)],24)
    work.lathe('gasket',x,y,[(z+.102,.307),(z+.113,.306)],24)
    work.lathe('zinc',x,y,[(z+.109,.083),(z+.149,.076)],12)
    axes, org = work.axes, work.origin
    work.origin = org + np.array((x,y,z+.12)) @ axes
    for i in range(4):
        work.axes = np.asarray(Matrix.Rotation(i*pi*.25,3,'Z')).T @ axes
        work.box('edge',0.,0.,0.,.682,.016,.022)
    work.axes,work.origin = axes,org


def _plant(sc,work):
    """A compact condenser bank on the clear part of the west wing.

    Metered against the roof geometry, not the GIS outline. This footprint
    keeps 1.7 m clear of the existing vent, the horizontal riser and the
    insulated main installed by film_edu_finish.
    """
    bvh,tags = roof_rays(sc)
    base = np.array((-83.833,21.723,16.583))
    angle = .05793
    work.basis(base,(cos(angle),sin(angle)))
    for x in np.linspace(-2.614,2.614,69):
        for y in (-1.041,-.784,-.536,0.,.536,.784,1.046,1.49,1.903):
            u = base + np.array((x,y,5.)) @ work.axes
            p,n,i,_ = bvh.ray_cast(u,(0.,0.,-1.),5.005)
            if (p is None or abs(p.z-base[2])>.0016 or n.z<.999 or
                    tags[i][1]!='roof' or not tags[i][0].startswith('第四教学楼')):
                return 0
    # Two continuous steel channels over four concrete sleepers, on
    # sacrificial membrane patches. Each unit stands on four rubber pads.
    for x in (-2.113,-.797,.797,2.113):
        work.box('tar',x,0.,.011,.529,1.897,.027)
        work.box('concrete',x,0.,.141,.271,1.379,.248)
        work.box('edge',x,0.,.271,.298,1.286,.037)
    for s in (-1.,1.):
        work.box('zinc',0.,s*.425,.301,4.781,.147,.042)
        work.box('edge',0.,s*.425,.368,4.768,.092,.132)
        work.box('zinc',0.,s*.425,.431,4.781,.159,.032)
    for j, x in enumerate((-1.707,-.565,.565,1.707)):
        for a in (-1.,1.):
            for b in (-1.,1.):
                work.box('gasket',x+a*.389,b*.426,.464,.163,.115,.047)
        work.box('shell',x,0.,1.183,1.033,1.006,1.405)
        work.box('edge',x,-.504,1.309,.884,.057,.963)
        work.box('gasket',x,-.535,1.31,.862,.018,.933)
        for k in range(10):
            work.slat('slate',x,-.562,.881+k*.095,.864,.109,.019,-.422)
        for s in (-1.,1.):
            work.box('slate',x+s*.518,0.,1.37,.028,.835,.749)
            work.box('edge',x+s*.518,0.,1.37,.034,.075,.769)
        work.box('edge',x,-.506,.749,.927,.021,.029)
        work.box('zinc',x+.371,-.516,.644,.057,.041,.046)
        work.box('edge',x,0.,1.89,1.039,1.017,.037)
        work.box('cool' if j==2 else 'shell',x,0.,1.934,1.091,1.068,.06)
        _fan(work,x,0.,1.961)
        # Short flexible tails into the covered cable tray.
        work.box('edge',x,.768,.753,.12,.559,.143)
        work.box('zinc',x,.968,.458,.121,.129,.631)
    for x in (-1.713,-.425,.851):
        work.box('tar',x,.965,.009,.228,.356,.021)
    work.box('edge',0.,.965,.159,3.861,.284,.289)
    work.box('zinc',0.,.965,.309,3.902,.314,.032)
    work.box('tar',1.639,1.462,.013,.892,.811,.035)
    work.box('edge',1.639,1.462,.175,.461,.796,.306)
    work.box('zinc',1.639,1.462,.34,.483,.822,.042)
    return 4


def _lights(work):
    """Raised weatherproof caps on the original 11 by 5 atrium grid."""
    work.basis((-50.1551,12.0195,20.319),(.998335,.057689))
    for i,j in ((1,1),(7,3)):
        x,y = (i+1.5)*6.147/11,(j+.5)*8.455/5-.031
        w,d = 3*6.147/11,8.455/5
        for sign in (-1.,1.):
            work.box('edge',x+sign*w*.5,y,.083,.091,d+.089,.181)
            work.box('edge',x,y+sign*d*.5,.083,w-.065,.091,.181)
            work.box('zinc',x+sign*w*.5,y,.186,.112,d+.113,.053)
            work.box('zinc',x,y+sign*d*.5,.186,w-.098,.112,.053)
        for u in (-w/6,w/6):
            work.box('zinc',x+u,y,.171,.047,d,.048)
        # The source already has continuous glass at z=20.319. Keep
        # it recessed and uncovered rather than stacking a second pane.


def _open_sash(work, pos, yaw, size, tilt, n):
    """Tilt the transom only. The old tall lower light stays closed."""
    w,_,h = size
    work.basis(pos,(cos(yaw),sin(yaw)))
    # Operable panels sit between the unmodified fixed stiles.
    top = .485*h
    drop = .203*h
    for panel in range(n):
        angle = -radians(tilt if panel%2==0 else tilt*.723)
        c,s = cos(angle),sin(angle)
        x = ((panel+.5)/n-.5)*w*.996
        width = .996*w/n-.069
        def xyz(dx,t,off=0.):
            return np.array((x+dx,-.007+t*s+off*c,top-t*c+off*s))
        for u in (-.5,.5):
            work.slat('frame',*xyz(u*width,drop*.5),.033,.053,drop+.036,angle)
        for t in (0.,drop):
            work.slat('frame',*xyz(0.,t),width,.053,.038,angle)
        work.slat('edge',*xyz(0.,drop-.017,-.021),width-.032,.019,.019,angle)
        work.face('sky',[work.vertex(xyz(a*width,b*drop))
                        for a,b in ((-.5,1.),(.5,1.),(.5,0.),(-.5,0.))])


def _transoms(sc,work):
    """Replace selected bare, south-facing window cassettes, not their kit.

    Preserve the original sill, jambs and handles. No hidden upright pane
    is left across the opening, and no existing blind is removed.
    """
    openings = {
        'third': ((24.58,10.81,21),(38.51,6.76,14),(62.88,10.81,27),(66.37,10.81,24)),
        'fourth': ((-90.43,14.51,18),(-87.06,14.51,21),(-83.68,10.52,31),
                   (-70.17,14.51,28),(-66.79,6.54,25),(-63.42,14.51,22),
                   (-49.13,10.52,26),(-45.6,10.52,19),(-42.07,14.51,28)),
        'fifth': ((-144.79,10.92,16),(-129.32,10.92,22),(-125.82,10.92,27)),
    }
    total = {}
    for label,targets in openings.items():
        name = label+' 木窗与遮阳 0'
        source = bpy.data.objects.get('原型 | '+name)
        cloud = next((o for o in sc.objects if o.name.startswith(name+' × ')),None)
        if source is None or cloud is None or cloud.hide_render:
            continue
        # Prototype's sole glazing face starts with the four corner points.
        lower = source.data.copy()
        if not np.allclose(np.array([p.co[:] for p in lower.vertices[:4]]),
                           ((-.5,.074,-.5),(.5,.074,-.5),(.5,.074,.5),(-.5,.074,.5)),
                           atol=.0001):
            continue
        for i in (2,3):
            lower.vertices[i].co.z = .27
        lower.update()
        selected = []
        for i,p in enumerate(world_vertices(cloud)):
            rot = cloud.data.attributes['rot'].data[i].vector.z
            if abs(rot)>.14:
                continue
            tilt = next((t for x,z,t in targets if abs(x-p[0])<.013 and abs(z-p[2])<.013),0)
            if not tilt:
                continue
            size = cloud.data.attributes['size'].data[i].vector.copy()
            frame = bpy.data.objects.new('J02 · '+label+' 开启窗下部',lower)
            frame.location = p
            frame.rotation_euler.z = rot
            frame.scale = size
            sc.collection.objects.link(frame)
            _open_sash(work,p,rot,size,tilt,2 if label=='fourth' else 3)
            selected.append(i)
        if not selected:
            continue
        me = cloud.data.copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i] for i in selected],context='VERTS')
        bm.to_mesh(me)
        bm.free()
        me.update()
        cloud.data = me
        total[label] = len(selected)
    return total


def _four(sc):
    mats = _hardware()
    glass = bpy.data.objects['原型 | fourth 木窗与遮阳 0']
    mats.update(
        shell=_mat('风冷机外壳','ada897','cdc7b5',.466,.158),
        cool=_mat('补漆盖板','99a0a1','b8bdb8',.418,.244),
        slate=_mat('薄片铝','596369','77858a',.396,.619),
        concrete=_mat('管墩','7a746e','a7a096',.716),
        tar=_mat('屋面附加层','42403c','56575b',.793),
        frame=_mat('窗边框','77766e','a29886',.397,.591),
        sky=next(m for m in glass.data.materials if m.name.endswith('glazing')))
    work = Joinery(mats)
    fans = _plant(sc,work)
    _lights(work)
    awnings = _transoms(sc,work)
    ob = work.link(sc,'J02 · 风冷机组、采光窗与开启的气窗')
    return dict(fans=fans, awnings=awnings, faces=len(ob.data.polygons))


def add(sc, cam, spec):
    key = spec.get('key')
    tasks = {'J01': _one, 'J02': _four, 'J04': _library}
    if key not in tasks or sc.get('teaching_cut146'):
        return
    report = tasks[key](sc)
    sc['teaching_cut146'] = key
    print('TEACHING146', key, report, flush=True)
