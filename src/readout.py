"""Display response for daylight stills. Cycles scene linear to a soft
toe and saturating highlight per photosite, followed by Blender sRGB.
Save as live compositor nodes so exposure and framing can be changed."""
from math import *
def transfer(g,inp,profile):
    def vec(op,x,y,tag,left,right=None):
        n=g.node('ShaderNodeVectorMath',x,y,tag);n.operation=op
        g.conn(n,0,left)
        if right is None:return n
        if op=='SCALE':g.conn(n,3,right)
        else:g.conn(n,1,(right,)*3 if type(right) in (float,int) else right)
        return n.outputs[0]
    # Pre-expose inside the compositor so EV offsets change saturation
    # rather than clipping the developed signal at the output.
    x=5120
    gain=g.math('POWER',x,150,'Sensitivity',2.,0.)
    g.drive(gain.node.inputs[1],'ev',{'ev':'view_settings.exposure'})
    reciprocal=g.math('DIVIDE',x+320,130,'Output compensation',1.,gain)
    z=vec('MAXIMUM',x,932,'Photodiode black point',inp,0.)
    z=vec('SCALE',x+227,881,'Photoelectrons',z,gain)
    # Rational soft knee. Short exposures retain a broad sky shoulder.
    if profile=='dayprint':
        a,b,c,d,e,toe=1.969,.219,1.691,.831,.071,(.0062,.0064,.0078)
    elif profile=='ginkgo':
        a,b,c,d,e,toe=2.187,.169,1.816,.817,.098,(.0053,.0047,.0041)
    elif profile in ('sunprint','fern'):
        a,b,c,d,e,toe=2.151,.175,1.799,.836,.097,(.0067,.0057,.0055)
    elif profile in ('teleread','katydid'):
        a,b,c,d,e,toe=2.022,.193,1.669,.93,.126,(.0041,.0052,.0068)
    else:
        a,b,c,d,e,toe=1.847,.178,1.606,.713,.091,(.0083,.0081,.0089)
    A=vec('SCALE',x+433,1101,'Gain in the highlights',z,a)
    B=vec('ADD',x+647,1101,'Linear sensitivity',A,b)
    num=vec('MULTIPLY',x+867,1101,'Collected charge',z,B)
    C=vec('SCALE',x+433,641,'Saturation point',z,c)
    D=vec('ADD',x+672,641,'Light sensitivity rolloff',C,d)
    E=vec('MULTIPLY',x+894,641,'Saturation curve',D,z)
    den=vec('ADD',x+1103,641,'Noise floor',E,e)
    out=vec('DIVIDE',x+1314,1021,'Sensor response',num,den)
    out=vec('ADD',x+1544,1021,'Shadow toe',out,toe)
    return vec('SCALE',x+1788,1033,'Hold headroom',out,reciprocal)

