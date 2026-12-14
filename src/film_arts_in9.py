"""Camera-local details for moderndone. Apply before film_distance8.

Auditorium references N_04 and N_14, museum A_09 in refs/modern_photos.
The public photographs constrain the proportions, not the exact finishes.
Use the anchor transforms and the metric stage data, not a second model.
"""
from math import atan2, cos, sin, pi, tau
import bpy
import bmesh
from mathutils import Matrix, Vector
from film_inside import Detail, practical
from film_chamber8 import Skin


class Room:
    def __init__(self, sc, spec, p, target):
        self.sc = sc
        self.tag = spec['key'] + ' · '
        d = Vector(target) - Vector(p)
        world = Vector(spec['aim']) - Vector(spec['origin'])
        self.angle = atan2(world.y, world.x) - atan2(d.y, d.x)
        self.rot = Matrix.Rotation(self.angle, 3, 'Z')
        self.origin = Vector(spec['origin']) - self.rot @ Vector(p)
        self.world = Matrix.Translation(self.origin) @ self.rot.to_4x4()

    def point(self, x, y, z):
        return self.world @ Vector((x, y, z))

    def detail(self, name):
        return Detail(self.tag + name, self.origin, self.angle)

    def finish(self, d, bevel=0):
        me = d.finish(self.sc, bevel).data
        uv = me.uv_layers.new(name='Metric UV').data
        for f in me.polygons:
            k = max(range(3), key=lambda i: abs(f.normal[i]))
            a,b = ((1,2),(0,2),(0,1))[k]
            for j in f.loop_indices:
                v = me.vertices[me.loops[j].vertex_index].co
                uv[j].uv = v[a],v[b]
        me.update()

    def edit(self, name, fn):
        ob = self.sc.objects[name]
        to_room = self.world.inverted() @ ob.matrix_world
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        try:
            bm.transform(to_room)
            fn(bm, ob.data.materials)
            bm.transform(to_room.inverted())
            bm.to_mesh(ob.data)
            ob.data.update()
        finally:
            bm.free()


def _bs(mat):
    return next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def _finish(base, name, color, rough, strength=0.):
    # Only copy simple fixtures with unlinked base colour and roughness.
    mat = bpy.data.materials[base].copy()
    mat.name = name
    bs = _bs(mat)
    bs.inputs['Base Color'].default_value = (*color,1)
    bs.inputs['Roughness'].default_value = rough
    if strength:
        bs.inputs['Emission Strength'].default_value = strength
        bs.inputs['Emission Color'].default_value = (1., .846, .628, 1.)
    return mat.name


def _tint(key, rgb):
    s = Skin(bpy.data.materials[key])
    s.set('Base Color', s.mult(s.upstream(s.bs,'Base Color'),rgb))
    s.arrange()


def _liner(d, mat, x, y, z, r, n=48):
    # Spun reflector, open at both ends. Keep the crystal flowers
    # and their original fittings in the middle of each recess.
    old = None
    for w,h in ((.992,.047),(.964,.199),(.898,.31),(.751,.37),(.566,.376)):
        first = len(d.vertices)
        for i in range(n):
            a = tau*i/n
            d.vertices.append((x+w*r*cos(a),y+w*r*sin(a),z+h))
        if old is not None:
            for i in range(n):
                j=(i+1)%n
                d.face(mat,[old+i,first+i,first+j,old+j],True)
        old=first


def _newhall(room):
    seats = [o for o in room.sc.objects if o.name.startswith('新学堂 · 紫藤座 ')]
    assert sum(len(o.data.vertices) for o in seats) == 2011
    # Glancing light on the top of the moquette. The original seat
    # assets have per-instance dye differences, preserve all four.
    for k in ('642e86','542475','703889','602e7c'):
        s = Skin(bpy.data.materials['fabric_'+k])
        p = s.N('TexCoord',0,0,'Seat-local metres').outputs['Object']
        z = s.split(p)[2]
        high = s.band(z,.848,.98)
        velvet = s.noise(s.vec('MULTIPLY',p,(21.,8.,13.)),1.,3.18,'Nap under the shoulder',.213)
        cut = s.mult(s.upstream(s.bs,'Base Color'),(.855,.893,1.091))
        cut = s.mult(cut,s.band(velvet,.246,.726,.76,1.186),.681)
        s.set('Base Color',s.mult(cut,(1.138,1.206,1.211),high))
        s.set('Sheen Tint',(.517,.28,.719,1.))
        s.set('Sheen Weight',s.band(velvet,.282,.75,.198,.376))
        s.arrange()
    # Break up the direct specular wash on the curved acoustic screens.
    for k, tone in [('brasswood',(.716,.806,.652)), ('oak',(.771,.879,.826))]:
        s = Skin(bpy.data.materials[k])
        grain = s.noise(s.vec('MULTIPLY',s.p,(13.,17.,2.71)),1.,3.4,'Cut through maple',.143)
        color = s.mult(s.upstream(s.bs,'Base Color'),tone)
        s.set('Base Color',s.mult(color,s.band(grain,.242,.796,.824,1.117),.668))
        s.set('Coat Weight',s.band(grain,.252,.703,.034,.149))
        s.set('Coat Roughness',.315)
        s.arrange()
    _tint('paint_dbbeb1',(.902,1.014,1.128))
    # Shallow dish lights form a single pale crescent behind the two
    # slots. Their light is reflected off the cream lacquer of the dish.
    d = room.detail('紫荆吊灯 · 九盏反射罩')
    cream = _finish('lantern',room.tag+'象牙色烤漆',(.81,.741,.649),.344,.447)
    for i in range(9):
        a=-pi/2-.994+i*1.988/8
        _liner(d,cream,13.148*cos(a),-1.633+13.148*sin(a),17.642,1.227)
    _liner(d,'gold',0,2.432,17.642,2.837,72)
    # The original chandelier has three rings of petals. Give the inner
    # two a lower faceted fringe with actual room reflections.
    for count, radius, height, phase in ((7,.492,17.196,.872),(9,.724,17.369,.436)):
        for j in range(count):
            a = tau*j/count+phase
            x,y = radius*cos(a),2.432+radius*sin(a)
            drop=.254+.051*cos(3*a)
            d.rod('gold',(x,y,height+.078),(x,y,height-drop),.009)
            d.spindle('glazing',(x,y,height-drop),(0,0,-1),
                      [(0,.019),(.077,.06),(.146,.048),(.224,.008)],7)
            d.appearance[-22:-1]=[('glazing',False)]*21
    room.finish(d)

    # Dark returns in the two open face-light slots. Illuminate no
    # additional stage instruments in an unoccupied auditorium.
    d=room.detail('面光槽 · 内挡板与灯座')
    for r,half,sockets in ((20.514,.537,14),(24.616,.387,12)):
        for j in range(sockets):
            a=-half+2.*half*(j+.5)/sockets
            q=Matrix.Rotation(a,3,'Z')
            x,y=(r+.476)*sin(a),16.101-(r+.476)*cos(a)
            d.box('charcoal',(x,y,17.862),(.044,.92,.124),q)
            d.spindle('iron',(x+.18*cos(a),y+.18*sin(a),17.957),
                      (0.,.38,-1.),[(0,.163),(.117,.163),(.16,.134),(.214,.134)],12)
            d.spindle('black',(x+.18*cos(a),y+.18*sin(a),17.957),
                      (0.,.38,-1.),[(.211,.107),(.222,.107)],12)
    room.finish(d)

    # Fit the trims to the bent fascia already present in each gallery.
    d=room.detail('楼座 · 弧形贴面和放映窗')
    for start,level in [('二',5.846),('三',10.832)]:
        ob=room.sc.objects[start+'层楼座 | 折板与环廊']
        to_room=room.world.inverted() @ ob.matrix_world
        for face in ob.data.polygons:
            if ob.data.materials[face.material_index].name!='wood':continue
            vs=[to_room @ ob.data.vertices[i].co for i in face.vertices]
            if len(vs)!=4 or abs(vs[0].z-level+.459)>.002 or abs(vs[2].z-level-.173)>.002:continue
            # A dark shadow joint below the outer hand rail and the
            # thin brass nosing return true highlights as the dolly rises.
            for h,mat,r in ((.88,'bronze',.021),(.055,'agedoak',.033)):
                a=vs[0].lerp(vs[3],h)
                b=vs[1].lerp(vs[2],h)
                d.spindle(mat,a,b-a,[(0,r),((b-a).length+.006,r)],8)
    for z in (3.039,7.918,12.794):
        for s in (-1,1):
            d.box('wood',(s*2.148,-19.876,z+1.746),(.091,.192,1.64))
        d.box('bronze',(0,-19.882,z+2.534),(4.401,.176,.106))
        d.box('agedoak',(0,-19.809,z+.972),(4.536,.385,.093))
        for k in range(-3,4):
            d.box('steel',(k*.51175,-19.895,z+1.774),(.033,.063,1.399))
    room.finish(d)
    # Grazing pools repeat the actual acoustic bays, not a second
    # screen-space gradient. The wash is subdued between performances.
    for z,power in ((10.24,12.),(17.487,24.)):
        for side in (-1,1):
            for j in (3,6,9,12):
                a=(j+.5)*pi/26
                x,y=5.40+11.4*sin(a),-6.77-11.4*1.17*cos(a)
                p=room.point(side*(x-.68*sin(a)),y+.796*cos(a),z)
                target=room.point(side*x,y,z-1.923)
                practical(room.sc,room.tag+'枫木吸声墙掠光',p,target,
                          (1.,.752,.428),power,.414,.261,66)
    for o in room.sc.objects:
        if o.type!='LIGHT':continue
        if '新学堂 | 耳座侧光' in o.name:o.data.energy*=.789
        if '新学堂 | 花灯顶反射' in o.name:o.data.energy*=1.246
    bulb=bpy.data.objects['原型 | 新学堂 · 嵌灯'].data
    mat=bpy.data.materials['light'].copy()
    mat.name=room.tag+'嵌灯磨砂面'
    bulb.materials[bulb.materials.find('light')]=mat
    g=Skin(mat)
    rand=g.N('ObjectInfo',0,0,'Diffuser age').outputs['Random']
    g.set('Emission Strength',g.band(rand,0.,1.,6.188,7.953))
    g.arrange()


_MID = 1.839                        # actual axis of the twin flights
_FRONT, _BACK = 17.474, 12.824
_BANNERS = 9.518


def _atrium_bays(bm, materials):
    # The rough fit used the building axis for the round columns, but
    # the open stair sits 1.84 m north of it. A_09 locates each back
    # column behind the corresponding curved reception counter.
    for old,new in ((12.824,_BACK),(20.983,_FRONT)):
        for sign in (-1,1):
            shaft = [v for v in bm.verts if abs(v.co.x-old)<.478
                     and abs(v.co.y-sign*8.137)<.478
                     and abs((v.co.x-old)**2+(v.co.y-sign*8.137)**2-.466**2)<.0005
                     and (abs(v.co.z)<.001 or abs(v.co.z-15.331)<.001)]
            assert len(shaft)==44
            for v in shaft:
                v.co.x += new-old
                v.co.y += _MID

    # In the donor, short free-floating rectangular rails carry on beyond
    # the last landing. Replace only those solid lath boxes with a continuous
    # plywood cheek and a real return to the side galleries. No step moves.
    seen, remove=set(), []
    for start in bm.verts:
        x,y,z=start.co
        if start in seen or not (6.22<x<23.21 and 2.39<abs(y-_MID)<5.91 and z<16.71):
            continue
        if not start.link_faces or materials[start.link_faces[0].material_index].name not in ('oak','wood','oat'):
            continue
        group={start}
        stack=[start]
        while stack:
            v=stack.pop()
            for edge in v.link_edges:
                u=edge.other_vert(v)
                if u not in group:
                    group.add(u)
                    stack.append(u)
        seen.update(group)
        if len(group)!=8:continue
        x,y,z=zip(*(v.co for v in group))
        if min(x)>6.28 and .37<max(x)-min(x)<.58 and max(y)-min(y)<.49 and max(z)<16.71:
            remove.extend(group)
    # Each side has 24 ground panels, 36+38+38 upper panels and
    # one matching hardwood cap for every upper panel.
    assert len(remove) == 2*8*(24 + 2*(36+38+38)), len(remove)
    bmesh.ops.delete(bm,geom=remove,context='VERTS')


def _foyer(bm, materials):
    # Keep the original desks and their monitors. Remove the six
    # free-standing reader posts across the open foreground of A_09.
    remove, print_lines=[], []
    for v in bm.verts:
        x,y,z=v.co
        if 20.97<x<23.24 and abs(abs(y)-5.841)<.24 and z<1.36:
            remove.append(v)
        elif 10.721<x<16.55 and 4.99<abs(y)<11.66 and z<1.75:
            v.co.y += _MID
        elif 6.82<x<7.055 and 8.177<abs(y)<15.518 and 2.501<z<14.492:
            # Narrow the six fabric drops between the concrete posts
            # and bring the letters down to the thickness of a print.
            sign=1 if y>0 else -1
            u=abs(y)
            if (u>10.641 and 3.91<z<7.458 and
                    materials[v.link_faces[0].material_index].name=='paper'):
                print_lines.append(v)
            v.co.y=_MID+sign*(7.857+.854*(u-8.257))
            v.co.x=_BANNERS+(x-6.965)*(.226 if x>6.965 and 2.69<z<14.242 else 1)
    assert len(remove)==6*(24+8+4),len(remove)
    assert len(print_lines)==4*6*17*8,len(print_lines)
    bmesh.ops.delete(bm,geom=remove+print_lines,context='VERTS')


def _furniture(room):
    for o in room.sc.objects:
        chair=o.name.startswith('阅读椅 3 ×')
        if not (chair or o.name.startswith('室内散尾葵 ×')):continue
        to_room = room.world.inverted() @ o.matrix_world
        inv=to_room.inverted()
        for v in o.data.vertices:
            x,y,z=to_room @ v.co
            if chair and 14.2<x<14.51 and abs(z-.017)<.003:
                v.co=inv @ Vector((x,y+_MID,z))
            if not chair and abs(x-17.173)<.01 and abs(abs(y)-14.472)<.01:
                v.co=inv @ Vector((14.238,_MID+(12.523 if y>0 else -12.523),z))
        o.data.update()


def _quad(d,mat,points):
    i=len(d.vertices)
    d.vertices.extend(points)
    d.face(mat,[i,i+1,i+2,i+3])


def _exhibition(room):
    # Original decorative vignettes for the existing 丹青 and 器物
    # banners. Leave the woodgrain motif on 木作. No dated show names.
    d=room.detail('展旗 · 水墨和瓷器')
    clay=_finish('oat',room.tag+'青釉',(.172,.289,.302),.74)
    haze=_finish('oat',room.tag+'云灰',(.489,.432,.421),.82)
    ink=_finish('oat',room.tag+'烟墨',(.185,.138,.153),.815)
    silk=_finish('oat',room.tag+'素绢',(.68,.545,.412),.762)
    def flag(j,s):
        return _MID+s*(7.857+.854*(9.438+j*2.422-8.257))
    for s in (-1,1):
        y=flag(1,s)
        for j,mat in enumerate((haze,clay,ink)):
            x=_BANNERS+.003+.002*j
            def ridge(u):
                z=8.688-j*1.303+.62*sin(3*u*s+1.93*j)
                return z+.16*sin(8.4*u+j*.816)+.049*cos(26.3*u)
            for i in range(32):
                u=-1.003+2.006*i/32
                v=u+2.006/32
                _quad(d,mat,[(x,y+u,4.068),(x,y+v,4.068),(x,y+v,ridge(v)),(x,y+u,ridge(u))])
        d.spindle('sienna',(_BANNERS+.001,y+s*.566,9.52),(1,0,0),[(0,.193),(.002,.193)],24)
        y=flag(2,s)
        x=_BANNERS+.003
        profile=[(.477,4.427),(.46,4.619),(.726,5.891),(.777,6.537),
                 (.699,7.09),(.242,7.612),(.203,7.846),(.227,8.883),(.367,9.066)]
        if s<0:
            profile=[(.511,4.71),(.528,4.879),(.79,5.261),(.836,6.225),
                     (.797,6.683),(.683,7.114),(.45,7.338),(.428,7.638),(.491,7.761)]
        for (a,z),(b,w) in zip(profile,profile[1:]):
            _quad(d,silk if s>0 else haze,[(x,y-a,z),(x,y+a,z),(x,y+b,w),(x,y-b,w)])
        for j in range(2):
            d.box(ink,(x+.002,y,5.844+j*.104),(.002,1.405,.03))
        for j in range(3):
            u=flag(j,s)
            for t in (-1,1):
                d.box('steel',(_BANNERS-.012,u+.762*t,14.521),(.014,.015,.172))
        # Recessed glazing and mullions behind each suspended set.
        k=_MID+11.002*s
        d.box('window',(7.079,k,1.271),(.063,6.211,2.568))
        for j in range(5):
            d.box('steel',(7.141,k+(j-2)*1.548,1.271),(.069,.047,2.559))
    room.finish(d)


def _stair_sides(room):
    d=room.detail('木质梯侧 · 白色挑廊')
    maple=_finish('oat',room.tag+'浅枫木',(.576,.314,.141),.48)
    rim=_finish('oat',room.tag+'木作收口',(.349,.169,.083),.446)
    for side in (-1,1):
        def sidewall(x):
            t=(x+33.519)/56.498
            return _MID + side*(2.641+3.414*sin(t*pi)**.825)
        # Upper cheek and lower return at the passageway. The stair
        # continues through an opening at x=4.31...7.79 on level two.
        for a,b,z0,z1,n in ((6.405,15.941,4.186,15.135,37),
                             (6.899,17.342,.003,4.189,40)):
            for j in range(n):
                lo=a+(b-a)*j/n
                hi=a+(b-a)*(j+1)/n
                y0,y1=sidewall(lo),sidewall(hi)
                angle=atan2(y1-y0,hi-lo)
                rot=Matrix.Rotation(angle,3,'Z')
                length=(hi-lo)/cos(angle)
                x,y=(lo+hi)/2,(y0+y1)/2
                d.box(maple,(x,y,(z0+z1)*.5),(length+.003,.159,z1-z0),rot)
                d.box(rim,(hi,y1,(z0+z1)*.5),(.012,.166,z1-z0-.024),rot)
            d.box(maple,(b,sidewall(b),(z0+z1)*.5),(.041,.191,z1-z0))
        for j in range(7):
            a=15.938+.201*j
            b=a+.201
            y0,y1=sidewall(a),sidewall(b)
            d.box(maple,((a+b)/2,(y0+y1)/2,4.198),(.21,.203,.043),
                  Matrix.Rotation(atan2(y1-y0,b-a),3,'Z'))
        # White fascias have solid soffits, shadow reveals and a dark
        # glazed recess beyond. Keep the centre of each landing open.
        for floor in (4.672,9.432):
            y=_MID+side*6.605
            d.box('white',(9.324,y,floor-.232),(5.949,3.174,.398))
            d.box('whitepanel',(12.246,y,floor+.792),(.284,3.208,2.497))
            d.box('white',(12.388,y,floor+.796),(.048,3.145,2.428))
            d.box('iron',(12.309,y,floor+2.057),(.161,3.19,.042))
            d.box('steel',(12.244,y,floor+2.113),(.062,3.174,.049))
            d.box('window3',(6.53,y,floor+3.071),(.106,2.987,2.415))
            for j in range(4):
                d.box('bronze',(6.606,y+(j-1.5)*.713,floor+3.071),(.061,.037,2.415))
            for x in (8.033,11.361):
                for u in (-.708,.708):
                    d.spindle('bronze',(x,y+u,floor-.412),(0,0,-1),[(0,.106),(.039,.091)],12)
                    d.spindle('lantern',(x,y+u,floor-.446),(0,0,-1),[(0,.068),(.011,.064)],12)
        # Sleeve and flush shadow gap bound each cylindrical shaft.
        for x in (_FRONT,_BACK):
            y=_MID+side*8.137
            d.spindle('joint',(x,y,0),(0,0,1),[(.002,.488),(.073,.488),(.087,.466)],32)
            d.spindle('iron',(x,y,14.47),(0,0,1),[(0,.471),(.056,.54),(.136,.54)],32)
        # Brass caps on the paired handrails, clear of the central walk.
        for s in (-1,1):
            y=_MID+2.711*side+1.166*s
            d.rod('agedbronze',(17.974,y,1.078),(17.974,y,.825),.033)
        for j in range(29):
            z=(j+1)*4.672/29
            x=17.974-j*10.18/29
            d.box('steel',(x-.054,_MID+side*2.711,z+.003),(.021,2.184,.006))
    # A slim, freestanding visitor panel visible under the first landing.
    d.box('steel',(8.836,_MID,.036),(.399,.513,.062))
    d.box('whitepanel',(8.836,_MID,.756),(.103,.462,1.409))
    d.box('paper',(8.895,_MID,.834),(.026,.441,1.223))
    d.box('agedbronze',(8.912,_MID,1.28),(.013,.282,.054))
    room.finish(d,.003)
    g=Skin(bpy.data.materials[maple])
    grain=g.noise(g.vec('MULTIPLY',g.p,(49.,37.,2.8)),1.,3.35,'Sliced maple',.243)
    wide=g.noise(g.vec('MULTIPLY',g.p,(7.74,9.322,1.08)),1.,3.5,'Veneer tone',.269)
    face=g.mult((.576,.314,.141),g.band(grain,.189,.796,.829,1.102))
    g.set('Base Color',g.mult(face,g.band(wide,.242,.718,.877,1.106)))
    g.set('Coat Weight',.089)
    g.set('Coat Roughness',g.band(wide,.23,.756,.315,.432))
    g.arrange()


def _ceiling(room):
    d=room.detail('中庭 · 折面灯槽')
    graphite=_finish('oat',room.tag+'中庭铝板',(.207,.209,.219),.395)
    for j in range(12):
        x=-31.637+j*4.031
        w=2.641+3.414*sin(pi*(x+33.519)/56.498)**.825
        for s in (-1,1):
            # Broke-back returns behind the original central light line.
            # The apertures above the downlights follow the tapered void.
            def p(dx,u,z):
                return x+dx,_MID+s*u,z
            upper=[p(-1.978,.303,21.668),p(1.978,.303,21.668),
                   p(1.978,w*.975,20.191),p(-1.978,w*.975,20.191)]
            lower=[p(-.669,w*.514,20.368),p(.669,w*.514,20.368),
                   p(.669,w*.769,20.102),p(-.669,w*.769,20.102)]
            for i in range(4):
                k=(i+1)%4
                ring=[upper[i],lower[i],lower[k],upper[k]]
                _quad(d,graphite,ring[::s])
            _quad(d,'charcoal',lower[::-s])
            d.spindle('iron',p(0,w*.64,20.496),(0,0,-1),[(0,.118),(.471,.118)],12)
    room.finish(d)


def _museum_skin(room):
    # Stone darkens towards the moving reflection. Retain the packed
    # concrete scan and joints rather than masking them with a mirror.
    s=Skin(bpy.data.materials['hardfloor'])
    tile=s.noise(s.p,.697,3.2,'Honed paving',.234)
    gloss=s.noise(s.vec('MULTIPLY',s.p,(2.37,8.93,1.)),1.,3.26,'Buffing',.322)
    color=s.mult(s.upstream(s.bs,'Base Color'),(.463,.531,.649))
    s.set('Base Color',s.mult(color,s.band(tile,.228,.731,.876,1.102)))
    s.set('Roughness',s.mix(s.upstream(s.bs,'Roughness'),s.band(gloss,.193,.814,.175,.321),.756))
    s.set('Coat Weight',s.band(tile,.243,.731,.152,.263))
    s.set('Coat Roughness',s.band(gloss,.161,.847,.176,.295))
    for node in s.n.ns:
        if node.type=='BUMP':node.inputs['Distance'].default_value*=.508
    s.arrange()
    _tint('concrete',(.481,.563,.669))
    _tint('oak',(1.167,1.291,1.323))
    _tint('oat',(1.048,1.322,1.689))
    # The high lights over the museum entrances are considerably more
    # transparent than the solar control glazing in the upper galleries.
    walls=room.sc.objects['钢柱与包石列柱 | 南向水庭']
    glass=bpy.data.materials['darkglazing'].copy()
    glass.name=room.tag+'入口夹层玻璃'
    s=Skin(glass)
    blend=next(n for n in s.n.ns if n.type=='MIX_SHADER')
    s.C(blend,0,s.band(s.upstream(blend,0),.092,.174,.397,.524))
    s.set('Base Color',s.mult(s.upstream(s.bs,'Base Color'),(1.264,1.553,1.598)))
    s.arrange()
    slots=walls.data.materials
    slots[slots.find('darkglazing')]=glass
    for o in room.sc.objects:
        if o.type!='LIGHT':continue
        if '艺博 | 玻璃幕墙散射光' in o.name:
            o.data.energy*=1.441
            o.data.color=(.572,.777,1.)
        elif '艺博 | 天井漫光' in o.name:
            o.data.energy*=1.237
        elif '艺博 | 梯侧洗墙' in o.name:
            o.data.energy*=1.172
    # Reflected fill for the sloping ceiling, inside the open roof slot.
    for x in (-9.14,2.93,10.157):
        practical(room.sc,room.tag+'中庭天井反射',room.point(x,_MID,16.547),
                  room.point(x-.231,_MID,21.333),(.889,.913,1.),91.,3.725,4.475)


def _museum(room):
    room.edit('展厅与挑空 | 可步行层板',_atrium_bays)
    room.edit('总序厅 | 服务台、展讯和柱廊',_foyer)
    _furniture(room)
    _exhibition(room)
    _stair_sides(room)
    _ceiling(room)
    _museum_skin(room)


def add(sc,cam,spec):
    if spec['key']=='I02':
        room = Room(sc,spec,(-.043,15.266,2.863),(.007,-7.177,10.234))
        _newhall(room)
    else:
        assert spec['key']=='I04'
        room = Room(sc,spec,(30.779,1.834,1.691),(-13.11,1.84,3.778))
        _museum(room)
    print('ARTS_IN9',[(o.name,len(o.data.vertices)) for o in sc.objects
                       if o.name.startswith(room.tag) and o.type=='MESH'],flush=True)
