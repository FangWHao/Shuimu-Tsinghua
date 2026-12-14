"""L03. Afternoon gust at the visible dormitory elevations and weathering on Taoli's plant deck."""
from math import pi,sin,cos,hypot
import numpy as np
import bpy
from film_grasslight import Grass
from film_zijing_finish import _Skin,_map_windows,_slot

class Weather(Grass):
    def make(self,collector=False):
        V,M,B,N,C=self.vec,self.math,self.band,self.noise,self.C
        pt=self.N('TexCoord',0,0,'Taoli plant room • m').outputs['Object']
        x,y,z=self.split(pt)
        base=self.upstream(self.bs,'Base Color')
        d=N(V('MULTIPLY',pt,(.122,.313,.2)),1.,3.53,'Slow drying under equipment',.311)
        coat=N(V('MULTIPLY',pt,(.721,1.314,1.)),1.,3.47,'Rain streaks',.468)
        if not collector:
            # Sheet overlap. Only the upper 15.184-m membrane uses this slot.
            def edge(v,interval):
                t=M('FRACT',M('DIVIDE',v,interval))
                return B(M('MINIMUM',t,M('SUBTRACT',1.,t)),.003,.046,.249,.0)
            a=M('MULTIPLY_ADD',x,.627,M('MULTIPLY',y,.779))
            b=M('MULTIPLY_ADD',x,-.779,M('MULTIPLY',y,.627))
            seam=M('MAXIMUM',edge(b,1.141),M('MULTIPLY',.53,edge(a,9.144)))
            stain=M('MULTIPLY',B(d,.201,.462,.68,0.),B(coat,.272,.713,.18,.95))
            color=self.mult(base,B(d,.227,.67,.782,1.143))
            color=self.mix(color,'70695a',stain)
            color=self.mult(color,M('SUBTRACT',1.,seam))
            rough=M('MULTIPLY_ADD',stain,-.263,B(coat,.229,.714,.676,.923))
        else:
            metal=self.N('NewGeometry',-130,0).outputs['Random Per Island']
            fall=B(z,15.54,15.81,.16,0.)
            color=self.mult(base,B(metal,.036,.988,.736,1.211))
            color=self.mix(color,'6c6961',M('MULTIPLY',fall,B(coat,.238,.716,.163,.944)))
            rough=M('ADD',fall,B(metal,0,1,.071,.225))
        C(self.bs,'Base Color',color);C(self.bs,'Roughness',rough)
        self.arrange()

def cloth(obj,spec):
    """Displace the folded hems only. Four fast modeshapes and an invariant upper seam.
    The shoulder triangle and the steel hook stay at the authored rod elevation."""
    k=int(obj['asset'][-1]);me=obj.data
    if me.shape_keys is not None:return 0
    p=np.array([v.co[:]for v in me.vertices])
    x,y,z=p.T
    # The double-folded towels stay hooked on the rail. Restrict motion
    # to the freely hanging shirts inside the recessed loggia.
    w=np.maximum(0.,(-z-.264)/(-z.min()-.264))
    w=w*w*(2.-w)
    assert np.max(w)<=1.001
    phi=-2.68*z+1.23*x+.244*k
    basis=obj.shape_key_add(name='悬挂',from_mix=False)
    modes=[]
    peak=0.
    for j in range(4):
        h=.25*(j//2)+.97
        phase=phi*(1 if j<2 else 1.92)+pi*.5*(j%2)
        q=w*(.053 if j<2 else .015)*np.cos(phase)
        diff=np.stack([q*.242,q,np.abs(q)*.102*np.cos(phase)],1)
        key=obj.shape_key_add(name='衣摆 '+str(j),from_mix=False)
        key.slider_min=-1.;key.slider_max=1.
        key.data.foreach_set('co',np.ascontiguousarray(p+diff,dtype=np.float32).ravel())
        modes.append((key,diff))
    for i in range(-2,spec['count']+3,2):
        t=i/24.
        slow=2*pi*(.429+k*.016)*t+.53*k
        fast=2*pi*(1.37+k*.014)*t+1.53*k
        gust=.675+.284*sin(1.885*t+.453*k)
        u=(cos(slow),-sin(slow),cos(fast),-sin(fast))
        v=np.zeros_like(p)
        for j,(key,diff) in enumerate(modes):
            key.value=gust*u[j];key.keyframe_insert('value',frame=spec['start']+i)
            v+=diff*key.value
        assert np.all(v[z>=-.264]==0.)
        peak=max(peak,float(np.linalg.norm(v,axis=1).max()))
    me.update()
    return peak

def add(sc,cam,spec):
    if spec.get('key')!='L03' or sc.get('dorm149'):return
    keys={o['asset']for o in sc.objects if o.type=='MESH' and not o.hide_render and o.get('asset','').startswith('zjGarment')}
    work=[o for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons) and o.get('asset','') in keys]
    peaks=[cloth(ob,spec) for ob in work]
    pane=_Skin('桃李园 · 窗扇').glass()
    porcelain=_Skin('桃李园 · 瓷片').rendercoat('999d98','b0b5af',.132)
    white=_Skin('桃李园 · 淡色水泥带').rendercoat('c4c1b9','dddcd4',.128)
    count=0;layers=0
    for o in list(sc.objects):
        if o.type!='MESH' or not o.name.startswith('桃李园 · '):continue
        if o.name.startswith(('桃李园 · 南入口','桃李园 · 弧形')):
            count+=_map_windows(o.data,'弧形' in o.name)
            _slot(o.data,{'vehglass':pane,'white':white,'paint_829297':porcelain})
        for i,orig in enumerate(o.data.materials):
            if not orig or orig.name not in ('roof','glassblue'):continue
            if not orig.node_tree or not any(n.type=='BSDF_PRINCIPLED' for n in orig.node_tree.nodes):continue
            do=orig.name=='glassblue'
            if do and '热水' not in o.name or not do and '扇形楼板' not in o.name:continue
            cur=orig.copy();cur.name='桃李园 · '+('集热板' if do else '屋面卷材')
            Weather(cur).make(do)
            o.data.materials[i]=cur;layers+=1
    print('DORM149',len(peaks),'hems',round(max(peaks,default=0.),5),'m',count,'windows',layers,'topcoats',flush=True)
    assert len(peaks)>4 and .024<max(peaks)<.076 and count>=8 and layers>=1
    sc.frame_set(spec['start']);sc['dorm149']=1

