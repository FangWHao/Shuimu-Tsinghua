"""A folding display on the paved setback of C wing. Temporary, non-documentary prop."""
from pathlib import Path
from math import sin,cos,pi,radians
from mathutils import Vector,Matrix
from film_j03_finish import CORNER,ROT,box
from bpy_extras.object_utils import world_to_camera_view as view
import bpy,bmesh

def add(sc,cam,spec):
    if spec['key']!='J03' or sc.get('arcade8'):return
    # Surveyed in the C wing's local coordinates. Feet well outside the cycle lane.
    W=Matrix.Translation(Vector(CORNER))@Matrix.Rotation(ROT,4,'Z')
    T=W@Matrix.Translation((-28.51,3.397,.047))@Matrix.Rotation(radians(-66.6),4,'Z')
    case=bpy.data.materials['J03 • 烤漆窗梃']
    al=bpy.data.materials['J03 • 阳极氧化铝']
    trim=bpy.data.materials['J03 • 收口胶条']
    printmat=bpy.data.materials.new('六教 • 絮纹纸')
    printmat.use_nodes=True
    tree=printmat.node_tree;bs=tree.nodes.get('Principled BSDF')
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(Path(__file__).resolve().parents[1]/'assets/film/J03_exhibit.png'),check_existing=True)
    tex.extension='EXTEND'
    tree.links.new(tex.outputs[0],bs.inputs[0]);bs.inputs['Roughness'].default_value=.645
    bs.inputs['Specular IOR Level'].default_value=.26
    mats=[case,al,trim,printmat]
    bm=bmesh.new();uv=bm.loops.layers.uv.new('印刷')
    deg=-.153;C=cos(deg);S=sin(deg)
    def pos(x,h,n=0.):
        return (x,-.017+S*(1.465-h)+n*C,.022+h*C+n*S)
    def bar(i,x,h,n,dx,dy,dz):
        box(bm,i,*pos(x,h,n),dx,dy,dz,tilt=deg)
    deps=bpy.context.evaluated_depsgraph_get()
    for side in (-1.,1.):
        x=side*.335
        bar(0,x,.733,0,.032,.029,1.465)
        box(bm,0,x,.017-S*.732,.022+.733*C,.029,.027,1.465,tilt=-deg)
        for y in (-.017+S*1.465,.017-S*1.465):
            p=T@Vector((x,y,.10));hit,lo,_,_,o,_=sc.ray_cast(deps,p,(0,0,-1))
            assert hit and abs(lo.z-.047)<.0005 and '硬地' in o.name,o
            box(bm,2,x,y,.012,.038,.041,.024)
        box(bm,1,x,.0,.022+1.438*C,.036,.079,.033)
        box(bm,1,x,.0,.343,.012,.389,.015)
        bar(0,x*.938,.867,-.008,.016,.012,1.0)
    for h in (.264,.357,1.377,1.423):
        bar(0,0,h,0,.662,.026,.028)
    for h in (.361,1.375):
        bar(1,0,h,-.014,.643,.013,.011)
    box(bm,0,0,.017-S*1.161,.022+.304*C,.66,.027,.021,tilt=-deg)
    bar(2,0,.868,0,.64,.012,1.015)
    # UVs run left to right when entering from the avenue. A faint bow breaks the reflection.
    last=None
    for i in range(15):
        t=i/14
        edge=[bm.verts.new(pos(x,.369+t*.998,-.0076-.0023*sin(pi*t))) for x in (-.32,.32)]
        if last:
            face=bm.faces.new((last[0],last[1],edge[1],edge[0]))
            face.material_index=3
            for j,l in enumerate(face.loops):l[uv].uv=(int(j in (1,2)),t if j>=2 else t-1/14)
        last=edge
    me=bpy.data.meshes.new('课间 • 园中一日')
    for m in mats:me.materials.append(m)
    bm.to_mesh(me);bm.free();me.update()
    o=bpy.data.objects.new(me.name,me)
    sc.collection.objects.link(o);o.matrix_world=T
    bev=o.modifiers.new('折边','BEVEL');bev.width=.0016;bev.segments=2
    bev.limit_method='ANGLE'
    sc['arcade8']=True
    print('ARCADE8',len(me.polygons),'4 feet supported. 0.64 m x 0.998 m',flush=True)

