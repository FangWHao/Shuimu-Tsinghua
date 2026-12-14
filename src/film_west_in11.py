"""WestBasket low push. Local origin is court centre at finished floor height.

Parquet and crash pads follow checks/westgym_westGame5,6. Keep the old
balcony, four baskets, score and eight motto banners in the original set.
"""
from math import ceil, cos, exp, pi, sin, sqrt
from random import Random
import bpy
import bmesh
from mathutils import Matrix, Vector
from film_chamber8 import Skin
from film_arts_in9 import Room


FLOOR = '前馆 | 篮球场与细拼木地板'
KIT = '前馆 | 高窗绒帘、旧暖气与运动器具'
DECK = '空中跑廊 | 80 码环道与铁旋梯'
TOP = -.0012


def _solid(name, color, rough, glow=0.):
    mat = bpy.data.materials.new('西体 · '+name)
    mat.use_nodes = True
    bs = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value = (*color,1.)
    bs.inputs['Roughness'].default_value = rough
    if glow:
        bs.inputs['Emission Color'].default_value = (*color,1.)
        bs.inputs['Emission Strength'].default_value = glow
    return mat


def _polish(room, direction):
    """Continuous coat over the two grain directions and the old court lines."""
    mat = bpy.data.materials['sportwood' if direction else 'lines'].copy()
    mat.name = '西体 · ' + {-1:'斜纹甲',1:'斜纹乙',0:'场线'}[direction]
    s = Skin(mat)
    m,b,v = s.math,s.band,s.vec
    col = s.upstream(s.bs,'Base Color')
    if direction:
        # Bypass the straight procedural board joints in the donor shader.
        if col.node.type == 'MIX_RGB' and s.upstream(col.node,2).node.type == 'TEX_BRICK':
            col = s.upstream(col.node,1)
        for node in s.n.ns:
            if node.type == 'NORMAL_MAP':
                node.inputs['Strength'].default_value *= .32
            elif node.type == 'BUMP':
                node.inputs['Distance'].default_value *= .42
        island = s.p.node.outputs['Random Per Island']
        ash = s.mix(s.mult(col,(1.04,1.16,.97)),(.594,.343,.105),.44)
        col = s.mult(ash,b(island,0.,1.,.869+.054*direction,1.122+.054*direction))
    # Local wear around the free throws and the paint merges into the court.
    xyz = v('SUBTRACT',s.p,tuple(room.origin))
    x = v('DOT_PRODUCT',xyz,tuple(room.rot.col[0])).node.outputs['Value']
    y = v('DOT_PRODUCT',xyz,tuple(room.rot.col[1])).node.outputs['Value']
    key = m('SUBTRACT',m('ABSOLUTE',x),8.2)
    r = m('SQRT',m('MULTIPLY_ADD',key,key,m('MULTIPLY',y,y)))
    use = m('MAXIMUM',b(r,1.15,3.64,.89,.04),
            m('MULTIPLY',b(key,.73,2.84),b(m('ABSOLUTE',y),1.1,3.27,.86,0.)))
    shoe = s.noise(s.p,4.63,3.45,'Footwork along the lane',.43)
    wear = m('MULTIPLY',use,b(shoe,.424,.754,.024,.82))
    sweep = s.noise(v('MULTIPLY',s.p,(2.63,.396,1.)),1.,3.15,'Buffed varnish',.27)
    tint = (.909,.92,.929) if direction else (.754,.704,.618)
    s.set('Base Color',s.mult(col,tint,wear))
    s.set('Coat Weight',b(sweep,.246,.78,.498,.281))
    s.set('Coat Roughness',m('MULTIPLY_ADD',wear,.11,b(sweep,.239,.748,.162,.265)))
    s.set('Roughness',m('MULTIPLY_ADD',wear,.124,b(sweep,.239,.748,.256,.37)))
    s.arrange()
    return mat


def _clip(poly, axis, sign, extent):
    out = []
    a = poly[-1]
    for b in poly:
        u,v = a[axis]*sign-extent,b[axis]*sign-extent
        if u*v < 0:
            f = u/(u-v)
            out.append((a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])))
        if v <= 0:
            out.append(b)
        a = b
    return out


def _parquet(room):
    floor = room.sc.objects[FLOOR]
    me = floor.data
    paint = me.materials.find('lines')
    # Preserve all original markings, including the tiny differences in
    # height at crossings. Leave 0.45–0.93 mm above the new parquet.
    z0 = room.origin.z - floor.matrix_world.translation.z
    for i in {i for f in me.polygons if f.material_index==paint for i in f.vertices}:
        point = me.vertices[i].co
        point.z = z0 + TOP + .00045 + (point.z-z0+.0017)*.12
    me.materials[paint] = _polish(room,0)
    me.materials[me.materials.find('sportwood')] = _solid('榫缝',(.286,.139,.055),.441)
    me.update()

    # Two complementary lattices. The board size comes from the rear hall.
    w,g,s = .0874,.00041,sqrt(.5)
    length = 5*w
    a,b = 16.323,8.409
    nx,ny = ceil((a+length)/(2*s*length)),ceil((b+length)/(2*s*w))
    verts,polys,uv = [],[],[]
    rng = Random(19190503)
    for i,(du,dv) in enumerate(((length,w),(w,length))):
        for j in range(-nx,nx+1):
            x = (2*j+i)*s*length
            if x>a or x+s*(length+w)<-a:
                continue
            for k in range(-ny,ny+1):
                y = (2*k*w-i*length)*s
                if y+s*dv<-b or y-s*du>b:
                    continue
                points = [(x+s*(u+v),y+s*(v-u)) for u,v in
                          ((g,g),(du-g,g),(du-g,dv-g),(g,dv-g))]
                if x<-a or x+s*(du+dv)>a or y+s*dv>b or y-s*du<-b:
                    for axis,sign,edge in ((0,-1,a),(0,1,a),(1,-1,b),(1,1,b)):
                        points = _clip(points,axis,sign,edge)
                        if len(points)<3:
                            break
                    if len(points)<3:
                        continue
                first = len(verts)
                polys.append(tuple(range(first,first+len(points))))
                # Sample across the grain away from the conspicuous centre knot.
                u0 = rng.uniform(.035,1.104) if rng.random()<.5 else rng.uniform(1.81,2.76)
                v0 = rng.uniform(.06,2.41)
                for px,py in points:
                    verts.append((px,py,TOP))
                    u,v = s*((px-x)-(py-y)),s*((px-x)+(py-y))
                    uv.extend((u0+u,v0+v) if i else (u0-v,v0+u))
        if not i:
            half = len(polys)
    me = bpy.data.meshes.new(room.tag+'前馆人字拼木地板')
    me.from_pydata(verts,[],polys)
    me.materials.append(_polish(room,-1))
    me.materials.append(_polish(room,1))
    me.polygons.foreach_set('material_index',[0]*half+[1]*(len(polys)-half))
    me.uv_layers.new(name='Metric UV').data.foreach_set('uv',uv)
    me.update()
    ob = bpy.data.objects.new(me.name,me)
    room.sc.collection.objects.link(ob)
    ob.matrix_world = room.world
    return len(polys)


def _gallery(room):
    d = room.detail('跑廊铁脚与球架拉索')
    # Align to the existing eight-sided iron castings, including the bends.
    ob = room.sc.objects[DECK]
    local = room.world.inverted() @ ob.matrix_world
    feet = [local @ v.co for v in ob.data.vertices
            if abs((local @ v.co).z-3.517)<.0001]
    assert len(feet)==35*8
    for i in range(0,len(feet),8):
        c = sum(feet[i:i+8],Vector())/8
        if c.x < (-9.5 if c.y>0 else -5.5):
            continue
        r = Vector((c.x-min(7.38,max(-7.38,c.x)),c.y-min(.61,max(-.61,c.y)),0))
        center = c - r.normalized()*.052
        d.spindle('iron',center,(0,0,1),
                  [(-.002,.012),(.139,.061),(.159,.064),(.165,.057),(.174,.033)],8)
    # The original nets hang from real rings. Add support below the glass
    # and the slender ties up to the rail, leaving each net and board clear.
    for x,y,a in ((12.425,0,-pi/2),(0,5.653,0.),(0,-5.653,pi)):
        rot = Matrix.Rotation(a,3,'Z')
        def pt(u,v,z):
            return Vector((x,y,.003)) + rot @ Vector((u,v,z))
        for t in (-.659,.659):
            d.box('iron',pt(t,.659,3.104),(.044,.488,.044),rot)
            d.box('iron',pt(t,.864,3.313),(.045,.047,.437),rot)
            d.box('iron',pt(t,.856,3.482),(.131,.178,.024),rot)
            d.rod('steel',pt(t,.447,3.953),pt(t,.762,4.874),.005)
            d.rod('steel',pt(t,.447,3.953),pt(t,.475,4.034),.012)
    room.finish(d,.0024)


def _wall_fixtures(room):
    sign = _solid('出口灯面',(.005,.138,.053),.29,.994).name
    glyph = _solid('出口灯标',(.265,.875,.623),.285,2.13).name
    d = room.detail('木踢脚、门楣与疏散灯')
    # Wall position, yaw, visible runs of skirting and the clear openings.
    for x,y,a,runs,openings in (
        (0,8.39,0.,[(-10.75,-1.23),(1.23,10.75),(12.27,16.295)],
         [(0,2.684,2.46),(11.512,2.684,1.514)]),
        (0,-8.39,pi,[(-16.295,-1.017),(1.017,8.)],[(0,2.801,2.034)]),
        (16.296,0,-pi/2,[(-8.39,-6.621),(-4.981,8.39)],[(-5.801,2.588,1.64)])):
        turn = Matrix.Rotation(a,3,'Z')
        def pt(u,v,z):
            return Vector((x,y,0)) + turn @ Vector((u,-v,z))
        def box(m,u,v,z,w,t,h):
            d.box(m,pt(u,v,z),(w,t,h),turn)
        for lo,hi in runs:
            box('agedoak',(lo+hi)*.5,.011,.034,hi-lo,.023,.071)
            box('wood',(lo+hi)*.5,.014,.073,hi-lo,.029,.01)
        for u,height,width in openings:
            h = height+.284
            box('agedoak',u,.014,height+.011,width+.046,.03,.028)
            box('iron',u,.029,h,.46,.062,.185)
            box(sign,u,.062,h,.421,.007,.149)
            d.rod('paint_c7c0ad',pt(u,.014,h+.089),pt(u,.014,3.502),.011)
            box('paint_c7c0ad',u,.02,h+.154,.079,.048,.067)
            # A small backlit doorway and running figure, no invented text.
            for offset in (-.052,.052):
                box(glyph,u+offset,.066,h,.009,.004,.111)
            box(glyph,u,.066,h+.051,.106,.004,.01)
            d.rod(glyph,pt(u+.018,.066,h+.028),pt(u+.018,.071,h+.028),.011)
            for u0,z0,u1,z1 in ((.013,.014,-.012,-.011),(-.012,-.01,-.036,-.034),
                                (-.01,-.01,.017,-.022),(.017,-.022,.007,-.045),
                                (.01,.011,.034,-.004),(-.013,.012,-.03,.003)):
                d.rod(glyph,pt(u+u0,.068,h+z0),pt(u+u1,.068,h+z1),.006)
    room.finish(d,.0017)


def _vinyl(base, title):
    mat = bpy.data.materials[base].copy()
    mat.name = '西体 · '+title
    s = Skin(mat)
    for node in s.n.ns:
        if node.type == 'BUMP':
            node.inputs['Distance'].default_value *= .117
    fold = s.noise(s.vec('MULTIPLY',s.p,(4.25,4.13,8.4)),1.,2.8,'Vinyl under tension',.47)
    col = s.upstream(s.bs,'Base Color')
    s.set('Base Color',s.mix(s.mult(col,(1.018,.826,1.04)),(.455,.022,.02),.34))
    s.set('Sheen Weight',s.band(fold,.27,.73,.071,.016))
    s.set('Roughness',s.band(fold,.234,.754,.368,.567))
    s.set('Coat Weight',.22)
    s.set('Coat Roughness',s.band(fold,.25,.73,.18,.33))
    s.micro(fold,.0087,.377)
    s.arrange()
    return mat


def _pads(room):
    # Only the two far rectangular blocks are replaced. Column pads only
    # need to meet the boards. Do not transform the adjoining banner mesh.
    ob = room.sc.objects[KIT]
    me = ob.data
    local = room.world.inverted() @ ob.matrix_world
    bm = bmesh.new()
    try:
        bm.from_mesh(me)
        def verts(k):
            slot = me.materials.find(k)
            return {v for f in bm.faces if f.material_index==slot for v in f.verts}
        boxes = [v for v in verts('fabric_b13626') if (local @ v.co).x > 16.]
        assert len(boxes)==16
        bmesh.ops.delete(bm,geom=boxes,context='VERTS')
        for v in verts('fabric_9e3426'):
            v.co.z += TOP-.0065
        bm.to_mesh(me)
    finally:
        bm.free()
    me.materials[me.materials.find('fabric_9e3426')] = _vinyl('fabric_9e3426','立柱软包')
    me.update()
    m = _vinyl('fabric_b13626','折垫面层').name
    d = room.detail('靠墙折垫')
    for center,h,phase,lean in ((1.419,2.048,1.72,.093),(-2.757,2.031,5.43,.126)):
        # The bottom seam rests on the floor and the back leans against
        # brick. Slightly draw in the two folds, fading to the corners.
        rows = [0,.005,.014]+[h*j/49 for j in range(1,49)]+[h-.014,h-.005,h]
        cuts = [h/3,2*h/3]
        for cut in cuts:
            rows.extend(cut+dz for dz in (-.026,-.009,0.,.009,.026))
        old = None
        for z in sorted(rows):
            t = z/h
            edge = .018*exp(-min(z,h-z)*113)
            back = 16.2976-lean*(1.-t)-edge
            front = back-.167+2*edge
            a = .692-edge
            y0 = center+.021*t*sin(phase)
            hollow = sum(.016*exp(-((z-c)/.017)**2) for c in cuts)
            ring = [(front+.022,a),(front+.006,a-.006)]
            for j in range(33):
                f = 1.-j/16.
                ripple = .006*sin(11*f+4*z+phase)+.004*sin(5*f-14*z+phase)
                sag = sin(pi*t)**.4 * (1.-f*f)**.59
                ring.append((front+(hollow+ripple-.011)*sag,f*(a-.022)))
            ring.extend([(front+.006,-a+.006),(front+.022,-a),
                        (back-.022,-a),(back-.006,-a+.006),(back,-a+.022),
                        (back,a-.022),(back-.006,a-.006),(back-.022,a)])
            start = len(d.vertices)
            d.vertices.extend((x,y+y0,TOP+z) for x,y in ring)
            n = len(ring)
            if old is None:
                d.face(m,list(reversed(range(start,start+n))))
            else:
                for j in range(n):
                    k = (j+1)%n
                    d.face(m,[old+j,old+k,start+k,start+j],True)
            old = start
        d.face(m,list(range(old,old+n)))
    room.finish(d)


def _hall(room):
    # A little cooler at the white gallery fascia under the roof lights.
    # Leave the warm lamp housings, curtains, lettering and roof glazing.
    copies = {}
    for ob in room.sc.objects:
        if ob.type == 'LIGHT' and '西体 | 球场吊灯' in ob.name:
            ob.data.color = (1.,.957,.884)
        if ob.type != 'MESH' or not (ob.name.startswith('前馆 |') or ob.name==DECK):
            continue
        for i,m in enumerate(ob.data.materials):
            key = m.name
            if key not in ('hallbrick','whitepanel','plaster'):
                continue
            if key not in copies:
                copies[key] = new = m.copy()
                new.name = '西体 · '+key
                s = Skin(new)
                col = s.upstream(s.bs,'Base Color')
                if key=='hallbrick':
                    patch = s.noise(s.p,.49,3.2,'Slight variation between brick courses',.18)
                    col = s.mult(s.mix(col,(.194,.157,.137),.145),s.band(patch,.21,.77,.898,1.061))
                else:
                    col = s.mult(col,(.979,1.017,1.088))
                s.set('Base Color',col)
                s.arrange()
            ob.data.materials[i] = copies[key]


def add(sc,cam,spec):
    if spec['key']!='I10' or sc.get('west_in11'):
        return
    room = Room(sc,spec,(-14.467,-5.351,1.598),(.284,.408,3.098))
    boards = _parquet(room)
    _gallery(room)
    _wall_fixtures(room)
    _pads(room)
    _hall(room)
    sc['west_in11'] = 1
    print('WEST_IN11',boards,'parquet boards',flush=True)
