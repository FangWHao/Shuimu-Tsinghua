"""Camera cart in true ENU metres, offsets in screen-right / world-up / towards target.
Each take holds its own optical axis, exposure and shutter. No frame transforms
are applied in post. Padding samples author the open and close of the shutter.
"""
from math import *
import mathutils
from mathutils import Vector, Euler
import bpy, json
def vec(x):return Vector(x) if isinstance(x,(list,tuple)) else x
def curve(c,t):
    if not isinstance(c,(list,tuple)):return c
    if len(c)==0:return 0.
    y=[vec(z) for z in c]
    while len(y)>1:
        y=[a*(1.-t)+b*t for a,b in zip(y,y[1:])]
    return y[0]
def studio(sc,spec):
    import scout
    anchor=spec['anchor']
    ob=next((o for o in sc.objects if o.type=='CAMERA' and o.name.split(' | ')[0]==anchor),None) or scout.temporary(sc,anchor)
    seed=spec.get('phase',.43)
    p0=Vector(spec.get('origin',ob.location))
    if 'aim' in spec:q0=Vector(spec['aim'])
    elif ob.get('target'):q0=Vector(ob['target'])
    else:
        r=next(t for t in scout.SHOTS if t[0]==anchor);q0=Vector(r[3])
    D=q0-p0;az=D.normalized()
    up=Vector((0,0,1));right=az.cross(up).normalized()
    lateral=Vector((az.x,az.y,0.)).normalized()
    def offset(v):return v.x*right+v.y*up+v.z*lateral
    s=spec['start'];n=spec['count'];end=s+n-1
    d=ob.data.copy();d.animation_data_clear()
    d.name='Optical path | '+spec['key']
    name=spec['key']+' | '+spec.get('title',anchor)
    cam=bpy.data.objects.new(name,d)
    group=bpy.data.collections.new('00 电影摄影 • '+spec['key'])
    sc.collection.children.link(group);group.objects.link(cam)
    sc.camera=cam;sc.frame_start=s;sc.frame_end=end
    sc.render.fps=24;sc.render.fps_base=1.
    d.sensor_width=36.;d.sensor_fit='HORIZONTAL'
    d.dof.use_dof=True
    d.dof.focus_object=None
    d.dof.aperture_fstop=spec.get('iris',d.dof.aperture_fstop if ob.data.dof.use_dof else 5.6)
    d.dof.aperture_blades=spec.get('blades',9);d.dof.aperture_rotation=.241
    d.dof.aperture_ratio=spec.get('oval',1.066)
    d.shift_y=spec.get('shift',d.shift_y);d.shift_x=spec.get('shift_x',0.)
    d.clip_start=spec.get('clip',min(.048,d.clip_start));d.clip_end=max(70000,d.clip_end)
    coeff=spec.get('ease',.33)
    v0=ob.get('exposure_add',0.)
    base=sc.view_settings.exposure+v0
    cam['reference']=anchor
    cam['movement_m']=json.dumps(spec.get('path',[]),ensure_ascii=False)
    cam['keyframes24']=n
    prev=None;track=[]
    for i in range(-3,n+3):
        f=i+s;u=i/(n-1)
        z=coeff*u*u*(3.-2.*u)+(1.-coeff)*u
        v=Vector((0.,0.,0.))
        p=p0+offset(curve(spec.get('path',[v]),z))
        q=q0+offset(curve(spec.get('pan',[v]),z))
        # A slight breathing movement is measured in image space, not
        # as a 2D wobble or a post-production camera shake.
        strength=spec.get('inertia',.0)
        T=i/24.
        mm=curve(spec.get('mm',ob.data.lens),z)
        if strength:
            angle=(q-p).length*36./mm/3840.
            q+=strength*angle*(right*(.91*sin(.884*T+seed)+.29*cos(2.813*T-2*seed)+.079*sin(6.029*T+seed))+
                up*(.77*cos(1.627*T+seed)+.21*sin(3.174*T+5*seed)+.077*cos(4.883*T)))
        direction=q-p
        rot=direction.to_track_quat('-Z','Y').to_euler()
        if prev is not None:rot.make_compatible(prev)
        prev=rot
        cam.rotation_euler=rot;cam.location=p
        d.lens=mm
        if 'focus' in spec:
            value=curve(spec['focus'],z)
        elif 'rack' in spec:
            r=spec['rack']
            tt=min(1.,max(0.,(u-r[0])/(r[1]-r[0])))
            tt=tt**3*(tt*(tt*6.-15.)+10.)
            value=1./((1.-tt)/r[2]+tt/r[3])
        elif ob.data.dof.use_dof:
            value=ob.data.dof.focus_distance+(direction.length-D.length)
        else:value=direction.length
        d.dof.focus_distance=max(.01,value)
        d.lens=mm*(1.+spec.get('breath',.0)*(1./max(.1,value)-1./D.length))
        cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
        d.keyframe_insert('lens',frame=f);d.dof.keyframe_insert('focus_distance',frame=f)
        ev=curve(spec.get('ev',0.),z)
        sc.view_settings.exposure=base+ev
        if isinstance(spec.get('ev'),list):
            sc.view_settings.keyframe_insert('exposure',frame=f)
        if 0<=i<n:
            track.append([f,*p,*q,d.lens,d.dof.focus_distance,sc.view_settings.exposure])
    sc.frame_set(s)
    return cam,track
