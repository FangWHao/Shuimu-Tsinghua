"""M01. A late-October sun arc, in real camera space. No optical retiming."""
import bpy,math,rig
from mathutils import Vector
def add(sc,cam,spec):
    if spec.get('key')!='M01' or sc.get("ME149"):return
    s=spec['start'];n=spec['count']
    moving=[r for r in sc.objects if 'm/s' in r and r.parent is None]
    for r in moving:
        r.hide_render=True
        for ob in r.children_recursive:ob.hide_render=True
    sun=sc.objects['Sun • 北京']
    # Anchor the disc to local solar elevation. The physical sky, HDRI and
    # direct emitter all use the same angular trajectory. Pull back the fall
    # of the exposure at the very end with the camera's EV ramp.
    last=None;steps=[];prev={};angles=[]
    for i in range(-2,n+2):
        t=i/(n-1)
        h=14+20/60+t*85/60
        f=s+i
        v=rig.solar(h,spec['day'])
        rig.lighting(sc,h,frame=f,day=spec['day'])
        angles.append(round(math.degrees(math.asin(v.z)),4))
        if last is not None:steps.append(v.angle(last))
        last=v
        # Lock to the same Euler branch through the half-turn of the HDRI.
        for tag in ['Sky alignment','Cloud alignment']:
            node=sc.world.node_tree.nodes.get(tag)
            if node is None:continue
            socket=node.inputs['Rotation']
            e=socket.default_value
            if tag in prev:
                while e[2]-prev[tag]>math.pi:e[2]-=2*math.pi
                while e[2]-prev[tag]<-math.pi:e[2]+=2*math.pi
            prev[tag]=e[2];socket.keyframe_insert('default_value',frame=f)
    sun.data.angle=math.radians(.83)
    sc['ME149']=1
    sc['Solar interval']='14:20 – 15:45 CST'
    sc.frame_set(s);bpy.context.view_layer.update()
    for i in [0,17,36,55,n-1]:
        sc.frame_set(s+i);bpy.context.view_layer.update()
        v=rig.solar(14+20/60+(i/(n-1))*85/60,spec['day'])
        ray=(sun.matrix_world.to_3x3() @ Vector((0,0,1))).normalized()
        assert (v-ray).length<.00015,(i,tuple(v),tuple(ray))
    sc.frame_set(s)
    print('SOLAR149',angles[2],angles[-3],len(moving),'traffic roots culled',round(math.degrees(max(steps)),3),'deg/frame',flush=True)

