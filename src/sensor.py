"""Editable lens and digital-camera response. No imported photograph or backplate.
Profiles are exposure experiments in the same Blender renderer, not calibrated
measurements of a particular camera. Spatial frequencies follow image width.
"""
from math import radians
import bpy
from emulsion import Graph
# solar / ambient / sky ratio, aerial density, detail, chroma, gain red/green/blue,
# lens spread, noise; separate exposure in the render settings
PRINT=('dayprint','sunprint','teleread','neg','fern','ginkgo','katydid')
STOCK={
'ginkgo':(2.316,1.129,.887,1.011,.339,1.131,(1.178,1.011,.846),.172,.0158,-1.139,'None'),
'fern':(2.174,1.055,.849,1.046,.231,.967,(1.123,1.013,.914),.258,.0138,-1.264,'None'),
'katydid':(1.649,.981,.687,.889,.174,1.128,(1.033,1.019,.971),.381,.0143,-.746,'None'),
'dayprint':(1.173,1.178,.623,.904,.074,.863,(1.012,1.015,1.041),.566,.0138,-.247,'None'),
'sunprint':(1.878,1.349,.887,1.215,.166,1.023,(1.13,1.012,.832),.324,.0162,-.067,'None'),
'teleread':(1.518,1.02,.921,.941,.114,1.027,(1.062,1.021,.967),.439,.0152,-.118,'None'),
'neg':(1.177,1.308,.946,1.002,.054,.903,(1.088,1.017,.961),.677,.0141,-.058,'None'),
'silk':(1.491,1.068,.978,1.032,.117,1.047,(1.041,1.027,1.002),.429,.0191,.192,'AgX - Medium High Contrast'),
'honey':(1.511,1.087,1.107,1.173,.113,1.091,(1.109,1.04,.941),.437,.018,.199,'AgX - High Contrast'),
'azure':(1.536,1.032,.0491,.918,.135,1.094,(.991,1.028,1.051),.389,.0182,.467,'AgX - Medium High Contrast'),
'glacier':(1.178,1.11,.0367,.916,.167,1.121,(.999,1.017,1.013),.318,.0217,.353,'AgX - Medium High Contrast'),
'kite':(1.519,1.131,.0724,.921,.116,1.091,(1.007,1.017,1.047),.443,.019,.216,'AgX - High Contrast'),
'pollen':(1.671,1.488,1.044,1.397,.111,1.077,(1.156,1.017,.815),.399,.0172,.329,'AgX - Medium High Contrast'),
'butter':(1.546,1.418,.944,1.371,.095,1.021,(1.106,.991,.832),.539,.0152,.369,'AgX - Medium High Contrast'),
'amber':(1.321,1.163,.982,.894,.146,1.035,(1.118,1.031,.879),.314,.0222,.113,'AgX - Medium High Contrast'),
'cirrus':(1.319,1.043,.897,.841,.162,.952,(1.038,1.018,1.014),.328,.0214,.125,'AgX - Medium High Contrast'),
'safflower':(1.467,1.016,1.089,1.181,.133,1.027,(1.14,1.033,.872),.372,.0232,.233,'AgX - Medium High Contrast'),
'umber':(1.041,1.019,.773,.813,.157,.982,(1.034,1.007,1.019),.341,.0201,.089,'AgX - High Contrast'),
'ivory':(1.184,.926,.782,.958,.143,.914,(1.05,1.025,1.008),.397,.0211,.256,'AgX - Medium High Contrast'),
'silver':(1.214,.889,1.018,.943,.118,1.056,(1.052,1.017,.973),.427,.0179,.216,'AgX - Medium High Contrast'),
'crystal':(1.237,.871,.942,.773,.142,1.027,(1.04,1.016,.991),.441,.0176,.154,'AgX - High Contrast'),
'leaf':(1.196,.841,1.108,.904,.119,1.091,(1.051,1.022,.967),.437,.0167,.279,'AgX - Medium High Contrast'),
'air':(1.139,.928,1.291,.684,.192,1.115,(1.048,1.017,.968),.594,.0151,.328,'AgX - High Contrast'),
'porch':(1.187,.927,1.168,.94,.131,1.045,(1.077,1.024,.996),.481,.0177,.368,'AgX - High Contrast'),
'shadow':(.974,1.139,1.247,1.047,.216,1.079,(1.042,1.008,.954),.53,.0192,.192,'AgX - Medium High Contrast'),
'slate':(1.141,.984,1.212,.827,.124,.981,(1.03,1.,.993),.423,.0166,.397,'AgX - Medium High Contrast')
}
def prepare(sc,profile):
    if profile not in STOCK:raise ValueError(profile)
    r=STOCK[profile]
    sun=bpy.data.objects["Sun • 北京"].data
    sc['Optical base EV']=sc.view_settings.exposure
    sc['Optical base look']=sc.view_settings.look
    sc['Optical base transform']=sc.view_settings.view_transform
    if profile in PRINT:sc.view_settings.view_transform='Standard'
    sc['Optical base angle']=sun.angle
    sun.energy*=r[0];sun.angle=radians(.569)
    import highcloud
    highcloud.layers(sc,{'silk':.613,'honey':.406,'cirrus':.873,'safflower':.767,'amber':.37,'butter':.201,'pollen':.146,'sunprint':.248,'dayprint':.561,'teleread':.783,'neg':.434,'katydid':.807,'fern':.283,'ginkgo':.253}.get(profile,0.))
    n=sc.world.node_tree.nodes
    n["Ambient"].inputs['Strength'].default_value*=r[1]
    n['Visible sky'].inputs['Strength'].default_value*=r[2]
    sc.view_settings.look=r[-1];sc.view_settings.exposure+=r[-2]
    if profile in ('azure','glacier','kite'):
        azure(sc,profile)
    sc['Optics']=profile
    return r
def azure(sc,code):
    # Clear autumn sky for shots looking across the mirror pool. Physical
    # multi-scattered skylight determines the gradient all the way up from
    # the street and continues into the glossy rays in the water.
    nt=sc.world.node_tree
    n=nt.nodes
    sky=n['Physical sky']
    if 'Daylight over the basin' not in n:
        mix=n.new('ShaderNodeMixRGB');mix.name=mix.label='Daylight over the basin'
        mix.location=(-218,-625)
        sky_color=n.new('ShaderNodeVectorMath');sky_color.name='Clear sky transmission'
        sky_color.operation='MULTIPLY';sky_color.location=(-522,-765)
        nt.links.new(sky.outputs[0],sky_color.inputs[0])
        nt.links.new(sky_color.outputs[0],mix.inputs[2])
        nt.links.new(n['Sky highlights'].outputs[0],mix.inputs[1])
    sc['aerosol baseline']=sky.aerosol_density
    sky.aerosol_density={'azure':.732,'glacier':.589,'kite':.879}[code]
    k={'azure':(.597,.877,1.073),'glacier':(.477,.733,1.038),'kite':(.886,.902,1.05)}[code]
    n['Clear sky transmission'].inputs[1].default_value=k
    n['Daylight over the basin'].inputs[0].default_value={'azure':.916,'glacier':.892,'kite':.731}[code]
    nt.links.new(n['Daylight over the basin'].outputs[0],n['Visible sky'].inputs[0])
def clear(sc):
    if sc.get('Optics','') not in STOCK:return
    r=STOCK[sc['Optics']]
    sun=bpy.data.objects["Sun • 北京"].data
    sun.energy/=r[0];sun.angle=sc.get('Optical base angle',radians(.85))
    n=sc.world.node_tree.nodes
    n["Ambient"].inputs['Strength'].default_value/=r[1]
    n['Visible sky'].inputs['Strength'].default_value/=r[2]
    sc.view_settings.exposure=sc.get('Optical base EV',0.0)
    sc.view_settings.view_transform=sc.get('Optical base transform','AgX')
    sc.view_settings.look=sc.get('Optical base look','AgX - Medium High Contrast')
    if sc['Optics'] in ('azure','glacier','kite'):
        n['Physical sky'].aerosol_density=sc['aerosol baseline']
        sc.world.node_tree.links.new(n['Sky highlights'].outputs[0],n['Visible sky'].inputs[0])
    sc['Optics']=''
    import highcloud
    highcloud.layers(sc,0.)
def spread(g,x,y,v,name,d):
    n=g.node('Blur',x,y,name)
    g.conn(n,'Image',v)
    g.conn(n,'Size',(d,d))
    return n.outputs[0]
def gain(g,x,y,f):
    return g.math('POWER',x,y,'Exposure factor',2.,f)
def camera(g,v,r):
    op=g.math
    # Small broad veiling glare and a near-field halo reduce contrast next to
    # highlights. In camera-linear space the total kernel weights sum to one.
    n=g.node('Glare',-124,455,'Scattered highlights')
    g.conn(n,'Image',v)
    for key,val in [('Type','Fog Glow'),('Quality','High'),('Threshold',.947),('Smoothness',.317),('Strength',.094),('Saturation',.784),('Size',.417)]:
        g.conn(n,key,val)
    illum=n.outputs[0]
    veiled=spread(g,123,503,illum,'Glass veiling glare',18.)
    w=g.ns['Glass veiling glare'].inputs['Size']
    for j in range(2):g.drive(w,'max(5.0,w*0.0162)',{'w':'render.resolution_x'},j)
    energy=g.mix('MIX',337,502,'Diffuse scattering',.019,illum,veiled)
    l=g.node('Lensdist',552,633,'Rectilinear lens')
    g.conn(l,'Image',energy);g.conn(l,'Type','Radial')
    g.conn(l,'Fit',True);g.conn(l,'Jitter',False)
    g.conn(l,'Dispersion',.00172)
    g.drive(l.inputs['Distortion'],'max(0.00017,min(0.0063,0.00177*(36.0/mm)**2))',{'mm':'camera.data.lens'})
    # MTF changes across the image, even after longitudinal focus.
    g.cor=co=g.node('ImageCoordinates',-483,1146,'Pixel sites');g.conn(co,0,l.outputs[0])
    d=g.node('ShaderNodeVectorMath',-269,1218,'Image height');d.operation='DISTANCE'
    g.conn(d,0,co.outputs['Normalized']);g.conn(d,1,(.5,.5,0.))
    rr=op('MULTIPLY',-62,1276,'Square radius',d.outputs['Value'],d.outputs['Value'])
    roll=op('MULTIPLY_ADD',165,1261,'Corrected corner falloff',rr,-.371,1.)
    model=spread(g,826,629,l.outputs[0],'Lens and optical low pass',1.718)
    strength=op('MULTIPLY_ADD',548,1226,'Off-axis softness',rr,.591,r[7],clamp=True)
    signal=g.mix('MIX',1049,754,'Optical response',strength,l.outputs[0],model)
    signal=g.mix('MULTIPLY',1274,758,'Relative illumination',1.,signal,roll)
    # Scene-referred white point and recalibration of red-green cross talk.
    signal=g.mix('MULTIPLY',1500,729,'Daylight calibration',1.,signal,(*r[6],1))
    # Softly limited two-scale local contrast on log luminance. No edge mask,
    # depth sharpening or dehaze. A wide, dark threshold limits chroma errors.
    luma=g.rgb(1694,422,'Sensor brightness',signal)
    positive=op('MAXIMUM',1895,593,'Full-well floor',luma,.0)
    comp=op('ADD',2099,522,'Read noise floor',positive,.0174)
    log=op('LOGARITHM',2307,475,'Relative stops',comp,2.)
    blur=spread(g,2528,492,log,'Small-scale development',2.178)
    surrounds=spread(g,2528,87,log,'Local adaptation',8.629)
    for j in range(2):g.drive(surrounds.node.inputs['Size'],'max(3.,w*.0061)',{'w':'render.resolution_x'},j)
    near=op('SUBTRACT',2746,568,'Detail',log,blur)
    mid=op('SUBTRACT',2746,76,'Structure',log,surrounds)
    hi=op('ARCTANGENT',2961,611,'Soft detail shoulder',near)
    mi=op('ARCTANGENT',2961,207,'Suppress halos',mid)
    delta=op('MULTIPLY_ADD',3172,542,'Local contrast',hi,2.083,mi)
    f=op('MULTIPLY',3382,563,'Texture response',delta,r[4])
    k=gain(g,3579,646,f)
    signal=g.mix('MULTIPLY',3807,746,'Local response',1.,signal,k)
    sat=g.node('HueSat',4059,758,'Camera chroma');g.conn(sat,0,signal);g.conn(sat,'Saturation',r[5])
    pre=set(g.ns)
    out=g.grain(sat.outputs[0])
    for n in g.ns:
        if n not in pre:n.location.x+=3401
    g.ns['Sensor gain'].inputs[1].default_value=r[8]
    return out
def develop(sc,profile):
    import optics
    optics.horizon(sc)
    r=prepare(sc,profile)
    g=Graph(sc)
    if profile in ('silk','honey','teleread','katydid'):
        import longglass
        base=longglass.integrate(g,r[3],profile)
    elif profile in ('azure','glacier','kite','silver','crystal','umber','ivory','cirrus','safflower','amber','butter','pollen','sunprint','dayprint','neg','fern','ginkgo'):
        import troposphere
        base=troposphere.integrate(g,r[3],profile)
    else:base=g.air()
    if 'Ground-level depth' in g.ns:
        g.drive(g.ns['Ground-level depth'].inputs[1],f'-0.000106*{r[3]}/(1+max(0,alt-33)*0.00141)',{'alt':'camera.location.z'})
    if profile in ('cirrus','safflower','amber','butter','pollen','sunprint','dayprint','neg','fern','ginkgo'):
        # Single-scattering veil in the forward lobe of the lens.
        # Derived live from the local direction of rays w.r.t. the lamp.
        a=g.ns['Forward hemisphere'].outputs[0]
        hot=g.math('POWER',-1601,-2291,'Solar aureole',a,7.88 if profile in ('pollen','sunprint','fern','ginkgo') else 23.671)
        broad=g.math('POWER',-1634,-2567,'Sidelight',a,1.761 if profile in ('butter','pollen','sunprint','fern','ginkgo') else 2.293 if profile=='amber' else 5.71)
        amount=g.math('MULTIPLY_ADD',-1322,-2324,'Veiling incidence',hot,6.517,broad)
        # Limit broad veiling glare when the objective is shaded, e.g.
        # behind walls or inside the lens hood of a supertelephoto.
        lum=g.rgb(-2174,-2688,'Radiance entering the objective',g.beauty)
        floor=g.math('MAXIMUM',-1941,-2710,'Low-light floor',lum,.003)
        ln=g.math('LOGARITHM',-1725,-2710,'Linear light in stops',floor,2.)
        av=g.node('Levels',-1512,-2690,'Log mean exposure');g.conn(av,'Image',ln)
        reach=g.math('MULTIPLY_ADD',-1315,-2590,'Flare support',av.outputs['Mean'],.672,3.286,clamp=True)
        hood=g.math('MULTIPLY',-1081,-2430,'Lens hood acceptance',reach,1.)
        g.drive(hood.node.inputs[1],'min(1.0,(59.0/mm)**1.47)',{'mm':'camera.data.lens'})
        active=g.math('MULTIPLY',-847,-2430,'Scattered daylight',hood,amount)
        f=g.math('MULTIPLY',-1103,-2175,'Scattering in lens',active,.042 if profile=='ginkgo' else .052 if profile=='fern' else .106 if profile=='sunprint' else .12 if profile=='pollen' else .1097 if profile=='butter' else .0671 if profile=='amber' else .0168 if profile=='safflower' else .00761)
        base=g.mix('ADD',-684,-2162,'Sunlight through optics',f,base,(1.27,.876,.579,1.))
        if profile in ('butter','pollen','sunprint','fern','ginkgo'):
            base=g.mix('ADD',-401,-2269,'Eyepiece scatter',g.math('MULTIPLY',-688,-2411,'Ambient veiling',hood,.0035 if profile=='ginkgo' else .00516 if profile=='fern' else .0117 if profile=='sunprint' else .0195 if profile=='pollen' else .01318),base,(1.191,.799,.718,1.))
    developed=camera(g,base,r)
    if profile in PRINT:
        import readout
        developed=readout.transfer(g,developed,profile)
    g.output(developed);g.ns['Digital negative'].location.x=7249 if profile in PRINT else 6192
    print('Sensor profile',profile,flush=True)

