"""A camera-independent, metric canopy response for grass surfaces and blades.
Shared soil moisture, fine species breaks and disturbed thatch follow world coordinates.
These overrides are evaluated before a take and never rewrite the source files."""
import bpy
from palette import Nodes
from surface import Surface
from math import pi
class Grass(Surface):
    def __init__(self,mat):
        self.mat=mat;self.k=mat.name.partition('.')[0]
        a=self.n=Nodes.__new__(Nodes);a.mat=mat;a.tree=mat.node_tree;a.ns=a.tree.nodes;a.links=a.tree.links
        self.C=a.conn;self.N=a.node
        self.bs=next(n for n in a.ns if n.type=='BSDF_PRINCIPLED')
        self.out=next(n for n in a.ns if n.type=='OUTPUT_MATERIAL')
        self.p=self.N('NewGeometry',900,-700,'Rooted world space • m').outputs['Position']
    def upstream(self,n,k,d=None):
        i=n.inputs[k]
        if i.is_linked:return i.links[0].from_socket
        if d is not None:return d
        return i.default_value
    def install(self,blade,pitch,high):
        m,b,V,N,C=self.math,self.band,self.vec,self.noise,self.C
        old=self.upstream(self.bs,'Base Color')
        M=N(V('MULTIPLY',self.p,(.145,.073,.058)),1.,4.5,'Dry rises between irrigated swales',.42,r=.61)
        tuft=N(self.p,1.77,3.4,'Worn patches • roots',.337,r=.601)
        system=m('MULTIPLY_ADD',M,.62,m('MULTIPLY',tuft,.38))
        mint=b(system,.403,.596,0.,1.,'Fescue to straw')
        a=(.592,.81,.935) if blade else (.496,.739,.828)
        z=(1.147,1.003,.892) if blade else (1.194,1.034,.928)
        wet=self.mix(a,z,mint)
        col=self.mult(old,wet,.44 if pitch else .947,'Irrigation in shade')
        if not blade:
            # Off-axis fibrous roughness. Keep its low-frequency structure at distance.
            rake=V('MULTIPLY',self.p,(.428,3.27,.61))
            nap=N(rake,.92,3.55,'Pressed and brushed irregular lay',.44,r=.64)
            drive=N(V('MULTIPLY',self.p,(.031,.021,.03)),1.,4.5,'Runoff towards road',.29,r=.672)
            strength=.369 if pitch else .892
            col=self.mult(col,b(nap,.313,.695,.631,1.37),strength)
            col=self.mult(col,b(drive,.32,.649,.679,1.312),.634 if not high else .821)
            a=N(self.p,6.23,3.1,'Roots, clover and windrows',.31,r=.61)
            stain=b(m('MULTIPLY_ADD',a,.65,m('MULTIPLY',tuft,.35)),.53,.691,.0,.28 if pitch else .449)
            col=self.mix(col,'847546',stain,label='Dry tips and scattered cuttings')
            if not high:
                grain=N(V('MULTIPLY',self.p,(46.1,24.1,9.2)),1.,2.4,'Bundles of stubble',.171,r=.59)
                col=self.mult(col,b(grain,.281,.744,.394,1.54),.814)
                self.nor=self.upstream(self.bs,'Normal',False) or None
                self.bump(a,.474,.051,'Centimetre gaps across the canopy')
                self.bump(grain,.36,.0088,'Grazing light on bent tips')
                C(self.bs,'Normal',self.nor)
                C(self.bs,'Roughness',self.mix(self.upstream(self.bs,'Roughness'),b(a,.317,.684,.92,.48),.46))
                C(self.bs,'Sheen Weight',b(nap,.269,.68,.022,.104))
                C(self.bs,'Specular IOR Level',.078 if not pitch else .165)
        else:
            # Changes occur in metre-scale clumps, never as random bright single pixels.
            rs=b(tuft,.343,.64,.68,1.193)
            col=self.mult(col,rs,.734)
            for n in list(self.n.ns):
                if n.type=='BSDF_TRANSLUCENT':
                    tr=self.upstream(n,0)
                    C(n,0,self.mult(self.mult(tr,wet,.908),rs,.71))
        C(self.bs,'Base Color',col)
        self.arrange()
        self.mat['grass_take']=1
def add(sc,cam,spec):
    high=spec['key'] in ('J01','J02','J07','F01','L01','L02','L03')
    count=[0,0,0]
    for mat in bpy.data.materials:
        name=mat.name.partition('.')[0]
        if not mat.node_tree or not mat.users or mat.get('grass_take'):continue
        blade=name.startswith('sward_') or '_athblade' in name
        pitch='_athgrass' in name or name in ('turf','turf2')
        if not (name in ('grass','shadegrass','meadow') or blade or pitch):continue
        if not any(n.type=='BSDF_PRINCIPLED' for n in mat.node_tree.nodes):continue
        Grass(mat).install(blade,pitch,high)
        count[1 if blade else 2 if pitch else 0]+=1
    print('SWARD',spec['key'],count,flush=True)
