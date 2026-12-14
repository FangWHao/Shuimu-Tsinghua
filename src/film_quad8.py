"""Weathering of the old ceremonial court seen from above, and the glazed hall tiles.
The porch, garden and roofs are separate meshes. The strip widths come from quadrangle.build."""
import bpy
from math import radians
from film_pavement8 import Finish
from film_grasslight import Grass

class Court(Finish):
    def dressed(self,patch):
        # Filter sub-centimetre joints at oblique viewing angles. The gaps are modelled.
        x,y=self.axes(-318.56,160.17,radians(3.17))
        m,b=self.math,self.band
        def position(val,origin):
            return self.mul(m('FRACT',self.mul(self.sub(val,origin),1/4.413)),4.413)
        u=position(x,-4.413/2);v=position(y,-.061)
        d=m('MINIMUM',m('ABSOLUTE',self.sub(u,.049)),m('ABSOLUTE',self.sub(v,.049)))
        joint=b(d,.049,.178,1.,0.)
        wet=self.mul(joint,b(patch,.232,.696,.79,.243))
        polish=self.mul(b(m('ABSOLUTE',x),.73,5.,.748,.017),b(y,-67.,-21.,.11,.856))
        self.dye((.73,.712,.697),wet)
        self.dye((1.082,1.078,1.052),polish)
        self.r=m('MULTIPLY_ADD',polish,-.114,m('MULTIPLY_ADD',wet,.119,self.r))
class Rain(Grass):
    def runoff(self,k):
        b,m=self.band,self.math
        x,y,z=self.split(self.p)
        tile=k in ('oxblood','redtile') or k.startswith('kiln_')
        wash=self.noise(self.p,.84,2.2,'Fired clay • sun and shade',.315)
        if tile:
            lip=b(z,13.188,13.773,1.,0.)
            eave=m('MULTIPLY',b(z,12.972,13.188),lip)
            scale=b(wash,.228,.734,.822,1.082)
        else:
            eave=m('MULTIPLY',b(z,18.014,19.387),b(z,19.415,19.759,1.,0.))
            scale=b(wash,.253,.733,.928,1.079)
        f=self.noise(self.vec('MULTIPLY',self.p,(11.41,11.41,1.61)),1.,2.7,'Rain at the foot of copper',.271)
        base=self.upstream(self.bs,'Base Color');rough=self.upstream(self.bs,'Roughness')
        trail=m('MULTIPLY',eave,b(f,.324,.693,.043,.437 if tile else .568))
        edge=m('MULTIPLY',trail,b(wash,.31,.663,.93,.174))
        self.C(self.bs,'Base Color',self.mult(self.mult(base,scale),(.441,.561,.509),edge))
        self.C(self.bs,'Roughness',m('MULTIPLY_ADD',edge,-.134,m('MULTIPLY',rough,b(wash,.211,.74,.927,1.061)),limit=True))
        self.arrange()
def add(sc,cam,spec):
    k=spec['key']
    if sc.get('court_weather8') or k not in ('A02','A03','F01'):return
    seen={};counter=0;slabs=0
    for o in sc.objects:
        if o.type!='MESH' or o.hide_render:continue
        ground=o.name=='大礼堂前坪 | 石材分仓与修补带'
        if ground and k=='A03':continue
        if not ground and not o.name.startswith(('大礼堂 01 •','大礼堂 03 •')):continue
        if o.data.users>1:o.data=o.data.copy()
        for i,mat in enumerate(o.data.materials):
            if not mat or not mat.node_tree:continue
            key=mat.name
            if ground and key not in ('pavemist','paveink','court'):continue
            if not ground and key not in ('oxblood','redtile','rosebrick','oldbrick','kilnbrick','redbrick')and not key.startswith('kiln_'):continue
            if not any(n.type=='BSDF_PRINCIPLED' for n in mat.node_tree.nodes):continue
            if mat not in seen:
                copy=mat.copy();seen[mat]=copy
                if ground:
                    Court(copy,k,'square' if key=='pavemist' else 'walk').apply();slabs+=1
                else:Rain(copy).runoff(key)
                copy.name='礼堂 • '+key
            o.data.materials[i]=seen[mat]
            counter+=1
    print('QUAD8',k,len(seen),slabs,counter,flush=True)
    sc['court_weather8']=True

