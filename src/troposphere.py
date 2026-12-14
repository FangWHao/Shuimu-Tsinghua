"""Aerial perspective. Integrate a stratified aerosol layer with two-point
Gauss quadrature and a broad molecular floor. Everything is a live Blender
node, so a changed camera, solar vector or surface remains valid.
"""
from emulsion import ALT
from math import exp
def integrate(g,beta,profile):
    op=g.math
    # Recover the mean distance and altitude of the *covered* fraction only.
    # Preserve all unoccluded HDR sky rays verbatim before image formation.
    env=g.image.outputs['Environment']
    hit=op('SUBTRACT',-3736,565,'Hit fraction',1.,g.image.outputs['Mist'],clamp=True)
    mass=op('MAXIMUM',-3535,512,'Coverage floor',hit,.00001)
    path=op('DIVIDE',-3295,711,'Distance in metres',g.path,mass)
    alt=op('DIVIDE',-3284,411,'Endpoint in metres',g.image.outputs[ALT],mass)
    alt=op('MAXIMUM',-3081,488,'Positive altitude',alt,0.)
    # Vertical scale represents a fine-weather lower mixed layer. Above
    # the layer in-scatter is increasingly weighted towards skylight.
    H=298.0 if profile!='crystal' else 233.6
    nodes=[]
    for i,t in enumerate([.2113248654,.7886751346]):
        x,y=-2877,487-i*261
        altitude=op('MULTIPLY_ADD',x,y,'Path height %d'%(i+1),alt,-t/H,0.)
        g.drive(altitude.node.inputs[2],'max(0.,h)*'+str(-(1.-t)/H),{'h':'camera.location.z'})
        layer=op('POWER',x+208,y,'Aerosols %d'%(i+1),2.718281828,altitude)
        nodes.append(layer)
    both=op('ADD',-2451,411,'Quadrature sum',*nodes)
    density=op('MULTIPLY_ADD',-2244,398,'Integrated density',both,.386,.228)
    ground=op('MULTIPLY',-2224,745,'Optical depth at ground level',path,-.0000964*beta)
    tau=op('MULTIPLY',-1992,741,'Ray optical depth',ground,density)
    trans=op('POWER',-1784,741,'Transmittance',2.71828183,tau)
    haze=op('SUBTRACT',-1568,745,'Scattered fraction',1.,trans,clamp=True)
    g.sunward()
    f=g.ns['Forward hemisphere'].outputs[0]
    peak=op('POWER',-2193,-1362,'Haze phase peak',f,19.73)
    globe=op('POWER',-2173,-863,'Lower sky phase',f,3.83)
    valley=profile in ('umber','ivory')
    # Sky radiation after one and many scattering events. Extended paths
    # tend towards the radiance at the horizon. Haze does not turn white
    # when the upper half of the ray is above the mixed layer.
    low=g.mix('MIX',-1935,-953,'Low haze',globe,(.201,.296,.452,1.),(.523,.424,.365,1.))
    sun=g.mix('MIX',-1682,-899,'Narrow warm forward peak',peak,low,(1.294,.974,.669,1.))
    high=g.mix('MIX',-1932,-612,'High scattered light',peak,(.205,.318,.497,1.),(.572,.626,.736,1.))
    if valley:
        low=g.mix('MIX',-1935,-2034,'Late skylight',globe,(.126,.218,.391,1.),(.276,.298,.336,1.))
        fine=op('POWER',-2143,-1743,'Aureole',f,27.12)
        sun=g.mix('MIX',-1682,-1796,'Late sun',fine,low,(1.391,1.038,.693,1.))
        high=g.mix('MIX',-1932,-1507,'Blue air',fine,(.112,.237,.454,1.),(.411,.51,.738,1.))
    fraction=op('MULTIPLY_ADD',-1761,269,'Depth in the boundary layer',density,2.637 if valley else 1.947,-1.516 if valley else -.919,clamp=True)
    incident=g.mix('MIX',-1433,-625,'Direct and skylight balance',fraction,high,sun)
    import optics
    horizon=g.mix('MIX',-1518,-1230,'Distant horizon',g.ns['Angular falloff'].outputs[0],optics.NEUTRAL,optics.FORWARD)
    strength=op('MULTIPLY_ADD',-1270,-944,'Multiple scattering distance',path,.0000337 if valley else .0000463,-.746 if valley else -.714,clamp=True)
    mult=op('MULTIPLY',-1049,-850,'Multiple scattering factor',strength,density)
    if valley:
        mult=op('MULTIPLY',-1049,-1168,'Elevated shading',mult,.627)
    air=g.mix('MIX',-817,-668,'In-scatter colour',mult,incident,horizon)
    covered=g.mix('MULTIPLY',-587,-511,'Covered in-scatter',1.,air,hit)
    total=g.mix('ADD',-374,-356,'Preserve visible sky',1.,covered,env)
    return g.mix('MIX',-198,46,'Aerial perspective',haze,g.beauty,total)

