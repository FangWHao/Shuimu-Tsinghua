"""Two-scale cirrostratus layer.
A high transmissive sheet modulates direct and sky visibility in Cycles.
It is not part of the camera image. The plate for visible cloud detail
comes from the independently aligned CC0 HDR sky in optics.py."""
import bpy
from mathutils import Vector
from math import *
NAME='卷层云 • 地表日照'
def layers(sc,strength=1.0):
    sun=bpy.data.objects["Sun • 北京"]
    vec=sun.rotation_euler.to_matrix()@Vector((0.,0.,1.))
    if NAME in sc.objects:
        ob=sc.objects[NAME]
        ob.hide_render=strength<=.0
        if strength<=.0:return
        nodes=ob.data.materials[0].node_tree.nodes
        nodes['Optical transmission'].inputs[3].default_value=1.-min(.89,.717*strength)
        return
    if not strength:return
    air=bpy.data.meshes.new(NAME)
    # Span the visible basin including its penumbra. Zero thickness.
    air.from_pydata([(-94500.,-94500.,0.),(94500.,-94500.,0.),(94500.,94500.,0.),(-94500.,94500.,0.)],[],[(0,1,2,3)])
    ob=bpy.data.objects.new(NAME,air)
    ob.visible_camera=False;ob.visible_diffuse=False;ob.visible_glossy=False
    ob.visible_transmission=False;ob.visible_volume_scatter=False;ob.visible_shadow=True
    ob.hide_select=True;ob.display_type='BOUNDS';ob.hide_viewport=True
    col=next((c for c in bpy.data.collections if sun.name in c.objects),sc.collection)
    col.objects.link(ob)
    mat=bpy.data.materials.new('透日 • 非均匀云层')
    mat.use_nodes=True;air.materials.append(mat)
    ob.location.z=2814.
    nt=mat.node_tree;ns=nt.nodes
    ns.clear()
    def add(key,name,x,y):
        n=ns.new('ShaderNode'+key);n.label=n.name=name;n.location=(x,y)
        return n
    def l(a,b):nt.links.new(a,b)
    # Use local cloud coordinates. The soft patch creeps to the south east.
    tex=add('TexCoord','Cirrus field',-1200,380)
    mp=add('VectorMath','Shear',-965,380);mp.operation='MULTIPLY'
    mp.inputs[1].default_value=(.000739,.001453,.001)
    l(tex.outputs['Object'],mp.inputs[0])
    nc=add('TexNoise','Broad layers · ~1350 m',-721,513)
    for name,val in [('Scale',1.),('Detail',4.5),('Roughness',.598),('Distortion',.336)]:nc.inputs[name].default_value=val
    nc2=add('TexNoise','Fine strands · ~227 m',-721,124)
    for name,val in [('Scale',5.93),('Detail',4.),('Roughness',.518),('Distortion',.574)]:nc2.inputs[name].default_value=val
    for n in (nc,nc2):l(mp.outputs[0],n.inputs['Vector'])
    v=add('Math','High frequency density',-459,75);v.operation='MULTIPLY'
    v.inputs[1].default_value=.253;l(nc2.outputs[0],v.inputs[0])
    v0=add('Math','Total cloud density',-226,319);v0.operation='MULTIPLY_ADD'
    l(nc.outputs[0],v0.inputs[0]);v0.inputs[1].default_value=.747;l(v.outputs[0],v0.inputs[2])
    density=add('MapRange','Optical transmission',6,410)
    density.clamp=True;density.interpolation_type='SMOOTHERSTEP'
    l(v0.outputs[0],density.inputs[0])
    for i,a in enumerate((.333,.564,1.-min(.89,.717*strength),.999)):
        density.inputs[i+1].default_value=a
    out=add('OutputMaterial','Output',535,392)
    tr=add('BsdfTransparent','Broken high cloud',269,392)
    l(density.outputs[0],tr.inputs[0]);l(tr.outputs[0],out.inputs[0])
    for i,u in enumerate((9.71,-3.38)):
        # Modest late afternoon wind speed. About 9.7 m/s eastward.
        dr=ob.driver_add('location',i).driver;dr.type='SCRIPTED'
        dr.expression=f'{(-7344.0 if not i else -3892.0)}+{u}*frame/24.0'
    ob['type']='Procedural attenuation of direct sunlight · inferred'

