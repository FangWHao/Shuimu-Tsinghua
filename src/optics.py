"""Calibrated environment lighting, aerial perspective and gentle optical bloom."""
from pathlib import Path
import bpy,json
from math import *
from mathutils import Euler,Vector,Matrix
from palette import Nodes,ROOT
SKY=ROOT/'assets/sky'
data=json.loads((SKY/'sky.json').read_text(encoding='utf8'))
cloud=json.loads((SKY/'kloofendal_38d_partly_cloudy_puresky.json').read_text(encoding='utf8'))
def environment(sc,n,bg,sky):
    N=n.node;C=n.conn
    tex=N('TexCoord',-1667,-114)
    map=N('Mapping',-1420,-114,'Sky alignment');map.vector_type='VECTOR'
    env=N('TexEnvironment',-1160,-65,'Autumn • sky reflections')
    env.image=bpy.data.images.load(str(SKY/(data['id']+'.hdr')),check_existing=True)
    C(map,'Vector',tex.outputs['Generated']);C(env,'Vector',map.outputs[0])
    # Directional illuminance is supplied only by the solar lamp.
    a=N('VectorMath',-842,-41,'Limit the sun disc');a.operation='MINIMUM'
    C(a,0,env.outputs[0]);C(a,1,(4.4,4.73,4.84))
    b=N('VectorMath',-587,-140,'Sky luminance');b.operation='SCALE'
    # Match the sun azimuth without tilting either photographic horizon. A weak high cloud field
    # supplies reflection detail even on facades facing away from the sun.
    scale=N('VectorMath',-846,-381,'Normalise sky exposure');scale.operation='MULTIPLY'
    clouds=N('TexEnvironment',-1160,-494,'Broken cirrus • Kloofendal')
    clouds.image=bpy.data.images.load(str(SKY/(cloud['id']+'.hdr')),check_existing=True)
    mc=N('Mapping',-1420,-614,'Cloud alignment');mc.vector_type='VECTOR'
    C(mc,'Vector',tex.outputs['Generated']);C(clouds,'Vector',mc.outputs[0])
    C(scale,0,clouds.outputs[0])
    k2=data['median']/cloud['median']
    C(scale,1,(k2*.956,k2*1.036,k2*1.157))
    raw=n.mix('MIX',a.outputs[0],scale.outputs[0],.581,-574,-451,'High clouds')
    clipped=N('VectorMath',-328,-454,'Sky highlights');clipped.operation='MINIMUM'
    C(clipped,0,raw);C(clipped,1,(4.56,4.66,4.84))
    C(b,0,clipped.outputs[0]);C(b,'Scale',3.223)
    c=n.mix('MIX',sky.outputs[0],b.outputs[0],.497,-240,500,'Physical sky + observed cloud')
    C(bg,0,c);bg.location=(83,495)
    camera=N('Background',35,57,'Visible sky');C(camera,0,clipped.outputs[0]);C(camera,'Strength',3.265)
    ray=N('LightPath',-488,-350);p=N('Math',-178,-185);p.operation='MAXIMUM'
    C(p,0,ray.outputs['Is Camera Ray']);C(p,1,ray.outputs['Is Glossy Ray'])
    mix=N('MixShader',308,336);C(mix,0,p.outputs[0]);C(mix,1,bg.outputs[0]);C(mix,2,camera.outputs[0])
    out=next(v for v in n.ns if v.type=='OUTPUT_WORLD');out.location=(597,330)
    C(out,'Surface',mix.outputs[0]);horizon(sc)
def orientation(sc,vec,frame=None):
    n=sc.world.node_tree.nodes
    if 'Sky alignment' not in n:return
    az=atan2(vec.y,vec.x);el=asin(vec.z)
    R=Matrix.Rotation
    for key,hdri in [('Sky alignment',data),('Cloud alignment',cloud)]:
        if key not in n:continue
        mat=R(hdri['azimuth']-az,3,'Z')
        inp=n[key].inputs['Rotation'];inp.default_value=mat.to_euler()
        k=n[key].inputs['Scale']
        k.default_value=(1.,1.,max(.44,min(2.89,tan(hdri['elevation'])/tan(max(.045,el)))))
        if frame:
            inp.keyframe_insert('default_value',frame=frame)
            k.keyframe_insert('default_value',frame=frame)
    if 'Aerosol • sun disc' in n:
        orientation_air(n,vec,frame)
    power=n['Visible sky'].inputs['Strength']
    power.default_value=2.882*max(.072,min(1.,(vec.z+.045)/.45))**.81
    if frame:
        power.keyframe_insert('default_value',frame=frame)
def compose(sc):
    import emulsion
    return emulsion.compose(sc)
def classic_compositor(sc):
    mt=sc.world.mist_settings;mt.start=26.;mt.depth=75000.;mt.falloff='LINEAR';mt.intensity=0.;mt.use_mist=True
    bpy.context.view_layer.use_pass_mist=True
    bpy.context.view_layer.use_pass_z=True
    bpy.context.view_layer.pass_alpha_threshold=0.0
    net=bpy.data.node_groups.new('摄影 • 空气透视与镜头辉光','CompositorNodeTree')
    sc.compositing_node_group=net;sc.render.use_compositing=True
    net.interface.new_socket(name='Image',in_out='OUTPUT',socket_type="NodeSocketColor")
    ns=net.nodes;link=net.links.new
    def add(t,x,y,label):
        n=ns.new(t);n.location=(x,y);n.label=label;n.name=label;return n
    image=add('CompositorNodeRLayers',-709,103,'Cycles')
    mist=image.outputs['Mist']
    # Segment transmittance. Ground-level beta = 9.9e-5 per metre.
    # Thin the mean air column with observer height. Disable for map views.
    def op(oper,x,y,first,second,label):
        n=add('ShaderNodeMath',x,y,label);n.operation=oper
        for i,sock in enumerate([first,second]):
            if isinstance(sock,bpy.types.NodeSocket):link(sock,n.inputs[i])
            else:n.inputs[i].default_value=sock
        return n
    # Transparent background samples can leak through the otherwise filtered Mist channel.
    # Keep edge antialiasing in the Mist pass, cap outliers to the depth of the first physical surface.
    image.location=(-1687,161)
    z=image.outputs.get("Depth") or image.outputs.get("Z")
    zd=op('MULTIPLY',-1421,24,z,.00001338,'First hit in metres')
    limit=op('ADD',-1240,59,zd.outputs[0],.00021,'Small allowance')
    bound=op('MINIMUM',-940,-132,limit.outputs[0],mist,'Limit distant rays at glass')
    minimum=op('MULTIPLY',-1210,-454,zd.outputs[0],.947,'Bound dark outliers at glass')
    lower=op('MAXIMUM',-918,-391,minimum.outputs[0],bound.outputs[0],'Consistent glass depth')
    # At the silhouette a sky-depth sample still contains filtered mountain colour.
    # Keep the filtered distance only across that transition to avoid a dark 1 px seam.
    sky=op('GREATER_THAN',-1154,-733,zd.outputs[0],1.021,'Infinite depth')
    finite=op('LESS_THAN',-1494,-816,mist,.9977,'Terrain in pixel')
    joint=op('MULTIPLY',-919,-971,sky.outputs[0],finite.outputs[0],'Silhouette')
    alt=op('MINIMUM',-660,-1133,mist,.831,'Upper slope')
    transition=add('ShaderNodeMix',-929,-1192,'Filtered horizon')
    transition.data_type='FLOAT'
    link(joint.outputs[0],transition.inputs[0]);link(lower.outputs[0],transition.inputs[2]);link(alt.outputs[0],transition.inputs[3])
    mist=transition.outputs[0]
    a=op('MULTIPLY',-704,-269,mist,-7.425,'Air density')
    try:
        d=a.inputs[1].driver_add('default_value').driver;v=d.variables.new()
        v.name='alt';v.targets[0].id_type='SCENE';v.targets[0].id=sc;v.targets[0].data_path='camera.location.z'
        d.expression='-7.425/(1+max(0,alt-40)*0.00114)'
    except Exception as err:print('Constant atmosphere',err)
    e=op('POWER',-496,-247,2.718281828,a.outputs[0],'Transmittance')
    f=op('SUBTRACT',-309,-231,1.,e.outputs[0],'Inscatter')
    st=op('SUBTRACT',-707,-520,1,mist,'Fade to horizon')
    smooth=op('MULTIPLY',-496,-506,st.outputs[0],7.15,'Keep sky');smooth.use_clamp=True
    b=op('MULTIPLY',-107,-278,f.outputs[0],smooth.outputs[0],'Air column')
    mix=add('ShaderNodeMix',75,98,'Aerial perspective');mix.data_type='RGBA';mix.blend_type='MIX'
    link(b.outputs[0],mix.inputs[0]);link(image.outputs['Image'],mix.inputs[6]);mix.inputs[7].default_value=(.469,.546,.684,1)
    # Multiple scatter brightens the much longer paths towards the true horizon.
    dist=op('MULTIPLY',-698,-797,mist,2.239,'Far terrain')
    slope=op('SUBTRACT',-461,-777,dist.outputs[0],.065,'Low horizon');slope.use_clamp=True
    color=add('ShaderNodeMix',-137,-683,'Long path airlight');color.data_type='RGBA';color.blend_type='MIX'
    link(slope.outputs[0],color.inputs[0])
    color.inputs[6].default_value=(.465,.546,.684,1);color.inputs[7].default_value=(.791,.872,1.008,1)
    link(color.outputs[2],mix.inputs[7])
    glare=add('CompositorNodeGlare',346,114,'Subtle glow')
    glare.inputs['Type'].default_value='Fog Glow';glare.inputs['Quality'].default_value='Medium'
    glare.inputs['Threshold'].default_value=1.757;glare.inputs['Strength'].default_value=.056
    glare.inputs['Size'].default_value=.281;glare.inputs['Saturation'].default_value=.88
    link(mix.outputs[2],glare.inputs['Image'])
    out=add('NodeGroupOutput',656,121,'Film')
    link(glare.outputs[0],out.inputs[0])


NEUTRAL=(.512,.741,1.115,1.)
FORWARD=(2.587,2.161,1.662,1.)
def orientation_air(n,vec,frame=None):
    a=n['Aerosol • sun disc'].inputs[1];a.default_value=vec
    if frame:a.keyframe_insert('default_value',frame=frame)
def horizon(sc):
    """Match the apparent zeroth altitude of both skies to long path scatter."""
    world=sc.world;tree=world.node_tree;nodes=tree.nodes
    if 'Aerosol • sun disc' in nodes:return
    if 'Near horizon' in nodes:
        for name in ("Near horizon","Sky gradient","Distant airlight","Altitude"):
            if name in nodes:nodes.remove(nodes[name])
    if 'Visible sky' not in nodes:return
    camera=nodes['Visible sky'];camera.location=(261,-361)
    mix=nodes.get('Mix Shader') or next(n for n in nodes if n.type=='MIX_SHADER')
    geom=next(o for o in nodes if o.type=='TEX_COORD')
    def add(k,name,x,y):
        n=nodes.new("ShaderNode"+k);n.name=n.label=name;n.location=(x,y);return n
    z=add('SeparateXYZ','Altitude',-495,-906)
    tree.links.new(geom.outputs['Generated'],z.inputs[0])
    # The world vector points to the sky for a zenith ray.
    r=add('MapRange','Near horizon',-176,-925);r.interpolation_type='SMOOTHERSTEP'
    r.inputs[1].default_value=-.009
    r.inputs[2].default_value=.084
    r.clamp=True
    tree.links.new(z.outputs[2],r.inputs[0])
    air=add("Background","Distant airlight",163,-723)
    v=add('VectorMath','Aerosol • sun disc',-587,-1322);v.operation='DOT_PRODUCT'
    tree.links.new(geom.outputs['Generated'],v.inputs[0])
    clip=add('Math','Forward hemisphere',-350,-1348);clip.operation='MAXIMUM';clip.inputs[1].default_value=0.
    tree.links.new(v.outputs['Value'],clip.inputs[0])
    fall=add('Math','Angular falloff',-138,-1348);fall.operation='POWER';fall.inputs[1].default_value=4.65
    tree.links.new(clip.outputs[0],fall.inputs[0])
    warm=add('MixRGB','Haze colour',115,-1300);warm.inputs[1].default_value=NEUTRAL;warm.inputs[2].default_value=FORWARD
    tree.links.new(fall.outputs[0],warm.inputs[0]);tree.links.new(warm.outputs[0],air.inputs[0])
    if (sun:=bpy.data.objects.get("Sun • 北京")):
        orientation_air(nodes,sun.rotation_euler.to_matrix()@Vector((0.,0.,1.)))
    air.inputs['Strength'].default_value=1.
    blend=add("MixShader","Sky gradient",489,-553)
    tree.links.new(r.outputs[0],blend.inputs[0])
    tree.links.new(air.outputs[0],blend.inputs[1]);tree.links.new(camera.outputs[0],blend.inputs[2])
    tree.links.new(blend.outputs[0],mix.inputs[2])

