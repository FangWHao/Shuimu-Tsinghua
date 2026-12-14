"""Optional, nondestructive visibility pass for large editorial stills.
Used in a background process only. Preserves the original node graphs, the
sun, environment, every potentially visible object in the cone and off-axis
shadow casters within a wide guard band. Does not save back into the scene.
"""
import bpy, numpy as np
from mathutils import Vector
from math import tan
from collections import Counter
class Sector:
    def __init__(self,sc,guard,reach=None):
        self.sc=sc
        self.g=float(guard)
        self.reach=reach
        self.base=[ob for ob in sc.objects if ob.type in ('MESH','LIGHT','CURVE','FONT','VOLUME') and not ob.hide_render]
        self.original={o:o.hide_render for o in self.base}
        self.radius={ob.get('asset'):float(ob.get('unscaled_span',0.)) for ob in sc.objects if ob.type=='MESH' and 'asset' in ob and not ob.get('instance_count')}
        self.points={}
        self.markers={}
        self.bounds={}
        for ob in self.base:
            # Most placement groups cross the entire site. Test the real,
            # unsimplified point coordinates in world space before instancing.
            if ob.type=='MESH' and ob.get('instance_count') and 'size' in ob.data.attributes:
                v=ob.data.vertices
                if len(v)==0:continue
                p=np.empty(len(v)*3,dtype='f4');v.foreach_get('co',p)
                a=np.empty(len(v)*3,dtype='f4')
                ob.data.attributes['size'].data.foreach_get('vector',a)
                self.points[ob]=(p.reshape(-1,3),np.abs(a.reshape(-1,3)).max(axis=1)*(1.86*self.radius.get(ob['asset'],3.)+.375))
            elif ob.type=='LIGHT':
                if ob.data.type=='SUN':continue
                self.bounds[ob]=(np.array(ob.matrix_world.translation),10.)
            elif not (ob.animation_data or ob.parent):
                p=np.array([ob.matrix_world@Vector(y) for y in ob.bound_box])
                lo=p.min(axis=0);hi=p.max(axis=0)
                if ((hi-lo)<.00001).all():continue
                self.bounds[ob]=((hi+lo)/2.,np.linalg.norm(hi-lo)*.5+2.7)
    def apply(self):
        cam=self.sc.camera
        if cam.data.type!='PERSP':
            for ob,r in self.original.items():ob.hide_render=r
            return
        station=np.array(cam.matrix_world.translation)
        R=np.asarray(cam.matrix_world.to_3x3())
        # Frustum parallel planes conservatively expanded in metres. Use
        # the actual width/height and gate shift. A reflection in a canal
        # may look below the optical axis so only trim in azimuth.
        field=tan(cam.data.angle_x*.5)*(1.+2.*abs(cam.data.shift_x))*1.13+.068
        planar=(R[:,2]*-1)[:2]
        tilt=abs(R[2,2])
        plen=np.linalg.norm(planar)
        if plen>.001:planar/=plen
        side=np.array([planar[1],-planar[0]])
        horizontal=tilt<.97
        theta=field/max(.03,plen-field*tilt*max(.415,self.sc.render.resolution_y/self.sc.render.resolution_x))
        guard=self.g*(1.+theta*theta)**.5
        def inside(p,r):
            u=p[...,:2]-station[:2];d=u[...,0]*planar[0]+u[...,1]*planar[1]
            x=np.abs(u[...,0]*side[0]+u[...,1]*side[1])
            result=x<d*theta+guard+r*(1.+theta*theta)**.5 if horizontal else np.ones_like(d,dtype=bool)
            if self.reach:
                result&=np.sum(u*u,axis=-1)<(r+self.reach)**2
            return result
        visible=Counter()
        to_hide=set()
        if self.bounds:
            obs=list(self.bounds)
            ctr,rad=zip(*[self.bounds[ob] for ob in obs])
            keep=inside(np.array(ctr),np.array(rad))
            for ob,m in zip(obs,keep):
                if not m:to_hide.add(ob)
                else:visible[ob.type]+=1
        for ob,(p,r) in self.points.items():
            sel=inside(p,r)
            if not np.any(sel):
                to_hide.add(ob)
                continue
            # Keep the unmodified instance stream for all intersecting batches.
            # Full proxy, motion and existing GN selection behave identically.
            visible['instances']+=len(p)
        for ob in self.base:
            flag=(ob in to_hide)
            if ob.hide_render!=flag:ob.hide_render=flag
        print('Visibility',len(to_hide),'objects outside sector,',dict(visible),'guard',self.g,'reach',self.reach,flush=True)
