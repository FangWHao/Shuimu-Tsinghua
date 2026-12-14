"""I01, looking back from the stage of the Memorial Auditorium.

The 2024 technical sheet (refs/hall07.jpg) and hall03 show five fanlight
bays, eight face lights, three booth windows, flanking doors and purple
tip-up seats. Profiles and dimensions are estimates fitted to ReedInHall,
whose clerestory is wider and higher than the later exterior model.
Run between film_chamber8 and film_distance8. No new light sources.
"""
from math import sin, cos, sqrt, radians, atan2, pi
import bpy
import bmesh
from mathutils import Matrix, Vector
from film_inside import Detail, hall_pos
from film_grasslight import Grass


_ANGLE = radians(3.03)
_PREFIX = 'I01 · '


def _local(ob):
    world = Matrix.Translation(hall_pos(0, 0, 0)) @ Matrix.Rotation(_ANGLE, 4, 'Z')
    return world.inverted() @ ob.matrix_world


def _piece(label):
    return Detail(_PREFIX + label, hall_pos(0, 0, 0), _ANGLE)


def _joinery(sc, d, edge):
    # The packed stone and wood maps use metre UVs. Project the side
    # returns along their own long axis instead of stretching the facade.
    me = d.finish(sc, edge).data
    uv = me.uv_layers.new(name='Metric UV').data
    for f in me.polygons:
        normal = max(range(3), key=lambda i: abs(f.normal[i]))
        a,b = ((1,2),(0,2),(0,1))[normal]
        for i in f.loop_indices:
            p = me.vertices[me.loops[i].vertex_index].co
            uv[i].uv = p[a], p[b]
    me.update()


def _tones():
    # Change the dye *before* the per-instance nap and wear in chamber8.
    for name, rgb in [('seat', (.828, .706, .852)), ('velour', (.88, .552, 1.041))]:
        tree = bpy.data.materials[name].node_tree
        tree.nodes['Interior dye'].inputs[2].default_value = (*rgb, 1)
        tree.nodes[name].inputs['Sheen Tint'].default_value = (.63, .32, .575, 1)
    # Desaturate the terracotta valance and draw out the pale stone
    # flecks in the ashlar. Keep the packed joints and mortar normals.
    for key, rgb, influence in [('velvet', (.607, .385, .31), .435),
                                ('hallbrick', (.335, .303, .252), .368)]:
        s = Grass(bpy.data.materials[key])
        old = s.upstream(s.bs, 'Base Color')
        base = s.mix(old, rgb, influence)
        if key == 'hallbrick':
            stone = s.noise(s.p, 4.87, 3.37, 'Pitted faces of the arch', .252)
            base = s.mult(base, s.band(stone, .227, .744, .761, 1.194), .664)
        s.C(s.bs, 'Base Color', base)
        s.arrange()


def _tip_up():
    """Turn both pans on the existing bronze pivots of the one shared asset."""
    me = bpy.data.objects['原型 | 大礼堂木扶手翻板座'].data
    bm = bmesh.new()
    bm.from_mesh(me)
    try:
        mats = {m.name: j for j, m in enumerate(me.materials)}
        # Each pan is a separate 8-ring shell. The back panels share
        # materials but extend past 90 cm. Never move them or the piping.
        chosen = set()
        for material in ('chair', 'seat'):
            verts = {v for f in bm.faces if f.material_index == mats[material] for v in f.verts}
            seed = min(verts, key=lambda v: v.co.z)
            shell = {seed}
            stack = [seed]
            while stack:
                for edge in stack.pop().link_edges:
                    for v in edge.verts:
                        if v not in shell:
                            shell.add(v)
                            stack.append(v)
            assert len(shell) == 160 and max(v.co.z for v in shell) < .52
            chosen.update(shell)
        pivot = Vector((0, .034, .442))
        rot = Matrix.Rotation(radians(79.8), 3, 'X')
        for v in chosen:
            # Clear the inner faces of the steel cheeks at x = ±.189 m.
            v.co.x *= .918
            v.co = pivot + rot @ (v.co - pivot)
        # Two columns of small dark ferrules along each rounded plywood
        # edge. Share them with the prototype, including across the balcony.
        for side in (-1, 1):
            for x in (.123, .149):
                for j in range(7):
                    c = Vector((x*side, -.098 + .042*j, .3783))
                    ring = []
                    for i in range(8):
                        a = -pi*i/4
                        p = c + Vector((.0062*cos(a), .0062*sin(a), 0))
                        ring.append(bm.verts.new(pivot + rot @ (p - pivot)))
                    bm.faces.new(ring).material_index = mats['iron']
        bm.to_mesh(me)
        me.update()
    finally:
        bm.free()


def _fanlight():
    """Seat the new inner rebates on the original fully glazed ellipse."""
    # The stage file has two independently spaced sets of horizontal
    # bars. Keep the outer sash, take down only the four floating rails
    # in front of the curtain, and redistribute the old vertical muntins.
    trim = bpy.data.objects['观众厅 | 木墙裙、侧窗及阅读壁灯']
    m = _local(trim)
    inv = m.inverted()
    bm = bmesh.new()
    bm.from_mesh(trim.data)
    try:
        slots = trim.data.materials
        remove = set()
        for v in bm.verts:
            x, y, z = m @ v.co
            if not (-16.02 < y < -15.54 and abs(x) < 6.01 and z > 11.8):
                continue
            mat = slots[v.link_faces[0].material_index].name
            if mat == 'bronze' and abs(x) > 5.89:
                remove.add(v)
            elif mat == 'velvet':
                # Gathered hem, a little lower between fixing points.
                drop = sqrt(max(0., 1 - (x/5.92)**2))
                if z < 11.87 + 2.84*drop:
                    z -= drop*(.209 + .036*cos(2.38*x) + .017*sin(8.13*x))
                v.co = inv @ Vector((x, y+.029*sin(3.71*x), z))
        assert len(remove) == 32
        bmesh.ops.delete(bm, geom=list(remove), context='VERTS')
        bm.to_mesh(trim.data)
        trim.data.update()
    finally:
        bm.free()

    shell = bpy.data.objects['大礼堂 01 • 十字大厅与山花']
    m = _local(shell)
    inv = m.inverted()
    me = shell.data
    # 3,3,4,3,3 lights, with a paired central catch. Keep all existing
    # glass, bronze, UV data and long horizontal transoms in their plane.
    ribs = [-5.846, -3.47, -1.157, 1.157, 3.47, 5.846]
    xs = [a + (b-a)*j/n for a,b,n in zip(ribs, ribs[1:], (3,3,4,3,3)) for j in range(n)] + [ribs[-1]]
    def crown(x):
        return 11.83 + 3.29 * sqrt(max(0., 1-(x/5.915)**2))

    bronze = {j for f in me.polygons if me.materials[f.material_index].name == 'bronze'
              for j in f.vertices}
    count = 0
    for j in bronze:
        v = me.vertices[j]
        x, y, z = m @ v.co
        if not (-16.88 < y < -16.63 and 11.81 < z < 15.14
                and min(abs(y+16.8635), abs(y+16.6365)) < .001):
            continue
        k = round(x/.730875) + 8
        old = (k-8)*.730875
        x = xs[k] + (.055 if k in (0,3,6,10,13,16) else .019)*(1 if x>old else -1)
        z = crown(xs[k]) if z > 12 else z
        v.co = inv @ Vector((x,y,z))
        count += 1
    assert count == 136
    me.update()
    return ribs, crown


def _frames(sc):
    ribs, crown = _fanlight()
    d = _piece('南高窗 · 五分拱券')
    for x in ribs:
        h = crown(x) - 11.83
        # Two deep jambs, four intermediate masonry piers, timber inner stop.
        d.box('bronze', (x,-16.417,11.83+.5*h), (.245,.42,h))
        d.box('hallbrick', (x,-16.191,11.83+.5*h), (.333,.135,h))
        for s in (-1,1):
            d.box('agedoak', (x+.163*s,-16.225,11.83+.5*h), (.031,.157,h))
        d.box('limestone', (x,-16.244,11.924), (.404,.292,.146))
    d.box('agedoak', (0,-16.163,11.802), (11.992,.419,.091))
    d.box('bronze', (0,-15.956,11.755), (12.021,.064,.063))
    _joinery(sc, d, .004)


def _lamp_bar(sc):
    d = _piece('楼座面光桥 · 夹具与收缆')
    y, z = -15.50, 11.54
    d.box('iron', (0,y,z), (12.388,.182,.177))
    d.box('black', (0,y+.075,z+.08), (12.395,.144,.057))
    d.rod('charcoal', (-6.166,y+.09,z-.116),(6.166,y+.09,z-.116), .033)
    d.rod('black', (-6.172,y-.151,z+.071),(6.172,y-.151,z+.071), .049)
    for x in (-6.055,-3.47,-1.157,1.157,3.47,6.055):
        d.box('iron', (x,-16.205,z-.077), (.132,.198,.444))
        d.box('iron', (x,-15.854,z), (.097,.693,.101))
        d.rod('iron', (x,-16.168,z-.247),(x,y-.044,z), .035)
        d.box('charcoal', (x,y,z), (.088,.249,.247))
    # The camera looks into the fixtures from the stage. The lenses
    # catch the stage return passively between performances.
    for j, x in enumerate((-4.417,-3.117,-1.918,-.696,.704,1.932,3.119,4.414)):
        base = Vector((x,y+.091,z-.447-(j%3)*.014))
        tilt = radians((-21,-24,-18,-20,-21,-17,-23,-20)[j])
        aim = (-5.7,2.1,-3.4,4.3,-4.,3.6,-2.6,5.4)[j]
        rot = Matrix.Rotation(atan2(x-aim,24.1),3,'Z') @ Matrix.Rotation(tilt,3,'X')
        def L(u,v,w):
            return base + rot @ Vector((u,v,w))
        axis = rot @ Vector((0,1,0))
        d.spindle('black', base, axis, [(-.278,.131),(-.244,.167),
                  (-.104,.176),(.006,.174),(.071,.134),(.267,.125)], 20)
        for v, r in ((-.163,.179),(-.093,.18),(.17,.136),(.25,.149)):
            d.spindle('iron', L(0,v,0), axis, [(0,r),(.028,r)], 20)
        d.spindle('window', L(0,.266,0), axis, [(0,.112),(.016,.1),(.023,.066)], 18)
        for s in (-1,1):
            end = L(s*.192,0,0)
            d.rod('iron', L(s*.13,0,0), L(s*.215,0,0), .045)
            d.rod('iron', end, (end.x,end.y,z-.181), .025)
        d.box('iron', (x,y+.091,z-.181), (.426,.084,.042), Matrix.Rotation(atan2(x-aim,24.1),3,'Z'))
        d.box('black', (x,y+.103,z-.111), (.084,.104,.196))
        # Each rear lead hangs in a short loop, tied off at its clamp.
        curve = [L(0,-.254,.056), Vector((x+.084,y-.353,z-.671)),
                 Vector((x+.42,y-.291,z-.093)), Vector((x+.181,y-.162,z+.071))]
        old = curve[0]
        for i in range(1,10):
            t=i/9
            point = sum((v*a for v,a in zip(curve, ((1-t)**3,3*t*(1-t)**2,3*(1-t)*t*t,t**3))),Vector())
            d.spindle('black',old,point-old,[(0,.012),((point-old).length+.003,.012)],7)
            old = point
    d.finish(sc)


def _gallery(sc):
    # The stage file has real through cuts in these three locations.
    # Keep them and the plaque, lifting the plaque as one piece clear of
    # the centre lintel. The letters and their support stay registered.
    ob = bpy.data.objects['台口 • 金色大幕与檐幕']
    m = _local(ob)
    shift = m.to_3x3().inverted() @ Vector((0,0,.644))
    for v in ob.data.vertices:
        x,y,z = m @ v.co
        if abs(x)<1.56 and -16.29<y<-15.96 and 8.44<z<9.41:
            v.co += shift
    ob.data.update()
    d = _piece('楼座 · 放映窗与边门')
    for x in (-3.81,0.,3.81):
        d.box('charcoal',(x,-16.573,7.856),(1.402,.132,1.65))
        d.box('window' if x else 'window3',(x,-16.454,7.858),(1.351,.039,1.579))
        for s in (-1,1):
            d.box('bronze',(x+.638*s,-16.366,7.856),(.118,.222,1.646))
            d.box('wood',(x+.689*s,-16.238,7.856),(.142,.126,1.743))
            d.box('agedoak',(x+.616*s,-16.184,7.856),(.028,.053,1.703))
        for z in (7.062,8.653):
            d.box('wood',(x,-16.242,z),(1.53,.155,.151))
        for z in (7.587,8.599):
            d.box('agedbronze',(x,-16.356,z),(1.313,.217,.059))
        d.box('wood',(x,-16.352,7.31),(1.235,.197,.477))
        d.box('agedoak',(x,-16.262,7.538),(1.599,.431,.08))
        d.box('bronze',(x+.148,-16.39,8.091),(.047,.113,1.011))
    for s in (-1,1):
        x = s*6.973
        d.box('black',(x,-16.267,8.054),(1.849,.088,2.542))
        for a in (-1,1):
            u = x+.461*a
            d.box('wood',(u,-16.183,7.82),(.902,.093,2.054))
            d.box('window3',(u,-16.133,8.186),(.716,.022,1.119))
            d.box('bronze',(u,-16.102,7.597),(.738,.068,.045))
            d.rod('agedbronze',(x+.109*a,-16.084,7.72),(x+.109*a,-16.084,8.138),.023)
            for z in (7.747,8.117):
                d.rod('agedbronze',(x+.109*a,-16.176,z),(x+.109*a,-16.084,z),.018)
            d.box('window',(u,-16.19,9.067),(.884,.05,.376))
            d.box('agedoak',(x+.951*a,-16.114,8.03),(.147,.37,2.613))
            d.box('bronze',(x+.967*a,-15.92,8.03),(.046,.046,2.586))
        for z in (8.817,9.307):
            d.box('agedoak',(x,-16.139,z),(2.073,.316,.125))
        d.box('wood',(x,-16.158,9.067),(.041,.131,.444))
        d.box('iron',(x,-16.192,9.573),(.473,.214,.196))
        d.box('hedge',(x,-16.076,9.573),(.414,.028,.149))
        # Small side fills beside the gallery doors and between ground
        # floor arches. Match the existing pair either side of the plaque.
        for u,z,y in ((5.774,9.138,-16.295),(1.959,4.375,-16.04),(5.696,4.373,-16.04)):
            d.box('iron',(u*s,y+.055,z),(.127,.128,.181))
            d.box('black',(u*s,y+.229,z),(.388,.281,.431))
            d.box('charcoal',(u*s,y+.379,z),(.34,.024,.389))
            d.box('iron',(u*s,y+.397,z-.151),(.092,.017,.024))
    _joinery(sc, d, .005)


def add(sc,cam,spec):
    assert spec['key'] == 'I01'
    _tones()
    _tip_up()
    _frames(sc)
    _lamp_bar(sc)
    _gallery(sc)
    print('HALL_ARCH8', [(o.name,len(o.data.vertices)) for o in sc.objects
                        if o.name.startswith(_PREFIX)], flush=True)
