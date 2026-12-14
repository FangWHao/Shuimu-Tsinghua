"""M01. The ginkgos outside the Mechanical Engineering Building.

front.png and autumn.png in refs/energy149 guide the placement of the
whitewashed boles, the clipped hedge, the colour of the crowns and the
opening over the entrance. Sizes and angles are visual estimates. Coordinates
are relative to film_energy_street149.O with the grade at 71 mm. The sun,
camera, architecture, riders and paving all come from the other interludes.

Trees link to detailed animated specimen meshes in ReedRoad. Added fans
have a geometric cleft, curled lobes and a stalk. All veins, age marks and
motion come from this project's leaf model. No render callbacks, proxy
shadows, optical overlays or external assets are required.
"""
from math import cos, sin, pi, tau, exp, radians, floor
from random import Random
from collections import Counter, defaultdict

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

import leaf_lamina as tissue
import leaf_flight as flight
from filmleaves import _animate
from film_academy_finish import Surface, _layout
from film_energy_street149 import O, A, R, PITS, EDGE, SLOPE, GRADE


BED = .084
UP = Vector((0.,0.,1.))
DOWN = -UP
HERE = Matrix.Translation(O) @ R.to_4x4()
LOCAL = HERE.inverted()

# Existing specimen IDs, growth scales and rotations about the bole axes.
# The western crown lets afternoon light onto the lettering above the
# portico as its shadow lengthens across the brickwork on either side.
TREES = (
    ('ginkgo_2_12',(1.691,1.326,1.641),17.515),
    ('ginkgo_2_11',(1.551,1.176,1.641),329.403),
    ('ginkgo_2_1', (1.254,1.184,1.346),331.244),
)
# An inward-facing branchlet grows from a point on the bark of each of
# these scaffold branches. Coordinates below are *relative* to that point.
EXTENSIONS = (
    ((217371, 2.166,-.429, .423, .796),
     (210811, 1.847, .571, .635, .711),
     (84205,  1.236,-.501, .166, .582),
     (219373, 2.488,-.769, .274, .915),
     (219310, 2.181, .114, .732, .788)),
    ((146965,-1.624,-.711, .527, .866),
     (177909,-1.366, .236,-.286, .793),
     (57021, -1.087,-.178,-.453, .646),
     (180091,-1.941,-.441, .481, .904),
     (180119,-2.741,-.848,1.139, .878),
     (180076,-2.526, .412,-.657, .815)),
)
# Linear reflectances. Sun, shade and the filtered underside of a leaf
# determine the appearance of each colour in the image.
HERB = (
    (.184,.228,.016),(.301,.326,.024),(.437,.423,.022),
    (.608,.466,.024),(.716,.483,.021),(.771,.529,.037),
    (.842,.612,.063),(.852,.673,.081),(.878,.712,.097),
)
STRAW = (
    (.211,.076,.013),(.36,.129,.008),(.494,.213,.026),
    (.621,.279,.013),(.686,.361,.023),(.778,.489,.031),
    (.751,.534,.036),(.839,.601,.049),(.807,.657,.093),
)
# A gust blowing gently towards the east. The first leaf passes across
# the road between the two rider lanes. The other two stay over the walk.
# Integration in leaf_flight includes warm-up and both ends of the shutter.
AIRBORNE = (
    (88731,.061,19,(-6.04,-11.21,2.59)),
    (11151,.053,37,( 2.301,-5.16,2.63)),
    (92111,.057,59,(-2.341,-6.33,3.07)),
)


def _array(collection,name,n=1,dtype='i4'):
    a = np.empty((len(collection),n),dtype=dtype)
    collection.foreach_get(name,a.ravel())
    return a if n>1 else a[:,0]


def _clear(sc):
    """Remove only the original locusts and locust litter on these beds.
    A source kit can drive more than one GN point cloud in ReedRoad.
    """
    count = Counter()
    for obj in list(sc.objects):
        key = obj.get('asset','')
        if obj.hide_render or not obj.get('instance_count'):
            continue
        tree = key in ('green_2_0','green_2_3')
        if not tree and not key.startswith('litter_leaf'):
            continue
        tr = LOCAL @ obj.matrix_world
        delete = []
        for v in obj.data.vertices:
            p = tr@v.co
            if tree:
                near = any(abs(p.x-x)<.17 and abs(p.y-y)<.17
                           for x,y in ((-5.88,-4.4),(11.36,-4.6),(-14.5,-4.69)))
            else:
                near = -19.53<p.x<17.42 and EDGE+SLOPE*p.x-.018<p.y<.0
            if near:
                delete.append(v.index)
        if not delete:
            continue
        count['tree' if tree else 'litter'] += len(delete)
        if len(delete)==len(obj.data.vertices):
            obj.hide_render = obj.hide_viewport = True
            continue
        if obj.data.users>1:
            obj.data = obj.data.copy()
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i] for i in delete],context='VERTS')
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        obj['instance_count'] = len(obj.data.vertices)
    return dict(count)


class Crown(Surface):
    """Later in October than the generic avenue assets in ReedRoad.

    Retain the original alpha, venation, normal, wind, AO and bark scans.
    The exposed spur rosettes colour together. Older shaded foliage inside
    the crown stays olive near the stalk. Only object material slots change.
    """
    def tint(self, pigment):
        m,b,N = self.math,self.band,self.noise
        self.p.node.label = 'Standing tree • metres'
        ns = self.mat.node_tree.nodes
        tr = ns['Thin foliage • through light']
        mix = ns['Body and transmission']
        pos = self.N('TexCoord',0,0,'Branch space').outputs['Object']
        x,y,z = self.split(pos)
        outer = m('MULTIPLY_ADD',x,x,m('MULTIPLY',y,y))
        ripe = b(outer,1.62,7.461)
        exposure = m('MULTIPLY_ADD',ripe,.441,b(z,1.48,5.97,.053,.532))
        circuit = N(self.vec('MULTIPLY',pos,(.843,.751,1.116)),1.636,2.31,
                    'Leaves on a shared spur',.233)
        # Keep a few cool green bunches in the lower scaffold.
        state = m('MULTIPLY_ADD',exposure,.309,m('MULTIPLY_ADD',circuit,.419,.282*pigment))
        sun = b(state,.324,.783)
        dark = b(self.island,.039,.88,.918,1.143)
        herb = self.mix((.204,.241,.018),(.621,.486,.033),b(state,.249,.528))
        harvest = self.mix((.684,.362,.016),(.892,.681,.073),b(circuit,.223,.817))
        tints = self.mult(self.mix(herb,harvest,sun),dark)
        self.cm = self.mix(self.cm,tints,.384+.083*pigment)
        self.dye((.858,.786,.833),b(self.island,.933,.995))
        self.r = m('MULTIPLY',self.r,b(circuit,.248,.726,1.069,.944))
        filtered = self.mult(self.cm,(1.38,1.314,1.129))
        self.C(tr,0,self.mix(self.upstream(tr,0),filtered,.774))
        self.C(mix,0,m('MINIMUM',m('MULTIPLY',self.upstream(mix,0),
                                 b(state,.216,.723,1.046,1.221)),.584))
        self.C(self.bs,'Sheen Weight',.043)
        self.C(self.bs,'Specular IOR Level',.218)
        self.C(self.bs,'Base Color',self.cm)
        self.C(self.bs,'Roughness',self.r)
        _layout(self.mat.node_tree)


def _tree(col, donor, index, palette):
    key,scale,az = TREES[index]
    x,y = PITS[index]
    label = ('西侧银杏','东侧银杏','树列西端')[index]
    tree = bpy.data.objects.new('M01 · '+label,donor.data)
    col.objects.link(tree)
    tree.location = O+R@Vector((x,y,BED-.001))
    tree.rotation_euler.z = A+radians(az)
    tree.scale = scale
    tree['Ginkgo station'] = index
    tree['Crown source'] = key
    tree.cycles.use_motion_blur = True
    # The original two wind channels remain animated. Their maximum
    # displacement during a single exposure is already below one pixel.
    tree.cycles.use_deform_motion = False
    for slot in tree.material_slots:
        mat = slot.material
        if not mat or not mat.name.endswith('_ginkgo') or '_bud_' not in mat.name:
            continue
        if mat not in palette:
            new = mat.copy()
            new.name = 'M01 · '+mat.name
            pigment = int(mat.name.split('_')[1][:2],16)/255.
            Crown(new,'M01',Matrix.Identity(4)).tint(pigment)
            new['October149'] = 1
            palette[mat] = new
        slot.link = 'OBJECT'
        slot.material = palette[mat]
    return tree


def _hedges(col, proto, rng):
    """Pruned short hedge around each exposed trunk, rooted in the soil.
    Leave both the pale granite border and the painted bole showing.
    """
    n = 0
    for j,(ox,oy) in enumerate(PITS):
        points = [(x,side*(.421 if abs(x)<.4 else .379))
                  for side in (-1,1) for x in (-.739,-.284,.287,.735)]
        points += [(-.795,.0),(.793,.0)]
        for i,(x,y) in enumerate(points):
            shade = (i+3*j)%4!=2 if j!=1 else (i+j)%3!=0
            donor = proto['garden_box'+str(int(shade))]
            shrub = bpy.data.objects.new('M01 · 黄杨短篱 %02d'%(n+1), donor.data)
            col.objects.link(shrub)
            x += rng.uniform(-.037,.036)
            y += rng.uniform(-.027,.029)
            root = Vector((ox+x,oy+y,BED-.005))
            shrub.location = O+R@root
            shrub.rotation_euler.z = A+rng.uniform(-.28,.311)+rng.choice((.0,pi))
            h = .461+.022*sin(ox+x*3.94)+rng.uniform(-.031,.031)
            shrub.scale = (rng.uniform(.397,.446),rng.uniform(.427,.486),h)
            shrub['Hedge station'] = j
            n += 1
    return n


class Fans:
    """Fanned spurs and fallen leaves share a small packed vein map.

    The large canopy already has its own UV atlas. The finer terminal
    sprays and individual fallen blades use explicit lobes and a torn
    margin. Their pigment, stem and UV channels are all mesh data.
    """
    def __init__(self):
        self.v, self.col, self.uv = [], [], []
        self.f, self.material = [], []
        self.flex, self.islands = [], []

    def point(self,p,colour,uv=(.0,.0),weight=.0):
        index = len(self.v)
        self.v.append(p)
        self.col.append((*colour,1.))
        self.uv.append(uv)
        self.flex.append(weight)
        return index

    def face(self,verts,slot=0):
        self.f.append(verts)
        self.material.append(slot)

    def pipe(self,path,radius,colour,n=4,stem=False):
        prev = None
        for j,p in enumerate(path):
            tangent = (path[min(len(path)-1,j+1)]-path[max(0,j-1)]).normalized()
            if prev is None:
                normal = tangent.orthogonal().normalized()
            else:
                normal = (normal-tangent*normal.dot(tangent)).normalized()
            b = tangent.cross(normal)
            start = len(self.v)
            for i in range(n):
                a = tau*i/n
                self.point(p+(normal*cos(a)+b*sin(a))*radius[j],colour)
            if prev is not None:
                for i in range(n):
                    x = (i+1)%n
                    self.face((prev+i,prev+x,start+x,start+i),1 if stem else 2)
            prev = start

    def leaf(self,rng,p,az,dip,roll,L,variant,air):
        """A shallow V along the petiole becomes a split double fan."""
        U = rng.uniform
        start = len(self.v)
        forward = Vector((cos(az)*cos(dip),sin(az)*cos(dip),sin(dip)))
        axis = Vector((sin(az),-cos(az),.0))
        side = axis*cos(roll)+axis.cross(forward)*sin(roll)
        normal = side.cross(forward)
        length = L*U(.394,.683)
        source = p+forward*length
        shade = (HERB if air else STRAW)[variant]
        tip = U(.011,.193) if air else U(.119,.273)
        wet = rng.random()
        stalk = (.279,.137,.015) if not air else (.207,.161,.016)
        self.pipe((p,source+forward*.0018),(.000618,.000497),stalk,3,True)
        n = 10 if air else 8
        count = 3 if air else 2
        phi = U(.0,tau)
        aperture = U(.859,1.167)
        tilt = U(-.18,.167)
        crease = U(.046,.146) if air else U(.023,.136)
        curl = U(-.184,.129) if air else U(-.057,.096)
        wedge = rng.choice((-1.,1.))
        cut = rng.randrange(1,n)
        scar = U(.033,.257) if rng.random() < (.234 if air else .479) else .0
        tile = rng.randrange(tissue.TILES)
        centre = self.point(source,(shade[0]*.711,shade[1]*.921,shade[2]*.892),
                            (.5,(tile+.01)/tissue.TILES))
        blade = []
        for i in range(n+1):
            u = 2.*i/n-1.
            notch = .0 if i!=n//2 else tip
            y = 1.-.091*u*u+.026*sin(i*2.73+phi)+tilt*u*.387
            y -= notch+(scar if i==cut else .0)
            zone = U(-.024,.017)
            blade.append((u,aperture*u+zone,y))
        prev = None
        for row in range(1,count+1):
            t = row/count
            k = len(self.v)
            for i,(u,angle,r) in enumerate(blade):
                radius = r*t
                rib = angle*(.864+.136*t)
                fold = crease*(u*u-.06)+.041*cos(11.7*u+phi)+.014*sin(29.4*u-phi)
                h = radius*fold+t*t*(curl+.038*sin(5.6*u+phi))
                h += .084*wedge*u*abs(u)**5*t**2
                x = sin(rib)*radius
                y = cos(rib)*radius
                point = source+(side*x+forward*y+normal*h)*L
                # Broad swathes of colour with an oxidised, scalloped edge.
                fade = (.13 if air else .244)*t**5*(.614+.29*sin(i*2.31+phi)+.701*abs(u)**4)
                if i==cut:
                    fade += .42*scar*t
                cloud = 1.+.058*sin(i*3.231+phi)+.041*sin(6.13*u-phi+t)
                c = (shade[0]*(1.-.293*fade-.12*(1.-t))*cloud,
                     shade[1]*(1.-.543*fade)*cloud,
                     shade[2]*(.911+.162*wet)*cloud)
                self.point(point,c,(.5+.494*u,(tile+.013+.881*radius)/tissue.TILES),
                           t*t*(.68+.294*sin(3.127*u+phi)) if air else .0)
            for i in range(n):
                if prev is None:
                    self.face((centre,k+i+1,k+i))
                else:
                    self.face((prev+i,prev+i+1,k+i+1,k+i))
            prev = k
        self.islands.append((start,len(self.v),centre))

    def emit(self,col,title,dry=False):
        mesh = bpy.data.meshes.new(title)
        mesh.from_pydata(self.v,[],self.f,shade_flat=False)
        surface = tissue._blade_material()
        if dry:
            surface = surface.copy()
            surface.name = 'M01 · 已落银杏叶'
            fan = next(n for n in surface.node_tree.nodes if n.type=='MIX_SHADER'
                       and n.label=='Thin mesophyll')
            fan.inputs[0].default_value = .221
            bs = next(n for n in surface.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            bs.inputs['Specular IOR Level'].default_value = .192
        mesh.materials.append(surface)
        mesh.materials.append(tissue._petiole_material())
        if not dry:
            mesh.materials.append(bpy.data.materials['twig'])
        mesh.polygons.foreach_set('material_index',np.array(self.material,'i4'))
        loops = _array(mesh.loops,'vertex_index')
        attrs = mesh.color_attributes.new('Pigment','FLOAT_COLOR','POINT')
        attrs.data.foreach_set('color',np.array(self.col,'f4').ravel())
        uv = mesh.uv_layers.new(name='Ginkgo fan')
        uv.uv.foreach_set('vector',np.array(self.uv,'f4')[loops].ravel())
        mesh.update()
        obj = bpy.data.objects.new(title,mesh)
        col.objects.link(obj)
        obj.location = O
        obj.rotation_euler.z = A
        obj['Golden fans'] = len(self.islands)
        return obj


def _on(points,t):
    u = t*(len(points)-1)
    j = min(len(points)-2,int(u))
    return points[j].lerp(points[j+1],u-j)


def _spray(g,rng,root,end,age):
    """Alternating short spurs against longer extension shoots."""
    U = rng.uniform
    L = end.length
    tang = end.normalized()
    axis = tang.cross(UP).normalized()
    phi = U(0.,tau)
    count = max(9,round(8.*L))
    def primary(t):
        crooked = .073*sin(t*1.39*pi+phi)+.019*sin(13.1*t+phi)
        bow = -.163+.116*cos(6.7*t+phi)
        return root+end*t+(axis*crooked+UP*bow)*L*sin(t*pi)
    path = [primary(i/count) for i in range(count+1)]
    thick = .0096+.004*max(0.,L-1.67)
    g.pipe(path,[.0034+thick*(1.-j/count)**1.141 for j in range(count+1)],
           (.174,.106,.043),6)
    branches = max(6,round(5.8*L))
    for i in range(branches):
        t = U(.081,.117)+.873*(i+.5)/branches
        p = _on(path,t)
        vec = (tang*U(.13,.412)+axis*U(.207,.512)*(-1. if i%2 else 1.)+
               UP*U(-.396,.31))*(.6+.6*sin(t*pi))
        wag = U(-.12,.197)
        def stem(s):
            return p+vec*s+(axis*.061+UP*wag)*sin(pi*s)
        shoot = [stem(f/6.) for f in range(7)]
        g.pipe(shoot,[.0045-.00353*k/6. for k in range(7)],(.194,.087,.024))
        n = rng.randint(4,7)
        stage = age+U(-.147,.137)+.047*t
        for j in range(n):
            v = (j+U(.43,.958))/n
            tip = _on(shoot,v)
            base = U(.0,tau)
            dip = U(-1.21,.127)
            for s in range(rng.randrange(3,6)):
                mode = max(0,min(8,round(8*stage+U(-1.417,1.083))))
                g.leaf(rng,tip,base+2.39996*s+U(-.28,.33),dip+U(-.387,.537),
                       U(-.782,.739),U(.043,.093),mode,True)


def _newkey(obj,title,coordinates):
    shape = obj.shape_key_add(name=title,from_mix=False)
    shape.slider_min = -1.
    shape.slider_max = 1.
    shape.data.foreach_set('co',np.ascontiguousarray(coordinates,dtype='f4').ravel())
    return shape


def _branchlets(col,parent,index,rng,spec):
    """Transfer every existing tree key to its own new terminal shoots.

    All the new leaves are rooted on the actual polyline of their twig.
    A pair of bounded torsion modes moves the thin tissue at a different
    frequency from the branches. AVERAGE drivers use a single native key,
    requiring no scripts when this take is opened outside the project.
    """
    g = Fans()
    pose = LOCAL@parent.matrix_world
    source = parent.data.shape_keys
    home = source.reference_key
    spurs = []
    for vertex,dx,dy,dz,autumn in EXTENSIONS[index]:
        root = pose@home.data[vertex].co
        u = len(g.v)
        _spray(g,rng,root,Vector((dx,dy,dz)),autumn)
        spurs.append((vertex,u,len(g.v),root))
    side = '西' if index==0 else '东'
    obj = g.emit(col,'M01 · '+side+'树新梢')
    obj['Ginkgo support'] = parent.name
    obj['Ginkgo branches'] = [v for piece in spurs for v in piece[:3]]
    obj.shape_key_add(name='Rest',from_mix=False)
    p = np.asarray(g.v,float)
    x,y,z = p.T
    for j,original in enumerate(list(source.key_blocks)[1:]):
        direction = np.array((.741,-.231,.641) if not j else (-.126,.733,.517))
        points = p.copy()
        for v,start,stop,root in spurs:
            source_shift = pose.to_3x3()@(original.data[v].co-home.data[v].co)
            q = p[start:stop]
            distance = np.minimum(np.linalg.norm(q-np.asarray(root),axis=1),2.5)
            distance[:6] = 0.  # The first six vertices form the joint collar.
            lag = (.0136+.0061*np.sin(q[:,2]*1.981-q[:,0]*1.167+2.1*j))*distance
            points[start:stop] += np.asarray(source_shift)+lag[:,None]*direction
        key = _newkey(obj,'随枝 · '+str(j+1),points)
        driver = key.driver_add('value').driver
        driver.type = 'AVERAGE'
        channel = driver.variables.new()
        channel.name = 'bough'
        channel.type = 'SINGLE_PROP'
        channel.targets[0].id_type = 'KEY'
        channel.targets[0].id = source
        channel.targets[0].data_path = original.path_from_id('value')
    phase = 2.387*x+.719*y-.567*z+.681*np.cos(6.34*x-3.62*z)
    tips = np.asarray(g.flex)
    for j,(wave,fn) in enumerate(((np.sin,sin),(np.cos,cos))):
        flap = wave(phase)*tips
        q = p+flap[:,None]*np.array([.0023,.0017,.0084])
        key = _newkey(obj,'叶颤 · '+str(j+1),q)
        for f in range(spec['start']-3,spec['start']+spec['count']+4,2):
            secs = (f-spec['start'])/24.
            key.value = fn(8.233*secs+.217*sin(4.63*secs)+index*1.08)*(.683+.251*cos(3.463*secs))
            key.keyframe_insert('value',frame=f,group='Ginkgo flutter')
    obj.cycles.use_motion_blur = True
    obj.cycles.use_deform_motion = True
    obj.cycles.motion_steps = 1
    return len(g.islands)


def _flight(col,spec):
    air = flight.Air(R@Vector((.712,.112,-.026)),2.714)
    for serial,r,anchor,target in AIRBORNE:
        curve = flight.fly(serial,r,spec['start'],spec['count'],spec['start']+anchor,
                           HERE@Vector(target),air,broad=True)
        mesh,vertices,modes,area = tissue.blade(serial,r,detail=True,broad=True)
        leaf = _animate(col,'M01 · 离枝 %05d'%serial,mesh,curve)
        tissue.flex(leaf,vertices,modes,curve.frames,curve.flex)
        leaf['Airborne fan'] = serial
        leaf['Reference area (cm2)'] = area*1.e4


def _paving(sc):
    """A small collision mesh from the evaluated stones, ramps and treads.
    Include pressed joints and the actual crossfall of the roadway.
    """
    graph = bpy.context.evaluated_depsgraph_get()
    names = ('主路系统','M01 · 垫砂','M01 · 铺砖与步道','M01 · 树池与缓坡侧石',
             'M01 · 青砖门廊、侧牌与九级石阶')
    pts, faces = [], []
    for name in names:
        ob = sc.objects[name].evaluated_get(graph)
        mesh = ob.data
        m = np.asarray(LOCAL@ob.matrix_world)
        p = _array(mesh.vertices,'co',3,'f4')@m[:3,:3].T+m[:3,3]
        tri = _array(mesh.loop_triangles,'vertices',3)
        v = p[tri]
        dx,dy,dz = np.moveaxis(v,-1,0)
        mask = ((dx.max(axis=1)>-20.3)&(dx.min(axis=1)<17.93)&
                (dy.max(axis=1)>-13.42)&(dy.min(axis=1)<.017)&
                (dz.max(axis=1)>.016)&(dz.max(axis=1)<1.263))
        ids,index = np.unique(tri[mask].ravel(),return_inverse=True)
        faces.extend((index.reshape(-1,3)+len(pts)).tolist())
        pts.extend(p[ids].tolist())
    return BVHTree.FromPolygons(pts,faces,all_triangles=True)


def _scatter(rng,layer,front):
    """Broken windrows, larger eddies beside the beds, a swept central bay.
    Each yield gives class, x, y, bearing, length in metres and age.
    """
    U = rng.uniform
    for j,(ox,oy) in enumerate(PITS):
        # Fan-shaped scatter from the crown on the walk and stone border.
        for _ in range((373,343,197)[j] if not layer else (98,96,54)[j]):
            theta = U(.0,tau)
            radius = U(.984,3.946) if not layer else U(.928,1.936)
            x = ox+cos(theta)*radius*1.239
            y = oy+sin(theta)*radius
            if not -19.14<x<16.18 or y>-.356 or y<EDGE+SLOPE*x+.213:
                continue
            if any(abs(x-a)<1.266 and abs(y-b)<.952 for a,b in PITS):
                continue
            if -.446<x+9.2<5.265 and -1.975<y<-.587:
                continue
            yield 'tree',x,y,U(-pi,pi),U(.032,.067),rng.randint(0,8)
        for _ in range(35 if not layer else 6):
            x = ox+U(-1.014,1.012)
            y = oy+(-1 if rng.random()<.72 else 1)*U(.802,.823)
            yield 'rim',x,y,rng.choice((0.,pi))+U(-.336,.413),U(.029,.048),rng.randint(2,7)
    # Gathered against the asphalt side of the chamfer. There are broad
    # clean gaps between patches, notably at the two-wheel crossing.
    for c in (-16.73,-14.2,-12.34,-11.74,-10.07,-9.23,-8.63,-7.31,
              -6.833,-6.14,-4.72,-3.975,2.81,4.676,5.814,7.47,8.71,8.93,
              9.72,11.83,12.973,14.734):
        for _ in range(rng.randint(18,36) if not layer else rng.randint(6,15)):
            x = c+rng.gauss(.0,.478 if not layer else .314)
            recess = min(.537,.076+abs(rng.gauss(.0,.106 if not layer else .066)))
            y = EDGE+SLOPE*x-recess
            bearing = rng.choice((.03,pi))+U(-.784,.684)
            yield 'gutter',x,y,bearing,U(.029,.063),rng.randint(1,7)
    if layer:
        return
    # A few mobile leaves have travelled further. They avoid the two
    # active tyre tracks and do not mask the edges of the granite steps.
    for _ in range(209):
        x = U(-13.84,13.51)
        y = U(-11.74,-.44)
        if abs(y+8.45-SLOPE*x)<.48:
            continue
        if abs(x)<3.78 and y>-3.984:
            continue
        if any(abs(x-a)<1.29 and abs(y-b)<.985 for a,b in PITS):
            continue
        if -9.61<x<-4.12 and -1.96<y<-.489:
            continue
        if abs(x)<1.84 and rng.random()<.67:
            continue
        yield 'scattered',x,y,U(-pi,pi),U(.031,.061),rng.randint(1,8)
    # Wind has brushed a few around the corners of each nosing. The
    # facade's local origin is set back from the avenue datum.
    for i in range(9):
        d = 3.84-.356*i if i<6 else 1.508-.345*(i-6)
        w = 7.196-.598*i if i<6 else 2.394-.008*(i-6)
        for j in range(rng.randint(3,6) if i<6 else (6,4,7)[i-6]):
            edge = U(.119,.436) if i<6 else U(.195,.421)
            x = (w*.5-edge) * rng.choice((-1.,1.))
            y = front-d+U(.092,.258 if i<8 else .482)
            yield 'tread',x,y,U(-pi,pi),U(.033,.059),rng.randint(2,7)


def _leafbed(sc,col,rng):
    paving = _paving(sc)
    steps = sc.objects['M01 · 青砖门廊、侧牌与九级石阶']
    front = (LOCAL@steps.matrix_world).translation.y
    g = Fans()
    drops = Counter()
    lower = None
    step = .11
    layered = 0
    for level in range(2):
        occupied = defaultdict(list)
        for kind,x,y,angle,L,colour in _scatter(rng,level,front):
            midx,midy = x+.894*L*cos(angle),y+.894*L*sin(angle)
            ix,iy = floor(midx/step),floor(midy/step)
            crowd = [h for i in range(ix-1,ix+2) for j in range(iy-1,iy+2)
                     for h in occupied.get((i,j),())]
            if any((midx-p)**2+(midy-q)**2 < (.529*(L+r))**2 for p,q,r in crowd):
                continue
            point,n,_,_ = paving.ray_cast(Vector((midx,midy,1.314)),DOWN)
            if point is None or abs(n.z)<.941:
                continue
            if kind=='tread' and not .174<point.z<=1.121:
                continue
            # Build on the local slope. Check each real vertex against the
            # substrate, then seat the lowest point on the tallest contact.
            leaf = Fans()
            leaf.leaf(rng,Vector((x,y,.0)),angle,rng.uniform(-.037,.031),
                      rng.uniform(-.047,.061),L,colour,False)
            bed, bump = [], []
            for v in leaf.v:
                v.z -= ((v.x-midx)*n.x+(v.y-midy)*n.y)/n.z
                sample = Vector((v.x,v.y,1.326))
                base = paving.ray_cast(sample,DOWN)[0]
                if base is None:
                    break
                bed.append(base.z-v.z)
                if lower is not None:
                    support = lower.ray_cast(sample,DOWN)[0]
                    if support is not None:
                        bump.append(support.z-v.z)
            if len(bed)!=len(leaf.v):
                continue
            if max(bed)-min(bed)>.036 or abs(max(bed)-point.z)>.0176:
                continue
            seat = max(max(bed),max(bump,default=-1.))
            if seat-max(bed)>.015:
                continue
            layered += int(seat>max(bed)+.0002)
            for v in leaf.v:
                v.z += seat+.000081
            occupied[ix,iy].append((midx,midy,L))
            start = len(g.v)
            g.v.extend(leaf.v)
            g.uv.extend(leaf.uv)
            g.col.extend(leaf.col)
            g.f.extend(tuple(j+start for j in face) for face in leaf.f)
            g.material.extend(leaf.material)
            g.islands.append((start,len(g.v),start+6))
            drops[kind] += 1
        if not level:
            lower = BVHTree.FromPolygons(g.v,g.f)
            first = len(g.v)
    obj = g.emit(col,'M01 · 银杏落叶与沿街风积',dry=True)
    obj['Upper fall'] = first
    obj['Layered fans'] = layered
    return dict(drops),layered


def add(sc,cam,spec):
    if spec.get('key')!='M01' or sc.get('ginkgo149'):
        return
    initial = sc.frame_current
    removed = _clear(sc)
    kits = {o.get('asset'):o for o in sc.objects
            if o.get('asset') and o.type=='MESH' and o.data.polygons}
    col = bpy.data.collections.new('M01 · 机械工程馆前的银杏')
    sc.collection.children.link(col)
    palette = {}
    trees = [_tree(col,kits[key],i,palette) for i,(key,_,_) in enumerate(TREES)]
    n = _hedges(col,kits,Random(1730119))
    bpy.context.view_layer.update()
    fine = [_branchlets(col,trees[j],j,Random(86713+j*671),spec) for j in (0,1)]
    fall,stack = _leafbed(sc,col,Random(1049851))
    _flight(col,spec)
    sc.frame_set(initial)
    bpy.context.view_layer.update()
    sc['ginkgo149'] = True
    print('GINKGO149',removed,'linked trees',len(trees),'shrubs',n,
          'outer sprays',fine,'fallen',fall,'layered',stack,'air',len(AIRBORNE),flush=True)
