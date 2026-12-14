"""Editable camera-response and atmospheric passes. No pre-rendered background.
Cycles AOVs are sample filtered with geometry. There is no Z clamp at a matte edge.
The radiance model uses the projected depth, not brightness or a local-contrast mask."""
import bpy
from math import *
from mathutils import Vector
from pathlib import Path
TAG="Path to first surface"
ALT="Terrain height m"
def surfaces(sc):
    layer=sc.view_layers[0]
    if not any(a.name==TAG for a in layer.aovs):
        a=layer.aovs.add();a.name=TAG;a.type='VALUE'
    if not any(a.name==ALT for a in layer.aovs):
        a=layer.aovs.add();a.name=ALT;a.type='VALUE'
    import sys
    new='--legacy-air' not in sys.argv
    layer.use_pass_mist=new;layer.use_pass_z=False
    layer.use_pass_environment=new
    if new:
        mt=sc.world.mist_settings
        mt.use_mist=True;mt.falloff='LINEAR';mt.intensity=0.;mt.start=83000.;mt.depth=5000.
        print('Emission sky support',mt.start,mt.depth,flush=True)
    layer.pass_alpha_threshold=0.
    for m in bpy.data.materials:
        if not m.use_nodes:continue
        tr=m.node_tree;ns=tr.nodes
        if m.name.startswith(('landscape30','hills_','copse_','bole_','town_','cap_','remote')) and ALT not in ns:
            geo=next((n for n in ns if n.type=='NEW_GEOMETRY'),None)
            if geo is None:
                geo=ns.new('ShaderNodeNewGeometry');geo.location=(963,-763);geo.label='Surface elevation in metres'
            sep=ns.new('ShaderNodeSeparateXYZ');sep.location=(1204,-782)
            h=ns.new('ShaderNodeOutputAOV');h.name=h.aov_name=ALT;h.location=(1412,-756)
            tr.links.new(geo.outputs['Position'],sep.inputs[0]);tr.links.new(sep.outputs[2],h.inputs['Value'])
        if TAG in ns:continue
        out=next((n for n in ns if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if not out or not out.inputs['Surface'].is_linked:continue
        x,y=out.location
        cam=ns.new('ShaderNodeCameraData');cam.name='Distance, coverage filtered'
        cam.location=(x-213,y-641)
        a=ns.new('ShaderNodeOutputAOV');a.name=TAG;a.aov_name=TAG;a.location=(x,y-641)
        tr.links.new(cam.outputs['View Distance'],a.inputs['Value'])
    return layer
class Graph:
    def __init__(self,sc):
        layer=surfaces(sc)
        self.sc=sc
        self.nt=tree=bpy.data.node_groups.new('摄影 • 日光、空气与感光元件','CompositorNodeTree')
        sc.compositing_node_group=tree;sc.render.use_compositing=True
        tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
        self.ns=tree.nodes;self.link=tree.links.new
        self.image=self.node('RLayers',-1940,167,'Cycles')
        self.image.layer=layer.name
        self.beauty=self.image.outputs["Image"]
        self.path=self.image.outputs[TAG]
    def node(self,k,x,y,name):
        n=self.ns.new(('CompositorNode'+k) if not k.startswith(('Shader','NodeGroup')) else k)
        n.location=x,y;n.label=name;n.name=name
        return n
    def conn(self,n,i,v):
        if isinstance(v,bpy.types.NodeSocket):self.link(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    def math(self,op,x,y,label,*values,clamp=False):
        n=self.node('ShaderNodeMath',x,y,label);n.operation=op;n.use_clamp=clamp
        for i,v in enumerate(values):self.conn(n,i,v)
        return n.outputs[0]
    def drive(self,socket,expr,paths,index=-1):
        d=socket.driver_add('default_value',index).driver;d.type='SCRIPTED'
        for a,b in paths.items():
            v=d.variables.new();v.name=a
            ref=v.targets[0]
            if b.startswith('objects['):
                ref.id_type='OBJECT';ref.id=self.sc.objects[b.split('"')[1]];ref.data_path=b.split('].')[1]
            else:
                ref.id_type='SCENE';ref.id=self.sc;ref.data_path=b
        d.expression=expr
        return d
    def mix(self,mode,x,y,name,f,a,b):
        n=self.node('ShaderNodeMix',x,y,name)
        n.data_type='RGBA';n.blend_type=mode;n.clamp_factor=False
        for index,val in ((0,f),(6,a),(7,b)):self.conn(n,index,val)
        return n.outputs[2]
    def rgb(self,x,y,name,v):
        n=self.node('RGBToBW',x,y,name);self.conn(n,0,v)
        return n.outputs[0]
    def air(self):
        import sys
        if '--legacy-air' not in sys.argv:return self.atmosphere()
        # Analytic compression for near-surface haze. Above 200 m the strongest
        # density is in the bottom of the air column.
        op=self.math
        d=op('MAXIMUM',-1742,-199,'Ground to lens',self.path,0.)
        tau=op('MULTIPLY',-1539,-143,'Aerosol extinction',d,-.000124)
        self.drive(tau.node.inputs[1],'-0.000124/(1+max(0,alt-30)*0.00148)',{'alt':'camera.location.z'})
        trans=op('POWER',-1338,-154,'Direct throughput',2.71828183,tau)
        haze=op('SUBTRACT',-1143,-194,'In-scatter',1.,trans,clamp=True)
        frac=op('MULTIPLY_ADD',-1419,-463,'Horizon colour',d,.000058,-.162,clamp=True)
        sky=self.mix('MIX',-839,-530,'Aerial perspective',frac,(.398,.508,.677,1),(.802,.901,1.086,1))
        frame=self.mix('MIX',-561,115,'Near-ground extinction',haze,self.beauty,sky)
        return frame
    def sunward(self):
        # Compute a normalized view ray for every sensor sample. Camera-space
        # sun position follows both animated cameras and the animated lamp.
        # Camera roll is zero in the fixed rigs.
        uv=self.node('ImageCoordinates',-3541,-1092,'Film coordinates')
        self.conn(uv,0,self.beauty)
        c=self.node('ShaderNodeVectorMath',-3323,-1092,'Optical centre');c.operation='SUBTRACT'
        self.conn(c,0,uv.outputs['Normalized']);self.conn(c,1,(.5,.5,1.))
        self.drive(c.inputs[1],'0.5-sh*rx/ry',{'sh':'camera.data.shift_y','rx':'render.resolution_x','ry':'render.resolution_y'},1)
        d=self.node('ShaderNodeVectorMath',-3124,-1092,'Focal length and aspect');d.operation='MULTIPLY'
        self.conn(d,0,c.outputs[0]);self.conn(d,1,(.792,.453,1.))
        for i in range(2):
            self.drive(d.inputs[1],('sw/f' if not i else 'sw/f*ry/rx'),{'sw':'camera.data.sensor_width','f':'camera.data.lens','rx':'render.resolution_x','ry':'render.resolution_y'},i)
        a=self.node('ShaderNodeVectorMath',-2906,-1092,'View ray');a.operation='NORMALIZE';self.conn(a,0,d.outputs[0])
        b=self.node('ShaderNodeVectorMath',-2694,-1092,'Sun seen from the sensor');b.operation='DOT_PRODUCT';self.conn(b,0,a.outputs[0])
        targets={'sx':'objects["Sun • 北京"].rotation_euler.x','sz':'objects["Sun • 北京"].rotation_euler.z','cx':'camera.rotation_euler.x','cz':'camera.rotation_euler.z'}
        for j,ex in enumerate(['sin(sz-cz)*sin(sx)','cos(sx)*sin(cx)-cos(sz-cz)*sin(sx)*cos(cx)','cos(sx)*cos(cx)+cos(sz-cz)*sin(sx)*sin(cx)']):
            self.drive(b.inputs[1],ex,targets,j)
        forward=self.math('MAXIMUM',-2461,-1092,'Forward hemisphere',b.outputs['Value'],0.)
        return self.math('POWER',-2250,-1092,'Angular falloff',forward,4.65)
    def atmosphere(self):
        # A rectangular cut-off beyond the camera far clip makes Mist a filtered
        # world-sample count only. Environment is already multiplied by that count.
        op=self.math
        env=self.image.outputs['Environment']
        coverage=op('SUBTRACT',-1739,-421,'Hit coverage',1.,self.image.outputs['Mist'],clamp=True)
        mass=op('MAXIMUM',-1559,-367,'Normalize first-hit energy',coverage,.00005)
        d=op('DIVIDE',-1359,-224,'Distance conditioned on a hit',self.path,mass)
        import optics
        height=op('DIVIDE',-2251,-181,'Above valley floor',self.image.outputs[ALT],mass)
        h=op('MAXIMUM',-2048,-181,'Positive height',height,0.)
        rel=op('MULTIPLY_ADD',-1848,-181,'Upward path through aerosol',h,.000579,1.)
        tau=op('MULTIPLY',-1359,-44,'Ground-level depth',d,-.000106)
        self.drive(tau.node.inputs[1],'-0.000106/(1+max(0,alt-33)*0.00141)',{'alt':'camera.location.z'})
        depth=op('DIVIDE',-1146,-87,'Integrated optical depth',tau,rel)
        trans=op('POWER',-955,-112,'Direct throughput',2.71828183,depth)
        haze=op('SUBTRACT',-765,-122,'In-scatter',1.,trans,clamp=True)
        fwd=self.sunward()
        near=self.mix('MIX',-1962,-930,'Local aerosol',fwd,(.242,.364,.598,1.),(1.11,.804,.576,1.))
        far=self.mix('MIX',-1962,-1190,'Horizon airlight',fwd,optics.NEUTRAL,optics.FORWARD)
        frac=op('MULTIPLY_ADD',-1606,-786,'Multiple scattering',d,.000056,-.247,clamp=True)
        sky=self.mix('MIX',-1071,-706,'Aerial perspective',frac,near,far)
        fog=self.mix('MULTIPLY',-747,-433,'Haze on surfaces',1.,sky,coverage)
        total=self.mix('ADD',-581,-293,'Conserve visible sky samples',1.,fog,env)
        frame=self.mix('MIX',-372,78,'Near-ground extinction',haze,self.beauty,total)
        return frame
    def lens(self,v):
        g=self.node('Glare',-233,198,'Coating scatter')
        self.conn(g,'Image',v)
        for name,val in [('Type','Fog Glow'),('Quality','High'),('Threshold',1.04),('Smoothness',.36),('Strength',.089),('Saturation',.881),('Size',.347)]:self.conn(g,name,val)
        self.cor=c=self.node("ImageCoordinates",-103,751,"Sensor coordinates");self.conn(c,0,v)
        dis=self.node("ShaderNodeVectorMath",108,892,"Radius");dis.operation="DISTANCE"
        self.conn(dis,0,c.outputs['Normalized']);self.conn(dis,1,(.5,.5,0.))
        power=self.math("MULTIPLY",309,926,"r²",dis.outputs["Value"],dis.outputs["Value"])
        lum=self.math("MULTIPLY_ADD",536,889,"Lens falloff",power,-.305,1.)
        v=self.mix('MULTIPLY',779,346,'Relative illumination',1.,g.outputs[0],lum)
        # Slight in-camera saturation. AgX still provides highlight handling.
        n=self.node('HueSat',1038,346,'Daylight emulsion')
        self.conn(n,0,v);self.conn(n,'Saturation',1.064)
        return n.outputs[0]
    def grain(self,v):
        # Photon statistics scale with the square root of signal. The read noise
        # term is independent of subject detail. Keep it at sensor pixel scale.
        l=self.rgb(1213,-126,'Incoming signal',v)
        base=self.math('ADD',1429,-32,'Dark current',l,.004)
        rms=self.math('SQRT',1617,-32,'Shot noise',base)
        sigma=self.math('MULTIPLY',1838,-36,'Sensor gain',rms,.0247)
        noises=[]
        for i,k in enumerate((.0,18.911)):
            n=self.node('ShaderNodeTexWhiteNoise',818,-398-339*i,'Noise '+str(i))
            n.noise_dimensions='4D';self.conn(n,0,self.cor.outputs['Pixel']);self.conn(n,1,k)
            self.drive(n.inputs[1],str(k)+'+frame*.473',{})
            noises.append(n.outputs[0])
        value=self.math('ADD',1148,-532,'Triangular dither',*noises)
        zero=self.math('MULTIPLY_ADD',1370,-485,'Zero mean',value,.706,-.706)
        amount=self.math('MULTIPLY',2056,-54,'Luminance variation',sigma,zero)
        return self.mix('ADD',2306,373,'Sensor signal',1.,v,amount)
    def output(self,v):
        o=self.node('NodeGroupOutput',2676,428,'Digital negative')
        self.conn(o,0,v)
def compose(sc):
    g=Graph(sc)
    g.output(g.grain(g.lens(g.air())))

