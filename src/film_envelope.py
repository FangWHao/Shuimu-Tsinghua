"""Ray-conservative camera and sunlight envelopes, evaluated over a whole take.
Only acts on a render copy. Full deformation continues between frames. Distant
leaves that move less than 0.58 optical pixel during an exposure can share a
centre-time wind sample. Cycles still integrates the full camera shutter.
"""
import numpy as np
from math import hypot,pi
from pathlib import Path
import bpy,rig
def project(sc,cam,spec,tracks):
    opts=spec['screen']
    t=np.array(tracks)[np.unique(np.linspace(0,len(tracks)-1,15).astype(int)),:]
    o=t[:,1:4]; f=t[:,4:7]-o
    up=np.array([0,0,1.])
    def norm(a):return a/np.linalg.norm(a,axis=1)[:,None]
    f=norm(f)
    right=norm(np.cross(f,up));u=norm(np.cross(right,f))
    w=18./t[:,7,None]
    c=cam.data
    xx=2*c.shift_x;yy=2*c.shift_y
    asp=sc.render.resolution_y/sc.render.resolution_x
    tests=np.array([norm(w*(1+xx)*f-right),norm(w*(1-xx)*f+right),
                    norm(w*(asp+yy)*f-u),norm(w*(asp-yy)*f+u)])
    d=np.einsum('kni,ni->kn',tests,o)
    L=np.array(rig.solar(spec['h'],spec.get('day',282)))
    guard=opts.get('guard',3.73)
    def accept(x,r,shadow=True):
        x=np.atleast_2d(x)
        v=np.einsum('mi,kni->mkn',x,tests)-d[None,:,:]
        span=np.asarray(r).reshape(-1,1,1)+guard
        if shadow and L[2]>.01:
            # Convex cone, interval clip the caster against all four planes.
            # Test both ends of the swept sphere along the sun ray.
            reach=np.clip((x[:,2,None,None]+span+2.1)/L[2],0.,opts.get('reach',172.))
            slope=np.einsum('kni,i->kn',tests,-L)[None,:,:]
            dist=-(v+span)/np.where(abs(slope)<1e-9,1.e-9,slope)
            a=np.maximum(0.,np.where(slope>0.,dist,-1.e6).max(1))
            b=np.minimum(reach[:,0,:],np.where(slope<=0.,dist,1.e6).min(1))
            return np.any(a<=b,axis=1)
        return ((v+span).min(1)>0.).any(1)
    stats={'culled':0,'wind':0,'groups':0,'samples':0,'verts':0}
    assets={ob.get('asset'):ob for ob in sc.objects if 'asset' in ob and 'instance_count' not in ob}
    winds={}
    for ob in sc.objects:
        if ob.type!='MESH' or ob.hide_render or ob.parent:continue
        if 'instance_count' in ob:
            k=ob['asset'];a=assets[k];nv=len(ob.data.vertices)
            pts=np.empty(nv*3,np.float32);size=np.empty_like(pts)
            ob.data.vertices.foreach_get('co',pts);ob.data.attributes['size'].data.foreach_get('vector',size)
            pts=pts.reshape(-1,3);size=size.reshape(-1,3)
            b=np.asarray(a.bound_box);lo=b.min(0);hi=b.max(0)
            scale=np.max(abs(size[:,:2]),axis=1)
            p=pts.copy();p[:,2]+=.5*(lo[2]+hi[2])*size[:,2]
            rad=np.maximum(np.linalg.norm(b[:,:2],axis=1).max()*scale,0.)
            r=np.hypot(rad,.5*(hi[2]-lo[2])*size[:,2])+1.
            mask=accept(p,r)
            if not np.any(mask) and opts.get('scatter',True):
                ob.hide_render=True
                stats['groups']+=1
                continue
            if a.get('animate')=='wind':
                view=accept(p,r,False)
                # Conservative top branch velocity, in m/s at full scale.
                z=np.maximum(.1,(hi[2]-.56)/9.44)
                speed=1.61*(.059+.009*max(abs(b[:,:2]).max(),1.))*z**1.79
                feet=p[view];loose=r[view]
                if len(feet):
                    dist=np.linalg.norm(feet[:,None,:]-o[None,:,:],axis=2)-loose[:,None]
                    amount=np.max((speed*size[view,2,None])*spec.get('shutter',.5)/24.*(3840.*t[None,:,7]/36.)/np.maximum(.1,dist))
                else:amount=0.
                winds[k]=max(winds.get(k,0.),amount)
            continue
        if 'asset' in ob or 'swim' in ob or ob.animation_data or ob.get('pump'):continue
        if opts.get('static',True):
            b=np.asarray(ob.bound_box);v=np.mean(b,axis=0)
            if not accept(v+ob.location[:],np.linalg.norm(b-v,axis=1).max()).any():
                ob.hide_render=True;stats['culled']+=1;stats['verts']+=len(ob.data.vertices)
    for k,v in winds.items():
        if v<=opts.get('maxwind',.58):
            assets[k].cycles.use_deform_motion=False
            stats['wind']+=1;stats['samples']+=len(assets[k].data.vertices)
    # Objects under hidden roofs can keep their proxies and all facade shading.
    if opts.get('maxwind',.58)>0:
        for ob in sc.objects:
            if 'instance_count' in ob and ob.get('asset') in winds:
                if not assets[ob['asset']].cycles.use_deform_motion:ob.cycles.use_deform_motion=False
    print('SHUTTER',stats,'max',sorted((round(float(x),2),k) for k,x in winds.items())[-7:],flush=True)
    return stats

