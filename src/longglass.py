"""Extra boundary layer and the small loss of spatial coherence in a
telephoto view. Blender compositor, calibrated in output pixels and metres.
"""
def integrate(g,beta,stock):
    op=g.math
    low_sun=stock=='honey'
    hit=op('SUBTRACT',-3736,565,'Hit fraction',1.,g.image.outputs['Mist'],clamp=True)
    mass=op('MAXIMUM',-3535,512,'Coverage floor',hit,.00001)
    path=op('DIVIDE',-3295,711,'Distance in metres',g.path,mass)
    alt=op('DIVIDE',-3284,411,'Endpoint above plain',g.image.outputs['Terrain height m'],mass)
    alt=op('MAXIMUM',-3081,488,'Positive altitude',alt,0.)
    g.sunward()
    f=g.ns['Forward hemisphere'].outputs[0]
    lobe=op('POWER',-2141,-1328,'Warm dust against sun',f,7.71)
    aureole=op('POWER',-2127,-1599,'Near disc',f,44.2)
    # Mixture of blowing dust in the first few hundred metres and a higher
    # aerosol mass above the district. No dependence on the distance colour.
    def depth(H,k,x,y,name):
        vs=[]
        for j,t in enumerate([.1127016654,.5,.8872983346]):
            h=op('MULTIPLY_ADD',x,y-j*251,name+' / height '+str(j),alt,-t/H,0.)
            g.drive(h.node.inputs[2],'max(0.,h)*'+str(-(1.-t)/H),{'h':'camera.location.z'})
            d=op('POWER',x+195,y-j*251,name+' / density '+str(j),2.71828183,h)
            vs.append(d)
        u=op('ADD',x+397,y,name+' / tails',vs[0],vs[2])
        v=op('MULTIPLY_ADD',x+598,y,name+' / column',vs[1],1.6,u)
        return op('MULTIPLY',x+805,y,name+' / extinction',v,k*beta/3.6)
    low=depth(224.,.000039,-2893,1296,'Lower boundary')
    upper=depth(1417.,.000077,-2888,462,'Upper boundary')
    optical=op('ADD',-1819,1259,'Aerosol density',low,upper)
    tau=op('MULTIPLY',-1612,1182,'Layered optical depth',optical,path)
    trans=op('POWER',-1424,1093,'Beer transmittance',.367879441,tau)
    opacity=op('SUBTRACT',-1229,1187,'Scatter',1.,trans,clamp=True)
    # Warm radiation in the forward direction near the horizon. Cooler in
    # the higher layer, especially on slopes facing away from the light.
    back=(.207,.276,.344,1.) if not low_sun else (.256,.295,.362,1.)
    sun=(.577,.498,.454,1.) if not low_sun else (.685,.503,.344,1.)
    ambient=g.mix('MIX',-1929,-1282,'Sky irradiance',lobe,back,sun)
    ambient=g.mix('MIX',-1714,-1336,'Suspended particles',aureole,ambient,(1.184,.932,.636,1.))
    high=g.mix('MIX',-1753,-747,'Molecular scattering',lobe,(.225,.349,.497,1.),(.543,.602,.677,1.))
    height=op('MULTIPLY_ADD',-1464,-722,'Angular hue shift',alt,.00114,-.028,clamp=True)
    incident=g.mix('MIX',-1232,-669,'Broadband airlight',height,ambient,high)
    upper=op('MULTIPLY_ADD',-1416,-1298,'Multiple scattering',path,.00002736,-.288,clamp=True)
    import optics
    horizon=g.mix('MIX',-1189,-1326,'Horizon layers',g.ns['Angular falloff'].outputs[0],optics.NEUTRAL,optics.FORWARD)
    air=g.mix('MIX',-983,-791,'Over the outer ring',upper,incident,horizon)
    air=g.mix('MULTIPLY',-769,-511,'Cover-weighted airlight',1.,air,hit)
    rays=g.mix('ADD',-534,-356,'Keep HDR sky',1.,air,g.image.outputs['Environment'])
    scene=g.mix('MIX',-296,116,'Image at the sensor',opacity,g.beauty,rays)
    # Optically long paths fluctuate by a fraction of one pixel. Refractive
    # motion is correlated spatially, with a temporal seed for animation.
    def v(opcode,x,y,name,p,t,idx=1):
        n=g.node('ShaderNodeVectorMath',x,y,name);n.operation=opcode
        g.conn(n,0,p);g.conn(n,idx,t)
        return n.outputs[0]
    coords=g.ns['Film coordinates'].outputs['Pixel']
    n=g.node('ShaderNodeTexNoise',-1569,2290,'Air seeing')
    n.noise_dimensions='4D'
    g.conn(n,'Vector',coords);g.conn(n,'Scale',.078);g.conn(n,'Detail',2.31);g.conn(n,'Roughness',.513)
    g.drive(n.inputs['W'],'f*.0613',{'f':'frame_current'})
    vec=v('SUBTRACT',-1278,2279,'Centred variation',n.outputs['Color'],(.5,.5,.5))
    # Normalize exponent at 6 km, 400 mm focal length and 2k output.
    amp=op('MULTIPLY',-1179,1963,'Angular error in pixels',opacity,1.)
    g.drive(amp.node.inputs[1],'min(6.0,w*mm*0.0000053)',{'w':'render.resolution_x','mm':'camera.data.lens'})
    offset=v('SCALE',-945,2258,'Refractive footprint',vec,amp,3)
    shift=g.node('Displace',-582,1959,'Atmospheric turbulence')
    g.conn(shift,'Image',scene);g.conn(shift,'Displacement',offset)
    g.conn(shift,'Extension X','Extend');g.conn(shift,'Extension Y','Extend')
    return shift.outputs[0]

