"""L04. A draught through the clear centre between the fabric panels at the south door."""
from math import sin,cos,pi
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from film_grasslight import Grass

def passing(sc):
    # Two students standing across from one another overlapped in projection.
    # Keep the same conversational spacing and each scan's separate groom.
    center=Vector((46.1284,1019.62445,0))
    R=Matrix.Rotation(.867,3,'Z')
    floor=[]
    for ob in sc.objects:
        if ob.type=='MESH' and ob.name in ('人行步道','建筑散水与场前硬地','停放区划线、硬化与灯座','主干路人行道','广场铺地','支路'):
            floor.append(BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],[f.vertices[:]for f in ob.data.polygons]))
    def height(x,y):
        v=[t.ray_cast((x,y,.75),(0,0,-1),.8)[0]for t in floor]
        return max([p.z for p in v if p is not None],default=-1.)
    done=[];xy=[];lows=[]
    for ob in sc.objects:
        if ob.type!='MESH' or 'instance_count' not in ob:continue
        a=ob.get('asset','')
        if a not in ('study_wool','groom_wool','study_letter','groom_letter','bin_pair'):continue
        me=ob.data;rot=me.attributes['rot']
        for v in me.vertices:
            p=ob.matrix_world@v.co
            if a=='bin_pair':
                if abs(p.x-46.9392)>.08 or abs(p.y-1011.9183)>.08:continue
                # Put the colour-coded recycling and waste flaps toward the pedestrian path.
                rot.data[v.index].vector.z=.138
                done.append(a)
            elif (p-center).xy.length<.8:
                target=center+R@(p-center)
                z0=height(p.x,p.y);z1=height(target.x,target.y)
                if z0<=0. or z1<=0.:
                    # Stay over the same sidewalk if its eastern boundary clips the arc.
                    target.x-=.69
                    z1=height(target.x,target.y)
                assert z1>0 and z0>0 and abs(z0-z1)<.061,(a,z0,z1)
                target.z+=z1-z0
                v.co=ob.matrix_world.inverted()@target
                rot.data[v.index].vector.z+=.867
                done.append(a)
                if a.startswith('study_'):xy.append(target);lows.append(z1)
        me.update()
    print('STUDENTS149',done,'base',lows,'distance',round((xy[0]-xy[1]).length,3)if len(xy)==2 else None,flush=True)
    assert len(xy)==2 and 1.16<(xy[0]-xy[1]).length<1.46 and 'bin_pair' in done

def waft(ob,frame,spec,detail):
    # A single affine shearing field per group, in local metres. Thin film,
    # steel edge weights, binding and the punched clear squares move as one.
    me=ob.data
    into=frame.inverted()@ob.matrix_world
    outward=into.inverted().to_3x3()
    slots=[m.name for m in me.materials]
    seen=set()
    for p in me.polygons:
        mat=slots[p.material_index]
        if detail and '门帘压边' not in mat:continue
        if not detail and not ('软门帘' in mat or mat in ('fabric_7e1c24','fabric_801923','glazing','charcoal','nickel')):continue
        u=into@p.center
        if .806<abs(u.x)<3.929 and -.113<u.y<.193 and .768<u.z<3.29:seen.update(p.vertices)
    indices=sorted(seen)
    assert len(indices)>45,(detail,len(indices))
    xyz=np.asarray([(into@me.vertices[v].co)[:] for v in indices])
    x,y,z=xyz.T
    assert np.min(z)>.74 and np.max(z)<3.31,(z.min(),z.max())
    basis=ob.shape_key_add(name='静止',from_mix=False)
    phase=1.01*x
    weight=np.clip((3.24-z)/2.43,0,1)
    swing=(.052+.046*np.exp(-np.square((np.abs(x)-.99)/.986)))*weight
    normal=outward@Vector((0,1,0))
    for j in range(2):
        key=ob.shape_key_add(name='穿堂风 '+str(j),from_mix=False)
        key.slider_min=-1.
        for v,d in zip(indices,swing*np.cos(phase+pi*.5*j)):
            key.data[v].co=basis.data[v].co+normal*float(d)
        for i in range(-2,spec['count']+3,2):
            t=i/24.
            key.value=(.602+.318*sin(2.37*t-.75))*sin(3.984*t+.196*sin(7.06*t)+j*pi*.5)
            key.keyframe_insert('value',frame=spec['start']+i)
    me.update()
    return len(indices)

class Steps(Grass):
    def wear(self):
        x,y,z=self.split(self.p)
        M,V,N,B,C=self.math,self.vec,self.noise,self.band,self.C
        dx=M('ABSOLUTE',M('SUBTRACT',x,44.49))
        passers=B(dx,.391,2.23,1.,0.)
        shade=N(V('MULTIPLY',self.p,(1.712,.644,1.)),1.,3.1,'Two-way traffic',.473)
        flecks=N(self.p,46.,2.5,'Granite cut aggregate',.12)
        trace=M('MULTIPLY',passers,B(shade,.223,.728,.187,1.))
        pale=self.mult(self.upstream(self.bs,'Base Color'),B(shade,.236,.724,.871,1.106))
        C(self.bs,'Base Color',self.mult(pale,(.808,.796,.773),trace))
        C(self.bs,'Roughness',M('MULTIPLY_ADD',trace,-.301,B(flecks,.189,.784,.579,.817)))
        self.arrange()

def add(sc,cam,spec):
    if spec.get('key')!='L04' or sc.get('Dining149'):return
    passing(sc)
    main=sc.objects['紫荆园 · 南入口 · 瓷砖双塔和校名构图']
    metal=sc.objects['L04 · 门厅双塔收口']
    bpy.context.view_layer.update()
    counts=[waft(ob,metal.matrix_world.copy(),spec,ob==metal)for ob in (main,metal)]
    for i,src in enumerate(main.data.materials):
        if src and src.name=='granite' and any(n.type=='BSDF_PRINCIPLED' for n in src.node_tree.nodes):
            replacement=src.copy();replacement.name='紫荆园 · 麻面花岗岩'
            Steps(replacement).wear();main.data.materials[i]=replacement
    sc.frame_set(spec['start']);sc['Dining149']=1
    print('FOYER149',counts,'linked door and trim points',flush=True)

