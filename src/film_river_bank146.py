"""D03, Wanquan stream past the willow walk in ReedBrook.

The selected 61–156 see roughly 18 m of rail. Use the stone facing,
slightly battered foot and arrested Ginkgo litter in
refs/research/aqua_hall/13.jpg as a guide to the finish. Leaf colours
and the shaded side use aqua_leaf/10.jpg and aqua_hall/29.jpg.
The upper rail, coping, wet datum, drainage outlets, boulder scans and
the course of the river remain as placed. Dimensions are visual estimates.
"""
from math import sin, cos, exp, pi, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

from film_academy_finish import Surface, _layout
from film_river_birds146 import swimmers, _buffer


W = -.687
START = Vector((-274., -165., 0.))
NEAR = {'ashlar', 'boulder', 'riverRun'}
STONE = tuple('aqua_'+x+'_ashlar' for x in ('9a9083', 'a69c8e', '8e877c', '969182', '8c867e'))
SLIP = 'aqua_7b756e_ashlar'
LEAVES = tuple('aqua_'+x+'_drift' for x in ('e9bc45', 'bf8327', 'd09828', 'f2cb62', 'b58932',
                                            '975229', '724823', '866622', '8c7c35'))
PETIOLE = 'aqua_6b4823_drift'
WET = 'aqua_364432_meniscus'
CANE = 'aqua_593d28_twig'


def _matrix(obj, index):
    fields = obj.data.attributes
    return obj.matrix_world @ Matrix.LocRotScale(obj.data.vertices[index].co,
                Euler(fields['rot'].data[index].vector), fields['size'].data[index].vector)


def _instances(sc):
    """The original placement coordinates are metric, in small GN clouds."""
    proto = {o['asset']: o for o in sc.objects if o.type=='MESH' and
             o.get('asset') and o.data.polygons}
    for ob in sc.objects:
        asset = ob.get('asset', '')
        kind = asset.rstrip('0123456789')
        if (kind not in NEAR or ob.hide_render or not ob.get('instance_count')
                or asset not in proto):
            continue
        for j,v in enumerate(ob.data.vertices):
            x,y,_ = ob.matrix_world @ v.co
            if -306.8 < x < -263.37 and -175.6 < y < -159.97:
                yield kind, ob, j, proto[asset], _matrix(ob,j)


class Geometry:
    """Collect small details in one mesh per type, in nearby coordinates."""
    def __init__(self):
        self.v, self.p, self.f, self.sm = [], [], [], []
        self.materials = {}
        self.count = 0

    def pts(self, points):
        i = len(self.v)
        self.v.extend(points)
        return i

    def face(self, indices, material, smooth=False):
        if material not in self.materials:
            self.materials[material] = len(self.materials)
        self.p.append(self.materials[material])
        self.sm.append(smooth)
        self.f.append(indices)

    def pipe(self, points, radii, mat=CANE, n=5):
        last = None
        for j, (p,r) in enumerate(zip(points,radii)):
            normal = (points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized()
            if last is None:
                tang = normal.orthogonal().normalized()
            else:
                tang = (tang-normal*normal.dot(tang)).normalized()
            axis = normal.cross(tang)
            ring = self.pts(p+(tang*cos(tau*i/n)+axis*sin(tau*i/n))*r for i in range(n))
            if last is not None:
                for i in range(n):
                    k = (i+1)%n
                    self.face((last+i,last+k,ring+k,ring+i),mat,True)
            last = ring

    def link(self, sc, text):
        if not self.v:
            return 0
        label = '校河 · '+text
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(self.v, [], self.f)
        for code in self.materials:
            mesh.materials.append(bpy.data.materials[code])
        mesh.polygons.foreach_set('material_index', np.asarray(self.p, dtype='i4'))
        mesh.polygons.foreach_set('use_smooth', np.asarray(self.sm, dtype=bool))
        mesh.update()
        ob = bpy.data.objects.new(label, mesh)
        sc.collection.objects.link(ob)
        ob.location = START
        ob['bank146'] = text
        return len(mesh.polygons)


def _near(T):
    matrix = T.copy()
    matrix.translation -= START
    return matrix


def _stitch(geo, rings, mat):
    """Back outline in increasing X/Z order. +Y faces the channel."""
    n = len(rings[0])
    last = None
    for vertices in rings:
        k = geo.pts(vertices)
        if last is None:
            geo.face(tuple(range(k,k+n)),mat)
        else:
            for i in range(n):
                j = (i+1)%n
                geo.face((last+i,k+i,k+j,last+j),mat)
        last = k
    geo.face(tuple(range(last+n-1,last-1,-1)),mat)
    geo.count += 1


def _halfplane(poly, a,b,c):
    """Clip one of the irregular stone beds at the perpendicular bisector."""
    pts = []
    x,z = poly[-1]
    u = x*a+z*b-c
    for xx,zz in poly:
        v = xx*a+zz*b-c
        if (u>0.)!=(v>0.):
            d = u/(u-v)
            pts.append((x+(xx-x)*d,z+(zz-z)*d))
        if v<=0.:
            pts.append((xx,zz))
        x,z,u = xx,zz,v
    return pts


def _rubble(out, T, panel, rng):
    """Piecework in the two courses below the coping.

    Construct individual lightly chipped facets and inset the arrises.
    The backing stones remain visible as mortar. A real projecting collar
    on the drainage variant needs clearance in its front course.
    """
    U = rng.uniform
    T = _near(T)
    mesh = panel.data
    reach = 3.629*.5
    outlet = [p.center.copy() for p in mesh.polygons
              if mesh.materials[p.material_index].name=='aqua_171815_ashlar']
    drain = sum(outlet,Vector((0.,0.,0.)))/len(outlet) if outlet else None
    # Slightly elongated stones. Staggering and the occasional large
    # fieldstone keep the joints from forming straight horizontal lines.
    points = []
    for j in range(300):
        x,z = U(-reach+.023, reach-.023), U(-.482, -.069)
        d = U(.114,.181)
        if all(((x-xx)*.731)**2+(z-zz)**2 > ((d+dd)*.5)**2 for xx,zz,dd in points):
            points.append((x,z,d))
    for cx,cz,spacing in points:
        poly = [(-reach,-.509),(reach,-.509),(reach,-.041),(-reach,-.041)]
        for x,z,_ in points:
            if (cx,cz)==(x,z):
                continue
            a,b = (x-cx)*(.731**2),z-cz
            poly = _halfplane(poly,a,b,.5*(a*(x+cx)+b*(z+cz)))
        poly = [(x,z) for i,(x,z) in enumerate(poly)
                if (x-poly[i-1][0])**2+(z-poly[i-1][1])**2>.000083]
        if len(poly)<3:
            continue
        cx = sum(a for a,_ in poly)/len(poly)
        cz = sum(b for _,b in poly)/len(poly)
        if drain is not None:
            # Leave the original weep and its lower rivulet exposed.
            if (abs(cx-drain.x)<.11 and abs(cz-drain.z)<.112 or
                any((x-drain.x)**2+(z-drain.z)**2<.078**2 for x,z in poly)):
                continue
        edges = []
        for i,(x,z) in enumerate(poly):
            a,b = poly[i-1]
            c,d = poly[(i+1)%len(poly)]
            if rng.random()<.712 and min((a-x)**2+(b-z)**2,(c-x)**2+(d-z)**2)>.0053:
                f = U(.047,.163)
                edges.append((x+(a-x)*f, z+(b-z)*f))
                f = U(.061,.197)
                edges.append((x+(c-x)*f, z+(d-z)*f))
            else:
                edges.append((x,z))
        depth = U(.079,.091)
        grade = U(-.031,.032)
        slant = U(-.052,.03)
        # Each cut face is planar. Its tilt is independent of its neighbours.
        def ring(inset, offset):
            result = []
            for x,z in edges:
                d = ((x-cx)**2+(z-cz)**2)**.5
                u = max(.637,1.-inset/max(.001,d))
                ax,az = u*(x-cx),u*(z-cz)
                y = (depth+offset+grade*ax+slant*az) if offset>-.025 else .034
                result.append(T@Vector((cx+ax,y,cz+az)))
            return result
        joint = U(.0046,.0093)
        mat = rng.choice(STONE)
        _stitch(out, [ring(joint,-.04),ring(joint,-U(.0056,.0091)),ring(joint+U(.004,.007),0.)], mat)


def _fallen(out, origin, yaw, length, rng, fan=True, wet=False):
    """A partly split two-lobed fan or a rolled, narrow willow leaf."""
    U = rng.uniform
    a = Vector((cos(yaw),sin(yaw),0.))
    b = Vector((-a.y,a.x,0.))
    z = Vector((0.,0.,1.))
    h = U(.0036,.011) if not wet else U(.0012,.0034)
    roll = U(-.64,.87)
    delta = U(-.178,.228)
    wave = U(0.,tau)
    pigment = rng.choice(LEAVES[:7] if fan else LEAVES[3:])
    n = 12 if fan else 2
    rows = 3 if fan else 6
    def leaf(t,u):
        if fan:
            angle = u*(.941+delta)
            radius = t*(1.+.037*sin(12.*u+wave)-.157*exp(-(u/.129)**2))
            x = length*(radius*cos(angle)-.414)
            y = length*(radius*sin(angle)*.824+.088*t*t*delta)
            arch = .138*t*(1.+cos(15.3*u+wave))+.43*t**3+.093*t*(1.-abs(u))
            arch += (.197*u*u+.416*roll*u)*t
        else:
            x = length*(t-.49)
            y = length*(u*.096*(.033+sin(pi*t)**.739)+delta*t*t)
            arch = .516*t**3+.233*abs(u)*sin(pi*t)+.31*roll*sin(4.17*t)
        return a*x+b*y+z*(h*arch)
    pts = [leaf(.022+.978*j/rows,i*2./n-1.) for j in range(rows+1) for i in range(n+1)]
    lift = (-.00052 if wet else -.000076) - min(p.z for p in pts)
    base = origin+z*lift
    pos = out.pts(base+p for p in pts)
    for j in range(rows):
        for i in range(n):
            k = pos+j*(n+1)+i
            out.face((k,k+n+1,k+n+2,k+1),pigment,True)
    anchor = base+leaf(.022,0.)
    root = origin-a*((.91 if fan else .673)*length)+z*(.00017 if wet else .00048)
    out.pipe((root,anchor,base+leaf(.37,.0)),(.00051,.000441,.000126),PETIOLE,3)
    if wet:
        # One wet edge catches the sky, while the opposite edge curls up.
        previous = None
        for f in range(6):
            t = f/5.
            v = base+(leaf(1.,-.289+.884*t) if fan else leaf(.147+.739*t,-1.))
            v.z = origin.z
            outside = (a+b*(.831*t-.347)).normalized() if fan else -b
            j = out.pts((v-z*.00027,v+outside*.0019+z*.00071,v+outside*.0042-z*.00029))
            if previous is not None:
                for i in range(2):
                    out.face((previous+i,previous+i+1,j+i+1,j+i),WET,True)
            previous = j
    out.count += 1


def _toe(out, glint, litter, T, rng):
    """A damp sloping toe under the coursed wall with a ledge for debris."""
    U = rng.uniform
    T = _near(T)
    yaw = T.to_euler().z
    x = -3.629*.5
    while x < 3.629*.5-.01:
        end = min(x+U(.59,1.033),3.629*.5)
        if end > 3.629*.5-.353:
            end = 3.629*.5
        left,right = x+.0021, end-.0024
        crest,base = U(-.522,-.515),-.744
        lip,dip = U(.138,.145),U(.337,.387)
        bevel = U(.004,.0084)
        def at(z):
            return lip+dip*(crest-z)
        def ring(s,dy):
            a,b,z,h = left+s,right-s,base+s,crest-s
            outline = [(a,z+.023),(a+.016,z),(b-.014,z),(b,z+.017),
                       (b,h-.012),(b-.009,h),(a+.014,h),(a,h-.016)]
            return [T@Vector((xx,.031 if dy<-.04 else at(zz)+dy,zz)) for xx,zz in outline]
        _stitch(out,[ring(0.,-.1),ring(0.,-bevel),ring(bevel,0.)],SLIP)
        n = max(5,round((right-left)*61.))
        prev = None
        # The smooth meniscus returns into the water, with no vertical flap.
        for j in range(n+1):
            xx = left+(right-left)*j/n
            wave = .77+.19*sin(58.1*xx)+.114*cos(116.7*xx+1.13)
            row = glint.pts(T@Vector((xx,at(W)+dy,W+h*wave))
                            for dy,h in ((-.003,.00271),(.0003,.00203),(.0034,.00074),
                                         (.0093,.00021),(.0141,-.00081)))
            if prev is not None:
                for k in range(4):
                    glint.face((prev+k,row+k,row+k+1,prev+k+1),WET,True)
            prev = row
        # Edged drifts on a narrow ledge. Clean, exposed stretches separate
        # accumulations dropped from the canopy up the bank.
        d = .052
        while d < right-left-.054:
            xx = left+d
            wx = (T@Vector((xx,lip,crest))).x
            fill = .571+.352*sin(2.11*wx-.72)+.216*sin(5.331*wx)+.331*cos(8.116*wx)
            if rng.random() < fill:
                yy = U(.099,.111)
                loc = T@Vector((xx,yy,crest))
                ang = yaw+U(-.74,.81)+rng.choice((.0,pi))
                _fallen(litter,loc,ang,U(.026,.043),rng,True)
                if rng.random() < .31:
                    loc = T@Vector((xx+U(.014,.041),yy+.009,crest))
                    _fallen(litter,loc,ang+U(1.31,4.74),U(.021,.037),rng,True)
            d += U(.022,.064)
        # Floaters pinned by the rip-rap. Do not place them far enough
        # out to cross the two swimmers or their paddle strokes.
        d = .048
        while d < right-left-.068:
            xx = left+d
            wx = (T@Vector((xx,lip,crest))).x
            if rng.random() < .461+.37*cos(3.26*wx)+.311*sin(1.05*wx):
                yy = at(W)+U(.04,.126)
                loc = T@Vector((xx,yy,W))
                _fallen(litter,loc,yaw+U(.0,tau),U(.027,.042),rng,True,True)
            d += U(.052,.151)
        x = end


def _cut(mesh, T):
    """Intersect the real scanned rock triangles with the level surface."""
    M = np.array(_near(T))
    p = _buffer(mesh.vertices, 'co', 3, 'f4')@M[:3,:3].T+M[:3,3]
    tri = _buffer(mesh.loop_triangles, 'vertices', 3)
    z = p[tri,2]
    tri = tri[(z.min(axis=1)<W)&(z.max(axis=1)>=W)]
    if not len(tri):
        return None
    v = p[tri]
    a,b = v,np.roll(v,-1,axis=1)
    use = (a[:,:,2]<W)!=(b[:,:,2]<W)
    v0,v1 = a[use],b[use]
    w = (W-v0[:,2])/(v1[:,2]-v0[:,2])
    ab = (v0+(v1-v0)*w[:,None]).reshape(-1,2,3)
    # Blend endpoint normals across small triangles so that the water
    # sheet follows the exposed perimeter even at the tightest crevices.
    u = _buffer(mesh.vertices, 'normal', 3, 'f4')@np.linalg.inv(M[:3,:3])
    i0,i1 = tri[use],np.roll(tri,-1,axis=1)[use]
    normal = u[i0]+(u[i1]-u[i0])*w[:,None]
    normal[:,2] = 0.
    normal /= np.maximum(np.linalg.norm(normal,axis=1)[:,None],1.e-9)
    return ab,normal.reshape(-1,2,3)


def _rockline(rim, pile, instances, rng):
    """Wet return and small rafts of stranded willow leaves in the lee."""
    U = rng.uniform
    pool, flow = [], []
    for kind, ob, j, proto, T in instances:
        if kind!='boulder' or T.translation.x < -292. or T.translation.y > -167.:
            continue
        if max(T.to_scale())<.109:
            continue
        result = _cut(proto.data,T)
        if result is None:
            continue
        ends, normal = result
        centre = np.array(T.translation-START)
        extent = np.linalg.norm(ends[:,0,:2]-centre[:2],axis=1)
        pool.extend(ends[:,0,:2])
        if max(extent)<.062:
            continue
        for (aa,bb),(m,n) in zip(ends,normal):
            if np.linalg.norm(aa-bb)<.00046 or max(m[1],n[1])<-.461:
                continue
            a,b = Vector(aa),Vector(bb)
            u,v = Vector(m),Vector(n)
            if (b-a).cross(u).z<0.:
                a,b,u,v = b,a,v,u
            if max(u.y,v.y)>.547 and (b-a).length>.003:
                flow.append((a,u))
            # Only a narrow band of contact survives at this focal length.
            def edge(x, direction):
                amp = .713+.196*sin(10.97*x.x+5.33*x.y)+.217*sin(27.7*x.y-33.41*x.x)
                return [x+direction*s+Vector((0.,0.,rise*amp)) for s,rise in
                        ((-.002,.00271),(.00067,.001716),(.0038,.000471),(.008,-.00037))]
            k = rim.pts(edge(a,u)+edge(b,v))
            for ix in range(3):
                i = k+ix
                p0,p1,p2,p3 = [rim.v[vx] for vx in (i,i+4,i+5,i+1)]
                if min((p1-p0).cross(p3-p0).z, (p3-p2).cross(p1-p2).z)>.00000007:
                    rim.face((i,i+4,i+5,i+1),WET,True)
    if not pool:
        return
    samples = np.asarray(pool)
    chosen = []
    rng.shuffle(flow)
    for a,u in flow:
        p = a+u*U(.061,.176)
        p.z = W
        x,y = p.x+START.x,p.y+START.y
        if y< -168.93+.127*(x+269.63) or y> -167.1:
            continue
        if any((p-q).length<.077 for q in chosen):
            continue
        if np.min(np.sum((samples-np.array(p[:2]))**2, axis=1)) < .063**2:
            continue
        chosen.append(p)
        fan = rng.random()<.182
        _fallen(pile,p,U(-pi,pi),U(.026,.046) if fan else U(.051,.093),rng,fan,True)
        if len(chosen)>77:
            break


def _contacts(geo, instances, sc, rng):
    """Return woody roots to actual rail/coping faces.

    Some of the growing tips of the original curtain coincided for
    several metres. Draw a few shoots into shallower pockets. Keep root
    points fixed in XYZ and let the animated leaf motion continue there.
    """
    rail = sc.objects['万泉河 | 石栏']
    dep = bpy.context.evaluated_depsgraph_get()
    rt = BVHTree.FromObject(rail,dep)
    inv = rail.matrix_world.inverted()
    lips = []
    for kind,_,_,panel,T in instances:
        if kind=='ashlar':
            lips.append((T.translation,T,T.inverted(),BVHTree.FromObject(panel,dep)))
    changed = 0
    anchored = 0
    cloud_changes = set()
    # Fixed first four stations are the only woody sections considered.
    nodes = {}
    for kind, ob, j, plant, T in instances:
        if kind!='riverRun':
            continue
        x,y,_ = T.translation
        if x < -289.6:
            continue
        if plant.name not in nodes:
            v = np.array([tuple(p.co) for p in list(plant.data.vertices[:20])])
            nodes[plant.name] = [Vector(p) for p in v.reshape(4,5,3).mean(axis=1)]
        path = nodes[plant.name]
        p = T@path[0]
        if y>-165.3:
            pockets = ((-267.78,.644),(-269.27,.471),(-271.69,.81),
                       (-274.14,.638),(-277.86,.679),(-281.77,.843))
            drop = max(exp(-((x-c)/w)**2) for c,w in pockets)
            strength = drop*rng.uniform(.32,.998)
            if strength>.094:
                size = ob.data.attributes['size'].data[j]
                size.vector = Vector((size.vector.x*(1.-strength*.184),
                                      size.vector.y*(1.-strength*.163),
                                      size.vector.z*(1.-strength*.337)))
                new = _matrix(ob,j)
                ob.data.vertices[j].co += ob.matrix_world.inverted().to_3x3()@(p-new@path[0])
                T = _matrix(ob,j)
                changed += 1
                cloud_changes.add(ob)
        if p.z>.22:
            support,rev,tree = rail.matrix_world,inv,rt
        else:
            _,support,rev,tree = min(lips,key=lambda s:(s[0]-p).length_squared)
        # The original stem may already run through a rail below the tip.
        crossed = False
        q = rev@p
        for point in path[1:]:
            new = rev@(T@point)
            if tree.ray_cast(q,new-q,(new-q).length+.001)[0] is not None:
                crossed = True
                break
            q = new
        if crossed:
            continue
        result = tree.find_nearest(rev@p,.236)
        if result[0] is None:
            continue
        foot = support@result[0]
        gap = (foot-p).length
        if gap<.0044:
            continue
        offset = (foot-p).normalized()
        start = (p-START)-offset*.004
        end = (foot-START)+offset*.0043
        bend = offset.orthogonal().normalized()
        geo.pipe((start,start.lerp(end,.422)+bend*gap*.13,end),
                 (.0041,.0051,.00627))
        anchored += 1
        if gap>.025:
            axis = (support.to_3x3()@result[1]).normalized().orthogonal().normalized()
            geo.pipe((start.lerp(end,.422)+bend*gap*.13,
                      end+axis*rng.uniform(.011,.031)),(.00287,.00117))
    for ob in cloud_changes:
        ob.data.update()
    return changed,anchored


class Autumn(Surface):
    """Optical differences across leaves in full sun and canopy shadow."""
    def leaf(self, willow):
        m,b = self.math,self.band
        nodes = self.mat.node_tree.nodes
        tr = nodes['Thin foliage • through light' if willow else 'Veiled skylight']
        mix = nodes['Body and transmission' if willow else 'Thin blade']
        base = self.upstream(mix,0)
        colour = self.upstream(tr,0)
        change = self.noise(self.vec('MULTIPLY',self.p,(.832,.687,1.179)),1.26,2,
                            'Diffused light through a shoot')
        ripe = b(change,.318,.681)
        if willow:
            _,_,z = self.split(self.p)
            age = m('MULTIPLY',ripe,b(z,1.2,6.7,1.,.223))
            self.dye((1.069,1.117,1.09))
            self.dye((1.263,1.068,.909),age)
            self.C(tr,0,self.mult(self.mult(colour,(1.137,1.156,1.097)),
                                  (1.273,1.124,.926),age))
            self.C(mix,0,m('MINIMUM',m('MULTIPLY',base,b(change,.247,.771,1.031,1.277)),.623))
        else:
            x,y,s = self.split(nodes['Rachis and anthocyanin'].outputs['Vector'])
            mature = b(s,1.184,1.913)
            rim = m('MAXIMUM',x,m('ABSOLUTE',y))
            edge = b(rim,.507,.962)
            # Shaded indents retain chlorophyll. Exposed patches go from
            # copper to wine with broad, separate patches of gold.
            dark = b(change,.296,.721,.396,.034)
            self.dye((.751,1.153,.968),dark)
            self.dye((1.161,1.072,1.034),ripe)
            blond = self.mix('a9af55','c3793d',mature)
            self.cm = self.mix(self.cm,blond,m('MULTIPLY',ripe,b(edge,.097,.994,.018,.117)))
            self.r = m('MULTIPLY',self.r,b(self.island,.143,.86,.889,1.071))
            self.C(self.bs,'Coat Weight',b(edge,.073,.965,.021,.069))
            active = m('MULTIPLY',b(edge,.031,.999,.323,.984),b(change,.27,.819,.662,1.191))
            self.C(mix,0,m('MINIMUM',m('MULTIPLY',base,m('MULTIPLY_ADD',active,.329,1.)),.621))
            hue = self.mult(self.cm,(1.706,1.792,1.271))
            self.C(tr,0,self.mix(colour,hue,.675))
        self.end()

    def rock(self):
        m,b = self.math,self.band
        z = self.split(self.p)[2]
        zup = self.split(self.p.node.outputs['Normal'])[2]
        patches = self.noise(self.p,5.16,3,'Water worn pockets',.316)
        wash = self.noise(self.vec('MULTIPLY',self.p,(1.813,1.887,.539)),
                          13.7,2,'Air side of the waterline')
        low = m('MULTIPLY_ADD',wash,.016,m('MULTIPLY_ADD',patches,.059,z))
        wetted = b(low,-.64,-.533,1.,.0)
        # In this shaded reach the upward facets see a strip of open sky.
        # Retain the scan including its micro-normal and mineral colours.
        self.dye((1.263,1.233,1.156),b(zup,-.076,.633,.31,1.))
        moss = m('MULTIPLY',b(patches,.482,.761),b(wash,.271,.677))
        moss = m('MULTIPLY',moss,b(zup,-.044,.674,.756,.193))
        self.dye((.787,1.088,.638),moss)
        sheen = m('MULTIPLY',wetted,b(wash,.196,.837,.231,.649))
        self.r = self.mix(self.r,b(patches,.267,.771,.086,.227),sheen)
        self.C(self.bs,'Coat Roughness',b(wash,.138,.817,.097,.306))
        self.C(self.bs,'Coat Weight',m('MAXIMUM',self.upstream(self.bs,'Coat Weight'),sheen))
        self.end()

    def ashlar(self):
        m,b = self.math,self.band
        x,y,z = self.split(self.p)
        flow = self.noise(self.vec('MULTIPLY',self.p,(2.173,.613,.207)),3.93,3,
                          'Runout below the wall sill',.536)
        thin = self.noise(self.p,28.33,2,'Interrupted salt front')
        wear = b(flow,.439,.752)
        slip = m('MULTIPLY',b(z,-.632,-.521),b(z,-.512,-.373,1.,0.))
        self.dye((.767,.803,.738),m('MULTIPLY',wear,slip))
        self.dye((1.296,1.236,1.117),m('MULTIPLY',b(thin,.358,.759),slip))
        tide = m('MULTIPLY_ADD',thin,.021,m('MULTIPLY_ADD',flow,.066,z))
        edge = b(tide,-.639,-.53,1.,0.)
        self.r = self.mix(self.r,b(flow,.253,.684,.134,.336),m('MULTIPLY',edge,.592))
        self.C(self.bs,'Coat Roughness',b(flow,.241,.767,.096,.293))
        self.C(self.bs,'Coat Weight',m('MAXIMUM',self.upstream(self.bs,'Coat Weight'),
                                     m('MULTIPLY',edge,b(thin,.247,.649,.18,.462))))
        self.end()

    def end(self):
        self.p.node.label = 'Waterline and canopy • world metres'
        self.C(self.bs,'Base Color',self.cm)
        self.C(self.bs,'Roughness',self.r)
        _layout(self.mat.node_tree)


def _optics():
    sets = set()
    for mat in list(bpy.data.materials):
        if not mat.node_tree or not mat.users:
            continue
        key = mat.name.partition('.')[0]
        willow = key.startswith('fol_') and key.endswith('_willow')
        if not willow and key not in (*STONE,SLIP) and not (
                key.startswith('aqua_') and key.endswith(('_vine','_scan'))):
            continue
        painter = Autumn(mat,'D03',Matrix.Identity(4))
        if willow or key.endswith('_vine'):
            painter.leaf(willow)
        elif key.endswith('_scan'):
            painter.rock()
        else:
            painter.ashlar()
        mat['reeds146'] = True
        sets.add(mat.name)
    return len(sets)


def add(sc,cam,spec):
    if spec['key']!='D03' or sc.get('bank146'):
        return
    rng = Random(93271)
    instances = list(_instances(sc))
    faces, foot, rim, pile, roots = [Geometry() for _ in range(5)]
    for kind,ob,j,proto,T in instances:
        if kind!='ashlar' or T.translation.y<-165.1 or T.translation.x>-265.:
            continue
        if int(ob['asset'][-1])>=4 and T.translation.x>-283.:
            _rubble(faces,T,proto,rng)
            _toe(foot,rim,pile,T,rng)
    _rockline(rim,pile,instances,rng)
    changed, anchored = _contacts(roots,instances,sc,rng)
    details = [(faces,'砌石'),(foot,'斜脚'),(rim,'贴石水缘'),
               (pile,'叶汀'),(roots,'宿藤根')]
    counts = {title: obj.link(sc,title) for obj,title in details}
    n = _optics()
    swimmers(sc,spec,stream=True)
    sc['bank146'] = True
    print('RIVERSIDE146',spec['key'],faces.count,'slabs',pile.count,'leaves',
          changed,'shoots',anchored,'roots',n,'surfaces',counts,flush=True)
