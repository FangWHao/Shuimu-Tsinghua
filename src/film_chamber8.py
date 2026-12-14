"""Raking light across the vaulted ceiling and worn, brushed velvet of the Great Auditorium."""
from film_grasslight import Grass
from pathlib import Path
from math import radians
import bpy,random
class Skin(Grass):
    def set(self,port,val):
        self.C(self.bs,port,val)
    def micro(self,target,stroke,amount):
        bump=self.N('Bump',0,0,'Fine relief over existing surface')
        self.C(bump,'Height',target);self.C(bump,'Distance',stroke);self.C(bump,'Strength',amount)
        if self.bs.inputs['Normal'].is_linked:self.C(bump,'Normal',self.upstream(self.bs,'Normal'))
        self.set('Normal',bump.outputs[0])
    def grain(self,freq):
        t=self.N('TexImage',0,0,'Lime plaster in local metres')
        t.image=bpy.data.images.load(str(Path(__file__).resolve().parents[1]/'assets/pbr/white_rough_plaster_albedo.jpg'),check_existing=True)
        t.projection='BOX';t.projection_blend=.35
        self.C(t,'Vector',self.vec('SCALE',self.p,freq))
        y=self.N('RGBToBW',0,0,'Grain');self.C(y,0,t.outputs[0])
        return y.outputs[0]
    def chamber(self,k):
        m,b,n,v=self.math,self.band,self.noise,self.vec
        br=self.upstream(self.bs,'Base Color');rr=self.upstream(self.bs,'Roughness')
        if k in ('seat','velour','chair','agedoak'):
            seed=self.N('ObjectInfo',0,0,'Chair variation').outputs['Random']
            co=self.N('TexCoord',0,0,'Furniture-local metres').outputs['Object']
            x,y,z=self.split(co)
            if k in ('seat','velour'):
                # Pile changes direction under the shoulders. Variation in cut and brushing is fixed per chair.
                fine=n(v('MULTIPLY',self.p,(244.,161.,109.)),1.,2.24,'Shot silk',.173)
                stroke=n(v('MULTIPLY',self.p,(24.,19.,9.)),1.0,3.24,'Velvet nap',.374)
                top=b(z,.781,.933)
                wear=m('MULTIPLY',top,b(stroke,.268,.733,.16,.793))
                coat=self.mult(br,b(seed,.02,.975,.886,1.103))
                coat=self.mult(coat,b(stroke,.25,.765,.777,1.199),.684)
                coat=self.mult(coat,b(fine,.14,.845,.716,1.216),.543)
                coat=self.mult(coat,(1.12,1.157,1.207),wear)
                self.set('Base Color',coat)
                self.set('Sheen Weight',m('MULTIPLY',b(stroke,.256,.691,.225,.481),b(seed,.021,.92,.847,1.086)))
                self.set('Sheen Roughness',b(fine,.28,.714,.395,.631))
                self.set('Roughness',m('SUBTRACT',b(stroke,.215,.78,.645,.914),m('MULTIPLY',.095,wear)))
                self.micro(fine,.00067,.41)
            else:
                # A broken line of polish along a hand rail. The whole shell should not look varnished alike.
                g=n(v('MULTIPLY',co,(4,168,108)),1,3.5,'Fine grain under the lacquer',.269)
                use=n(self.p,15.86,2.6,'Local polish',.32)
                contact=b(z,.796,.941) if k=='chair' else b(z,.554,.657)
                light=m('MULTIPLY',contact,b(use,.23,.731,.16,.892))
                tint=self.mult(br,b(seed,0,1.,.849,1.093))
                tint=self.mult(tint,b(g,.249,.71,.71,1.26),.64)
                self.set('Base Color',tint)
                self.set('Coat Weight',m('MULTIPLY_ADD',light,.306,.052))
                self.set('Coat Roughness',b(light,.052,.89,.337,.158))
                self.set('Roughness',m('MULTIPLY',rr,b(g,.255,.691,1.18,.828)))
                self.micro(g,.00048,.173)
        elif k in ('vault','plaster'):
            grain=self.grain(.832)
            tone=n(self.p,.353,3.4,'Older lime wash',.252)
            plaster=self.mult(br,b(grain,.19,.84,.78,1.103),.63)
            self.set('Base Color',self.mult(plaster,b(tone,.22,.74,.838,1.073)))
            self.set('Roughness',m('MULTIPLY',rr,b(grain,.166,.936,1.055,.828)))
            self.micro(grain,.0041,.354)
        elif k=='aisle':
            sweep=n(v('MULTIPLY',self.p,(12.,3.,1.5)),1.,4.,'Wax along the aisle')
            self.set('Coat Weight',b(sweep,.29,.702,.069,.253))
            self.set('Coat Roughness',b(sweep,.29,.702,.326,.158))
        self.arrange()
def add(sc,cam,spec):
    seats=next(x for x in sc.objects if x.name.startswith('大礼堂木扶手翻板座 ×'))
    me=seats.data;assert len(me.vertices)==882
    rng=random.Random(191711)
    for p,r in zip(me.vertices,me.attributes['rot'].data):
        p.co.x+=rng.triangular(-.0012,.0012,.0)
        p.co.y+=rng.triangular(-.0016,.0016,.0)
        r.vector.z+=radians(rng.triangular(-.245,.245,.0))
    me.update()
    n=0
    for k in ('seat','velour','chair','agedoak','aisle','vault','plaster'):
        mat=bpy.data.materials.get(k)
        if not mat or not mat.node_tree or not mat.users:continue
        if any(node.type=='BSDF_PRINCIPLED'for node in mat.node_tree.nodes):
            Skin(mat).chamber(k);n+=1
    for light in sc.objects:
        if light.type!='LIGHT':continue
        if '楼座天光' in light.name:light.data.energy*=1.23
        elif '舞台反光' in light.name:light.data.energy*=.775
        elif '侧高窗' in light.name:
            light.data.energy*=1.146 if light.location.x>-318. else .821
        elif '暖壁灯' in light.name or '走道筒灯' in light.name:
            light.data.energy*=rng.uniform(.893,1.073)
    print('CHAMBER8',len(me.vertices),n,flush=True)
