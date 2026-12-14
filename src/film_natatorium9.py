"""Chen Ming pool. Reflected clerestory, overflow strip, wet tiles and seating in the 48-frame view."""
import bpy,math
from math import pi,atan2,sin,cos
from motion import curves
from film_grasslight import Grass
# True pool frame in campus metres, rotation measured between the Dive eyepoint and target.
A=atan2(600.7562802263342-579.5894525291991,289.521332398051-255.9699265670013)-atan2(19.702,34.432)
X,Y=263.96569824,587.6373291
class Swim(Grass):
    def press(self,h,depth,strength):
        b=self.N('Bump',0,0,'Fine aggregate')
        self.C(b,'Height',h);self.C(b,'Strength',strength);self.C(b,'Distance',depth)
        if self.bs.inputs['Normal'].is_linked:self.C(b,'Normal',self.upstream(self.bs,'Normal'))
        self.C(self.bs,'Normal',b.outputs[0])
    def local(self):
        m=self.math
        x,y,z=self.split(self.vec('ADD',self.p,(-X,-Y,-.106)))
        u=m('MULTIPLY_ADD',cos(A),x,m('MULTIPLY',sin(A),y))
        v=m('MULTIPLY_ADD',-sin(A),x,m('MULTIPLY',cos(A),y))
        return u,v,z
    def distance(self,x,y):
        m=self.math
        def edge(center,radius):return m('SUBTRACT',m('ABSOLUTE',m('SUBTRACT',x,center)),radius)
        return m('MAXIMUM',m('MINIMUM',edge(24.953,12.5),edge(-18.2,25.)),m('SUBTRACT',m('ABSOLUTE',m('SUBTRACT',y,12.19)),12.5))
    def wetside(self,k):
        m,b,n=self.math,self.band,self.noise
        x,y,z=self.local()
        base=self.upstream(self.bs,'Base Color');rough=self.upstream(self.bs,'Roughness')
        rng=self.N('ObjectInfo',0,0,'Mould number').outputs['Random']
        if k=='poolwater':
            # Existing wave layers keep their speed. Add a pair of long crests
            # travelling in opposite directions, with decay below the rail.
            for fc in curves(self.mat.node_tree):
                if 'inputs' not in fc.data_path:continue
                for p in fc.keyframe_points:p.interpolation='LINEAR'
                fc.update()
            sec=self.N('Value',0,0,'Pool time').outputs[0]
            sec.default_value=0.
            sec.driver_add('default_value').driver.expression='(frame-1)/24'
            bend=n(self.p,.424,2,'Ventilation eddy',.44)
            h=0.
            for axis,L,amp in [(x,.528,.00147),(y,.268,.00092)]:
                f=2*pi/L;omega=math.sqrt(9.81*f+.000072*f**3)
                phase=m('MULTIPLY_ADD',axis,f,m('MULTIPLY_ADD',bend,7.2,m('MULTIPLY',-omega,sec)))
                h=m('MULTIPLY_ADD',m('SINE',phase),amp,h)
            self.press(h,1.,.568)
            distance=self.distance(x,y)
            shade=b(distance,-3.1,-.34)
            self.C(self.bs,'Base Color',self.mix('34778c','78b2b6',m('MULTIPLY_ADD',shade,.743,m('MULTIPLY',bend,.183))))
            self.C(self.bs,'Roughness',b(bend,.174,.774,.024,.059))
            self.C(self.bs,'Transmission Weight',m('MULTIPLY_ADD',shade,.106,.719))
            self.C(self.bs,'Coat Weight',.031)
        elif k=='hardfloor':
            # Moisture is strongest at the pool edge. Follow actual drains,
            # keep both dry walkways and the perimeter outside the opening.
            edge=self.distance(x,y)
            patch=n(self.p,.976,3.9,'Wet footprints and splash',.241)
            splash=b(m('MULTIPLY_ADD',patch,2.54,edge),1.748,3.45,.997,.0)
            wet=m('MULTIPLY',splash,b(z,.243,.4,1.,0.))
            def tile(a):
                d=m('FRACT',m('MULTIPLY',a,1/.296))
                return m('MINIMUM',d,m('SUBTRACT',1.,d))
            joint=b(m('MINIMUM',tile(x),tile(y)),.003,.016,1.,0.)
            damp=self.mult(base,(.537,.592,.619),wet)
            self.C(self.bs,'Base Color',self.mult(damp,(.586,.594,.573),joint))
            self.C(self.bs,'Roughness',self.mix(self.mix(rough,.18,wet),.625,joint))
            self.C(self.bs,'Coat Weight',m('MULTIPLY',.218,wet))
            self.C(self.bs,'Coat Roughness',b(patch,.21,.773,.072,.208))
            self.press(m('SUBTRACT',1.,joint),.0011,.253)
        elif k in ('lightblue','whitepanel','paint_629eab'):
            wash=n(self.vec('MULTIPLY',self.p,(.831,.67,.136)),1.,3.35,'Old panel variation',.416)
            down=b(z,.28,3.67,1.,0.)
            fog=n(self.p,2.133,3.1,'Salt haze near the wet deck',.201)
            w=m('MULTIPLY',down,b(fog,.249,.782,.08,.696))
            c=self.mult(base,b(wash,.261,.719,.808,1.097))
            self.C(self.bs,'Base Color',self.mult(c,(.697,.746,.765),w))
            self.C(self.bs,'Roughness',b(wash,.193,.761,.469,.707))
            self.press(fog,.0031,.168)
        else:
            local=self.N('TexCoord',0,0,'Seat or rail').outputs['Object']
            cast=n(local,38.,2.83,'Finger polish',.21)
            if k in ('nickel','steel'):
                self.C(self.bs,'Roughness',b(cast,.217,.72,.134,.323 if k=='nickel' else .454))
                self.C(self.bs,'Base Color',self.mult(base,b(cast,.18,.72,.838,1.063)))
            else:
                self.C(self.bs,'Base Color',self.mult(self.mult(base,b(rng,0.,1.,.878,1.126)),b(cast,.21,.766,.869,1.128),.588))
                self.C(self.bs,'Roughness',b(cast,.183,.818,.242,.528))
                self.C(self.bs,'Coat Weight',b(rng,.08,.93,.079,.218))
                self.C(self.bs,'Coat Roughness',b(cast,.24,.76,.132,.319))
            self.press(cast,.00055,.25)
        self.arrange()

def add(sc,cam,spec):
    if spec['key']!='I05' or sc.get('aquatics9'):return
    skins=['poolwater','lightblue','whitepanel','paint_629eab','nickel','steel','hardfloor']
    pods=['paint_648cab','paint_457caa','paint_86a9ba','paint_2b699b']
    touched={}
    for o in list(bpy.data.objects):
        if o.type!='MESH':continue
        visible=o.name.startswith(('陈明 | 防滑','池厅 | 高侧窗','肋拱屋面 |','跳水池 |','十道比赛池 |','泳馆看台 |'))
        seat=o.get('asset','').startswith('athSeat') and o.get('asset','')[7:8] in '1234'
        if not (visible or seat):continue
        for i,src in enumerate(o.data.materials):
            if not src or src.name not in (pods if seat else skins):continue
            if not src.node_tree or not any(n.type=='BSDF_PRINCIPLED'for n in src.node_tree.nodes):continue
            if src.name not in touched:
                tmp=src.copy();tmp.name='陈明 • '+src.name
                Swim(tmp).wetside(src.name)
                touched[src.name]=tmp
            o.data.materials[i]=touched[src.name]
    assert {'poolwater','lightblue','hardfloor','paint_648cab'}<=set(touched)
    for o in sc.objects:
        if o.type=='LIGHT' and '泳馆' in o.name:
            o.data.energy*=1.092 if '场地' in o.name else .795
    print('NATATORIUM9',round(A,5),list(touched),flush=True)
    sc['aquatics9']=True
