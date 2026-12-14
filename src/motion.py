"""Wind, fabric and camera work. All motion lives in native keyframes; no embedded scripts."""
from math import *
import bpy
from mathutils import Vector
import numpy as np
def shape(o,kind,v):
    base=o.shape_key_add(name="Rest",from_mix=False)
    count=2
    if kind=='wind':
        # Centreline flex is zero at the base. Phase drifts from branch to branch.
        x,y,z=v.T
        u=np.maximum(z-.56,0)/9.44
        w=(u**1.79)*(.059+.009*np.sqrt(x*x+y*y))
        dx=.92*w;dy=.41*w;dz=-.012*u*u*(x*.73+.327*y)
        phase=.24*z+.16*x+.195*y
        per=96+(sum(ord(c) for c in o.name)%5)*12
        bias=sum(ord(c) for c in o.name)%17
        fs=range(1,1740,8)
        def morph(a):
            c=np.cos(phase+a);s=np.sin(phase+a)
            return np.stack((dx*c-.22*dy*s,dy*c+.44*dx*s,dz*c),1)
    elif kind in ('vine','flower','reed','grass'):
        x,y,z=v.T
        if kind=='vine':w=np.clip(-y/.135,0,1)**1.7*.0108
        else:w=np.maximum(z,0)**1.43*{'flower':.086,'reed':.066,'grass':.176}[kind]
        phase=3.89*x+3.14*y+1.7*z
        per={'vine':79,'reed':106,'grass':65,'flower':78}[kind]
        bias=sum(ord(c) for c in o.name)%37
        fs=range(1,1900,6)
        def morph(a):
            c=np.cos(phase+a);s=np.sin(phase+a)
            return np.stack((w*c,w*.619*s,-.21*w*c),1)
    elif kind in ('upward','cascade','foam'):
        x,y,z=v.T
        per={'upward':16,'cascade':17,'foam':26}[kind];bias=1;fs=range(1,1880,2)
        if kind=='upward':w=np.clip(z,0,5)*.016
        elif kind=='cascade':w=(.45+np.abs(z-1.65)*.32)*.032
        else:w=.011
        phase=(z*(-6.431 if kind=='upward' else 6.03)+x*5.181+y*7.684)
        def morph(a):
            c=np.cos(phase+a);s=np.sin(phase+a)
            return np.stack((w*c,w*.586*s,w*(.626*s-.325*c)),1)
    elif kind=='cloth':
        x,y,z=v.T
        u=np.maximum(0,x/3.)
        per=49;bias=0;fs=range(1,1740,3);count=4
        phase=-x*3.86+.73*z-.24*np.cos(z*2.5)
        def morph(a):
            band=0 if a<pi else 1
            if band==0:
                return np.stack((.051*u*np.sin(phase+a),.285*u**.76*np.cos(phase+a),.152*u**1.15*np.sin(phase+a)),1)
            p=phase*1.88+a-pi-.45*z
            return np.stack((.027*u*np.sin(p),.131*u*np.cos(p),.048*u*np.sin(p)),1)
    else:raise ValueError(kind)
    for j in range(count):
        key=o.shape_key_add(name=("清风" if kind=='wind' else "飘动")+f" • {j+1}",from_mix=False)
        key.slider_min=-1.;key.slider_max=1.
        a=j*pi/2
        key.data.foreach_set("co",np.ascontiguousarray(v+morph(a),dtype=np.float32).ravel())
        for f in fs:
            t=(f-1+bias)*2*pi/per
            if kind!='cloth':
                A=t+.22*sin(t*1.25)
                k=.73*cos(A-a)+.26*sin(1.83*t-a)
            else:
                A=(t*1.93+.33*sin(.5*t)) if j>1 else t
                k=.815*cos(A-a)+.18*sin(1.6*A-a)
            key.value=k;key.keyframe_insert("value",frame=f)


def swim(o,data):
    mode,yaw,speed,phase=data
    from mathutils import Euler
    xy=o.location.copy()
    origin=Vector((0,-.098,.119) if mode==1 else (0,.042,-.029) if mode==2 else (0,0,0))
    for f in range(1,1864,3 if mode==2 else 6):
        s=(f-1)/24.
        u=s*speed+.033*sin(1.31*s+phase)+.091*sin(.356*s+phase)
        off=.175*sin(.739*u+phase)-.175*sin(phase)
        x=sin(yaw)*u+cos(yaw)*off;y=-cos(yaw)*u+sin(yaw)*off
        a=yaw+.129*cos(.739*u+phase)+.016*cos(2.155*s+phase)
        z=.0031*sin(3.114*s+phase)+.0017*sin(5.493*s+phase)
        tilt=.023*sin(4.373*s+phase)
        roll=.027*sin(3.841*s+phase)
        body=Euler((tilt,roll,a),'XYZ')
        if mode==1:
            look=.39*sin(1.317*s+phase)*cos(.66*s+phase)
            dip=.081*cos(3.316*s+phase)+.035*sin(2.71*s+phase)
            rot=Euler((tilt+dip,roll*.7,a+look),'XYZ')
        elif mode==2:
            rot=Euler((.713*cos(8.71*s+phase),roll,a),'XYZ')
        elif mode==3:
            rot=Euler((0.,0.,a-.034*cos(.739*u+phase)),'XYZ');z=.0007*sin(4*s+phase)
            o.scale.y=.87+.084*sin(1.31*s+phase)+.043*cos(3*s)
            o.scale.x=1.028+.054*sin(2.108*s+phase)
            o.keyframe_insert("scale",frame=f)
        else:rot=body
        o.location=xy+Vector((x,y,z))+body.to_matrix()@origin-rot.to_matrix()@origin
        o.rotation_euler=rot
        o.keyframe_insert("rotation_euler",frame=f)
        o.keyframe_insert("location",frame=f)


def curves(o):
    act=o.animation_data.action
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                yield from bag.fcurves

def loop(fc,extrapolate=False):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
    if extrapolate:fc.extrapolation='LINEAR'
    else:fc.modifiers.new('CYCLES')

def samples(o,stage,asset,period,stack=None):
    """Absolute shape key cache, linear one-cycle playback. Includes last-to-first interpolation."""
    if stack is None:
        paths=(stage/(asset+'.samples'))
        stack=np.fromfile(paths,dtype='<f4').reshape((-1,len(o.data.vertices),3))
    base=o.shape_key_add(name='Rest / 0',from_mix=False)
    key=o.data.shape_keys
    key.use_relative=False
    base.interpolation='KEY_LINEAR'
    for i in range(1,len(stack)+1):
        block=o.shape_key_add(name='Cycle / %02d'%i,from_mix=False)
        block.interpolation='KEY_LINEAR'
        block.data.foreach_set('co',np.ascontiguousarray(stack[i%len(stack)],dtype=np.float32).ravel())
    assert abs(block.frame-10*len(stack))<.01,(block.frame,asset)
    for f,u in [(1,0.),(1+period,block.frame)]:
        key.eval_time=u;key.keyframe_insert('eval_time',frame=f)
    key.eval_time=0.
    for fc in curves(key):loop(fc)
    key.animation_data.action.name='Pose • '+asset+' • %df'%period

def plot(o,frames,values):
    """Bulk native curves avoid repeated dependency graph invalidation on long paths."""
    x=frames[0]
    for path,ix in values:o.keyframe_insert(path,index=ix,frame=x)
    for c in curves(o):
        vals=values[(c.data_path,c.array_index)]
        c.keyframe_points.add(len(frames)-1)
        c.keyframe_points.foreach_set("co",np.column_stack((frames,vals)).astype('f4').ravel())
        for k in c.keyframe_points:k.interpolation='LINEAR'
        c.update()
def rotate(ob,omega,initial=0.):
    for f in (1,577):
        ob.rotation_euler.x=initial+omega*(f-1)
        ob.keyframe_insert('rotation_euler',index=0,frame=f)
    ob.rotation_euler.x=initial
    for c in curves(ob):loop(c,True)
def traffic(sc,link,meta,assets):
    sc.frame_end=1740
    for j,row in enumerate(meta["props"].get("transit",[])):
        group=row['layer']
        title='%03d • '%(j+1)+row['name']
        def child(key,parent,where=(0.,0.,0.)):
            o=link(title+' | '+key,group,assets[key].data)
            # New catalogs arrive welded per shared mesh. Retain the old
            # modifier only when linking an existing legacy Blender object.
            if assets[key].modifiers.get("Continuous shading across UV seams"):
                wm=o.modifiers.new("Continuous shading across UV seams",'WELD')
                wm.merge_threshold=.000085
            o.parent=parent;o.location=where
            return o
        root=link(title,group,None)
        root.empty_display_size=.182
        root.empty_display_type='ARROWS'
        root['m/s']=row['speed']
        root['road']=row.get('way','')
        root.scale=(row.get('size',1.),)*3
        keys=np.asarray(row['curve'])
        f,x,y,z,a=keys.T[:5]
        motion={('location',0):x,('location',1):y,('location',2):z,('rotation_euler',2):np.unwrap(a)}
        # Parent the complete bicycle to the local longitudinal incline.
        # Legacy catalogs carry only the original five trajectory columns.
        if 'pitch' in row:motion['rotation_euler',0]=np.asarray(row['pitch'])
        plot(root,f,motion)
        if 'actor' in row:
            actor=child(row['actor'],root)
            if 'extras' in row:child(row['extras'],root)
        if 'body' not in row:continue
        child(row['body'],root)
        for key,pos,ang,scale in row.get('occupants',[]):
            obj=child(key,root,pos)
            obj.scale=(scale,)*3
            obj.rotation_euler.z=ang
        for key,pos,r in row['axles']:
            wheel=child(key,root,pos)
            rotate(wheel,-row['speed']/24./r)
        if row.get('crank'):
            ang=2*pi*row['phase']
            omega=2*pi/row['period']
            crank=child('ride_chain',root,(0,-.067,.273))
            rotate(crank,-omega,-ang)
            for side in (-1,1):
                ped=child('ride_pedal',crank,(.16*side,0,.164*side))
                rotate(ped,omega,ang)
    sc.frame_set(1)

