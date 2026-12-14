"""One new leaf crosses the sunlit reflecting basin. Tie its physical contact to the existing wave field."""
from math import sin,cos,exp,pi,sqrt
from mathutils import Quaternion,Vector
import numpy as np
import bpy,json
from film_grasslight import Grass
from filmleaves import _animate
from leaf_space import Frusta
import leaf_flight as flight,leaf_lamina as tissue

class Pool(Grass):
    def ring(self,xy,start):
        m,b=self.math,self.band
        root=next(n for n in self.n.ns if n.type=='BUMP'and 'Moving water' in n.label)
        base=self.upstream(root,'Height')
        sec=next(n for n in self.n.ns if n.label=='Seconds').outputs[0]
        t=m('SUBTRACT',sec,(start-1)/24.,label='First contact • seconds')
        fade=m('MULTIPLY',b(t,-.009,.062),b(t,.129,1.63,1.,0.))
        point=self.vec('MULTIPLY',self.p,(1.,1.,0.))
        vec=self.N('VectorMath',0,0,'distance from impact');vec.operation='DISTANCE'
        self.C(vec,0,point);self.C(vec,1,(*xy,0.))
        d=vec.outputs['Value']
        # Superposed dispersive gravity/capillary packets in a film 17 cm deep.
        amp=m('DIVIDE',fade,m('SQRT',m('MULTIPLY_ADD',d,13.8,1.)))
        for length,jitter,height in ((.108,-.71,.00037),(.056,.4,.00024)):
            k=2*pi/length
            omega=sqrt(9.81*k+.000072*k**3)
            group=(9.81+3*.000072*k*k)/(2*omega)
            crest=m('MULTIPLY_ADD',t,-group,d)
            width=m('MULTIPLY_ADD',t,.040,.119)
            env=m('DIVIDE',m('ABSOLUTE',crest),m('MAXIMUM',.092,width))
            window=b(env,.127,1.,height,0.)
            phase=m('MULTIPLY_ADD',k,d,m('MULTIPLY_ADD',t,-omega,jitter))
            wave=m('MULTIPLY',window,m('SINE',phase))
            base=m('MULTIPLY_ADD',wave,amp,base)
        self.C(root,'Height',base)
        self.arrange()

def add(sc,cam,spec):
    if spec['key']!='E01' or sc.get('ripples8'):return
    a,n=spec['start'],spec['count']
    report=json.loads(sc['Film Autumn report'])
    breeze=flight.Air(report['wind'],(report['seed']%10007)/10007*2*pi)
    z0=max((sc.objects['镜池 | 水膜'].matrix_world@Vector(v)).z for v in sc.objects['镜池 | 水膜'].bound_box)
    target=Vector((382.839,-375.674,z0+.021))
    track=flight.fly(145177,.0617,a,n,a+95,target,breeze,broad=True)
    mesh,verts,modes,area=tissue.blade(track.seed,track.radius,True,broad=True)
    flight.land(track,z0,verts,modes)
    j=track.contact;assert j>1
    start=track.frames[j]
    # Derive the centre of the disturbance from the first tip reaching the water.
    Q=np.asarray(Quaternion(track.quat[j]).to_matrix())
    pts=verts.copy();pts[:len(modes),2]+=modes@track.flex[j]
    world=pts@Q.T+track.xyz[j];p=world[np.argmin(world[:,2])]
    # On stone the motion routine keeps a minimum gap. Here the tip penetrates the meniscus.
    track.xyz[j,2]-=p[2]-z0+.00011
    dep=bpy.context.evaluated_depsgraph_get()
    hit,loc,_,_,ob,_=sc.ray_cast(dep,Vector((p[0],p[1],z0+.18)),(0,0,-1))
    assert hit and ob.name=='镜池 | 水膜' and abs(loc.z-z0)<.0001
    for i in range(j,len(track.frames)):
        t=(track.frames[i]-start)/24.
        adv=t-(1.-exp(-4.8*t))/4.8
        track.xyz[i,0]+=.049*adv+.0061*sin(2.3*adv)
        track.xyz[i,1]+=.021*adv+.0037*sin(1.7*adv)
        # The lowest point wets through while the rest of the fan floats.
        track.xyz[i,2]+=(1-exp(-10.1*t))*(-.00146+.00026*sin(6.511*t))
        track.quat[i]=Quaternion((0,0,1),adv*.228)@Quaternion(track.quat[i])
    kf=Frusta(sc,cam,a,n)
    ids=[i for i,f in enumerate(track.frames) if f%1==0 and a<=f<a+n]
    uv,depth=kf.project(track.xyz[ids]);vis=(uv.min(axis=1)>0)&(uv.max(axis=1)<1)
    v=int(start-a)
    print('IMPACT8',float(start-a),ob.name,p.round(5),'uv',uv[v].round(3),'span',np.nonzero(vis)[0][[0,-1]],'flag cover',sum((np.abs(uv[:,0]-.5)<.079)&(uv[:,1]>.41)&(uv[:,1]<.71)),flush=True)
    print('TRACE8',uv[::18].round(3).tolist())
    col=next(c for c in sc.collection.children if c.get('Film flight ID'))
    obj=_animate(col,'镜池 • 一叶',mesh,track);obj['Blade area (cm²)']=area*10000.
    tissue.flex(obj,verts,modes,track.frames,track.flex)
    Pool(ob.data.materials[0]).ring(p[:2],float(start))
    fr=int(start);sc.frame_set(fr,subframe=float(start-fr))
    sec=ob.data.materials[0].node_tree.nodes['Seconds'].outputs[0].default_value
    err=abs((start-1)-sec*24)
    dep=bpy.context.evaluated_depsgraph_get()
    tip=obj.evaluated_get(dep)
    mm=1000.*(min((tip.matrix_world@v.co).z for v in tip.data.vertices)-z0)
    print('SYNC8',err,'frames',mm,'mm',flush=True)
    assert err<.05 and abs(mm)<.49 and .1<uv[v,0]<.9 and .04<uv[v,1]<.25
    sc.frame_set(a);sc['ripples8']=True

