"""Metric autumn verge planting for six-teaching and Zijing canteen shots.

Invoked by tour.prepare after film_grasslight and, at the bridge, film_edu_cast.
Ground footprints below are clipped from the top surfaces of the two shot
catalogues at z=.027 m, after subtracting paved faces and equipment pads.
Only the temporary scene receives the point clouds and the linked tuft meshes.
"""
from math import sin, cos, pi, radians, sqrt
import random
import numpy as np
import bpy

# Bridge coordinates are metres in the actual Sixth Teaching Building frame.
# Both the bicycle lane and the aprons are several cm higher than the strip.
SIX = [
    ([(-40.55,-3.464),(-40.55,-1.444),(-37.2395,-1.5666),
      (-26.4019,-1.7362),(-26.5012,-3.3118)],(),74.,1.00),
    ([(-13.2414,-3.0162),(-13.2849,-1.4904),(18,-1.5717),(18,-3.2066)],
     (),17.,1.27),
]

# The gate walk divides the two rear panels. Leave the base pads for the
# picnic table, litter bin, light, bicycle racks and notice board bare.
DINING = [
    ([(58.7,1013.6),(56.24,1008.48),(51.3004,999),(42.6088,999),
      (35.32,1006.3),(31.6,1012.32)],
     ([(43.1382,1012.0917),(43.1333,1012.5187),(42.7064,1012.5139),(42.7112,1012.0869)],
      [(36.3442,1006.1031),(37.6658,1007.4261),(36.5403,1008.5505),(35.2186,1007.2277)],
      [(46.381,1012.2141),(46.4116,1011.5708),(47.4973,1011.6225),(47.4667,1012.2657)]),
     12.7,1.82),
    ([(47.6451,1026.2879),(53.9,1026.6),(56.36,1027.74),(58.35,1027.9),
      (58.4439,1025.9364),(63.0769,1026.129),(60.86,1018.54),(47.9994,1017.9295)],
     (),9.3,2.05),
    ([(32.96,1026.5),(35.46,1025.6801),(41.5071,1025.9817),(41.8607,1017.6381),
      (29,1017.0276),(29,1025.8)],
     ([(35.759,1018.3874),(35.6661,1020.6194),(29.2927,1020.3544),(29.3855,1018.1223)],
      [(39.8591,1021.4058),(39.8062,1022.6777),(33.9283,1022.4333),(33.9812,1021.1614)]),
     9.3,2.05),
]
TREES=[(39.5,1003.5),(51.5,1021.5),(58.5,1021.5),(62.5,1023.5),(58.5,1013.5)]

def boundary(pts,ring):
    """Signed Euclidean clearance to the actual path, including reentrant corners."""
    x,y=pts.T
    inside=np.zeros(len(x),bool)
    best=np.full(len(x),1.e6)
    for (a,b),(u,v) in zip(ring,ring[1:]+ring[:1]):
        dx,dy=u-a,v-b
        if dy:
            inside^=((y>b)!=(y>v))&(x<a+(y-b)*dx/dy)
        t=np.clip(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0.,1.)
        best=np.minimum(best,(x-a-t*dx)**2+(y-b-t*dy)**2)
    return np.sqrt(best)*np.where(inside,1.,-1.)

class Patch:
    def __init__(self):
        self.verts=[];self.faces=[];self.indices=[];self.mats={}

    def facet(self,shade,*ids):
        self.faces.append(ids)
        self.indices.append(self.mats.setdefault(shade,len(self.mats)))

    def blade(self,x,y,theta,h,width,bend,twist,shade,tip,laid):
        # Six control points define the two curved edges and an acuminate tip.
        # Lean increases along the stem. Neighbouring leaves turn independently.
        b=len(self.verts)
        for i,t in enumerate((0.,.40,.76,1.)):
            a=theta+twist*t
            r=bend*(.27*t+.73*t*t)
            angle=theta+twist*t*.32
            px=x+r*cos(angle);py=y+r*sin(angle)
            pz=-.004+h*t*(1-laid*t*t)
            if i==3:
                self.verts.append((px,py,pz))
                self.facet(tip,b+4,b+5,b+6)
            else:
                w=width*(1-.64*t**1.51)
                for s in (-w,w):
                    self.verts.append((px-s*sin(a),py+s*cos(a),pz))
                if i:
                    j=b+i*2
                    self.facet(shade,j-2,j-1,j+1,j)

    def leaf(self,rng):
        # A curled, fallen broadleaf resting in the cuttings. Keep both
        # pointed ends triangular, with a continuous midrib at the infold.
        a=rng.uniform(.055,.106);w=rng.uniform(.16,.31)*a
        col=rng.choice(['9f9048','a38645','977644','b0944b'])
        n=len(self.verts)
        for i,t in enumerate((0.,.19,.39,.62,.84,1.)):
            h=.002+.009*t*t+.004*sin(4.13*t)
            for side in ((0,) if i in (0,5) else (-1,0,1)):
                self.verts.append(((t-.46)*a,side*w*sin(t*pi)**.76,
                    h+abs(side)*rng.uniform(.002,.011)*sin(t*pi)))
            if i==1:
                self.facet(col,n,n+1,n+2)
                self.facet(col,n,n+2,n+3)
            elif i==5:
                self.facet(col,n+10,n+13,n+11)
                self.facet(col,n+11,n+13,n+12)
            elif i:
                k=n+1+(i-1)*3
                self.facet(col,k-3,k,k+1,k-2)
                self.facet(col,k-2,k+1,k+2,k-1)
        self.verts.extend([(-.79*a,0,.000),(-.46*a,-.001,.002),(-.46*a,.001,.002)])
        self.facet('746c3b',n+14,n+15,n+16)

    def build(self,name,group):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        for mat in self.mats:mesh.materials.append(bpy.data.materials['sward_'+mat])
        mesh.polygons.foreach_set('material_index',np.asarray(self.indices,dtype=np.int32))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.faces),bool))
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        group.objects.link(ob)
        ob.hide_render=True;ob.hide_set(True)
        radius=max(sqrt(x*x+y*y) for x,y,_ in self.verts)
        return ob,radius

def tuft(i):
    rng=random.Random(31989+1223*i)
    r=rng.uniform
    q=Patch()
    if i>=12:
        q.leaf(rng)
        return q
    greens=['475a27','485527','73853e','777a3e','475a27','73853e']
    fades=['746c3b','777a3e','9f9048','b0944b','b69c53']
    if i in (0,1,2):greens=['475a27','485527','475a27','73853e']
    if i in (9,10):greens=['746c3b','73853e','777a3e','9f9048']
    # A stochastic rosette made up of smaller tillers with common basal nodes.
    for j in range(17):
        a=2.399963*j+r(-.25,.25);radius=.085*sqrt((j+.4)/17)
        x=radius*cos(a);y=radius*sin(a)
        scale=r(.77,1.12)
        for k in range(rng.randint(4,7)):
            direction=a+k*2.182+r(-.75,.75)
            h=r(.046,.101)*scale
            wt=r(.0017,.0039)
            lean=r(.019,.047)+.41*(h-.047)
            shade=rng.choice(greens)
            tip=rng.choice(fades) if rng.random()<.24 else shade
            q.blade(x+r(-.006,.006),y+r(-.006,.006),direction,h,wt,lean,r(-.98,.98),
                    shade,tip,r(.057,.30))
    if i in (5,8,11):
        a=r(0,2*pi)
        for j in range(3):
            x=r(-.028,.028);y=r(-.028,.028)
            h=r(.129,.183);a+=1.91
            q.blade(x,y,a,h,.00173,.037,.23,'777a3e','9f9048',.034)
            # Seed bases follow the centreline of the last stalk triangle.
            top=q.verts[-1]
            neck=[(s+t)*.5 for s,t in zip(q.verts[-3],q.verts[-2])]
            for k in range(5):
                d=a+2.42*k
                j0=len(q.verts)
                base=[s+(.045+.21*k)*(t-s) for s,t in zip(top,neck)]
                dx=.002*sin(d);dy=.002*cos(d)
                q.verts.extend([(base[0]-dx,base[1]+dy,base[2]),
                                (base[0]+dx,base[1]-dy,base[2]),
                                (base[0]+.009*cos(d),base[1]+.009*sin(d),base[2]+.016)])
                q.facet('b69c53',j0,j0+1,j0+2)
    return q

def place(group,prototype,xyz,rot,scales):
    name=prototype.name+' • 植株'
    mesh=bpy.data.meshes.new(name)
    mesh.vertices.add(len(xyz))
    mesh.vertices.foreach_set('co',np.ascontiguousarray(xyz,np.float32).ravel())
    for label,arr in [('turn',rot),('growth',scales)]:
        prop=mesh.attributes.new(label,'FLOAT_VECTOR','POINT')
        prop.data.foreach_set('vector',np.ascontiguousarray(arr,np.float32).ravel())
    mesh.update()
    ob=bpy.data.objects.new(name,mesh)
    group.objects.link(ob)
    nt=bpy.data.node_groups.new(name,'GeometryNodeTree')
    for d in ('INPUT','OUTPUT'):
        nt.interface.new_socket(name='Geometry',in_out=d,socket_type='NodeSocketGeometry')
    node=nt.nodes.new;link=nt.links.new
    inp=node('NodeGroupInput');out=node('NodeGroupOutput')
    raw=node('GeometryNodeObjectInfo');raw.inputs['Object'].default_value=prototype
    raw.inputs['As Instance'].default_value=True
    ins=node('GeometryNodeInstanceOnPoints')
    link(inp.outputs['Geometry'],ins.inputs['Points'])
    link(raw.outputs['Geometry'],ins.inputs['Instance'])
    for label,key in [('turn','Rotation'),('growth','Scale')]:
        attr=node('GeometryNodeInputNamedAttribute');attr.data_type='FLOAT_VECTOR'
        attr.inputs['Name'].default_value=label
        link(attr.outputs['Attribute'],ins.inputs[key])
    link(ins.outputs['Instances'],out.inputs['Geometry'])
    ob.modifiers.new('Rooted grass','NODES').node_group=nt

def add(sc,cam,spec):
    key=spec['key']
    if key not in ('J03','L04'):return
    bridge=key=='J03'
    rng=np.random.default_rng(9709 if bridge else 9137)
    group=bpy.data.collections.new('05 草地 • '+key)
    sc.collection.children.link(group)
    obj=[];radii=[]
    for i in range(16):
        p=tuft(i)
        ob,radius=p.build(f'{key} • 秋草 {i:02}',group)
        obj.append(ob);radii.append(radius)
    blocks=[]
    for outer,holes,density,size in (SIX if bridge else DINING):
        lo=np.min(outer,axis=0);hi=np.max(outer,axis=0)
        n=int(np.prod(hi-lo)*density*1.38)
        points=rng.uniform(lo,hi,size=(n,2))
        clearance=boundary(points,outer)
        for ring in holes:
            clearance=np.minimum(clearance,-boundary(points,ring))
        shade=np.zeros(n)
        if not bridge:
            for stem in TREES:
                d=np.linalg.norm(points-stem,axis=1)
                clearance=np.minimum(clearance,d-.32)
                shade=np.maximum(shade,np.clip(1.-d/3.7,0,1))
        x,y=points.T
        pocket=.45*np.sin(2.21*x+1.71*y)+.26*np.cos(6.73*x-3.29*y)+.29*np.sin(10.73*x+12.31*y)
        dry=np.clip(.41+.47*pocket+.17*np.cos(11.17*x-y)-.45*shade,0.,1.)
        edge=np.clip(clearance/.285,0.,1.)
        wear=.62+.38*edge
        spread=np.clip(.84-.26*pocket,.32,1.)
        keep=(clearance>.019)&(rng.random(n)<spread*(.85+.15*edge))
        idx=rng.integers(0,12,size=n)
        idx=np.where(rng.random(n)<dry*.38,rng.choice([9,10],size=n),idx)
        idx=np.where(rng.random(n)<shade*.85,rng.integers(0,3,size=n),idx)
        fallen=rng.random(n)<(.043 if bridge else .12)
        idx=np.where(fallen,rng.integers(12,16,size=n),idx)
        radius=np.asarray(radii)[idx]
        width=rng.uniform(.72,1.16,n)*np.where(fallen,1.,size)
        width=np.minimum(width,(clearance-.007)/radius)
        height=rng.uniform(.62,1.24,n)*(1-.33*dry+.19*pocket)*wear
        height*=1. if bridge else 1.22
        height=np.where(fallen,rng.uniform(.73,1.17,n),height)
        height=np.minimum(height,width*1.6)
        # Limit the full projected footprint for every rotation, including the
        # bent tip. No clipped blades, no roots on paving, no camera-space cards.
        assert np.all((width*radius)[keep]<clearance[keep]-.006)
        rot=rng.uniform(0,2*pi,n)
        if bridge:
            a=radians(48.187)
            points=points@np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])+[144.,61.]
        block=np.column_stack((points,np.full(n,.027),rot,width,height,idx))
        blocks.append(block[keep])
    samples=np.vstack(blocks)
    for i,p in enumerate(obj):
        selected=samples[samples[:,6]==i]
        if not len(selected):continue
        rot=np.zeros((len(selected),3));rot[:,2]=selected[:,3]
        place(group,p,selected[:,:3],rot,selected[:,[4,4,5]])
    print('SCHOOL SWARD',key,len(samples),'instances',sum(len(o.data.vertices) for o in obj),
          'prototype vertices',sum(samples[:,6]>=12),'dry leaves',flush=True)
