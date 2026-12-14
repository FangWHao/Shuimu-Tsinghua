"""Cycles water animation uses SI seconds. Prevent auto Bezier easing on the 24 fps time channel."""
import bpy
from motion import curves
def add(sc,cam,spec):
    done=[]
    for mat in bpy.data.materials:
        t=mat.node_tree
        if not t or not mat.users or not t.animation_data or not t.animation_data.action:continue
        sec=t.nodes.get('Seconds')
        if not sec or sec.type!='VALUE':continue
        for c in curves(t):
            if c.data_path!=sec.outputs[0].path_from_id('default_value'):continue
            if not all(abs(float(k.co[1])*24+1-k.co[0])<.001 for k in c.keyframe_points):continue
            for p in c.keyframe_points:p.interpolation='LINEAR'
            c.update()
            error=max(abs(24*c.evaluate(i*.5)+1-i*.5)for i in range(2*spec['start'],2*(spec['start']+spec['count'])))
            assert error<.001
            done.append((mat.name,round(error,6)))
    print('WATERCLOCK8',spec['key'],done,flush=True)

