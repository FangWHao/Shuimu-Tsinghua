"""K05, selected 72 frames. The west straight and the moving purple bus occupy
one quarter of the opening shot. Use the actual lane coordinates and bus body space."""
from math import pi,sin,cos
from random import Random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from film_grasslight import Grass
import numpy as np
import bpy
class Outside(Grass):
    def bump_add(self,h,depth,effort):
        p=self.N('Bump',0,0,'Topcoat')
        self.C(p,'Distance',depth);self.C(p,'Strength',effort);self.C(p,'Height',h)
        if self.bs.inputs['Normal'].is_linked:self.C(p,'Normal',self.upstream(self.bs,'Normal'))
        self.C(self.bs,'Normal',p.outputs[0])
    def rubber(self,role):
        V,m,b,n,C=self.vec,self.math,self.band,self.noise,self.C
        uv=self.N('TexCoord',0,0,'West track • metres').outputs['UV']
        x,y,_=self.split(uv)
        base=self.upstream(self.bs,'Base Color')
        gran=n(uv,121.3,1.81,'SBR grains',.109)
        worn=n(V('MULTIPLY',uv,(.46,2.89,1.)),1.,3.82,'Tread islands',.84)
        wash=n(V('MULTIPLY',uv,(.233,.77,1.)),1.,3.66,'Batch variation',.218)
        if role=='stripe':
            mask=b(worn,.192,.64,.576,.009)
            C(self.bs,'Base Color',self.mix(base,'7c88a2',mask))
            C(self.bs,'Roughness',b(worn,.24,.768,.493,.819))
        else:
            # K05 sees only the west tangent. The far curb has its own substrate.
            depth=m('SUBTRACT',m('ABSOLUTE',y),36.5)
            bias=m('MULTIPLY_ADD',wash,.171,m('SUBTRACT',depth,.076))
            phase=m('FRACT',m('MULTIPLY',bias,1/1.22))
            side=m('MINIMUM',phase,m('SUBTRACT',1.,phase))
            track=b(side,.043,.401)
            slip=m('MULTIPLY',track,b(worn,.199,.762,.074,.738))
            if role=='buffer':
                slip=m('MULTIPLY',b(worn,.24,.774,.093,.537),b(depth,10.04,12.86,.86,.12))
            base=self.mult(base,b(wash,.19,.726,.904,1.097))
            warm=self.mix(base,'7588a0' if role=='lane' else '8b978c',m('MULTIPLY',.37,slip))
            C(self.bs,'Base Color',self.mult(warm,(.89,.941,1.06),b(gran,.12,.76,.14,.93)))
            C(self.bs,'Roughness',m('MULTIPLY_ADD',-.245,slip,b(gran,.187,.758,.786,.943)))
        self.bump_add(gran,.00225,.352)
    def coach(self,role):
        V,m,b,n,C=self.vec,self.math,self.band,self.noise,self.C
        p=self.N('TexCoord',0,0,'Coach space').outputs['Object']
        x,y,z=self.split(p)
        base=self.upstream(self.bs,'Base Color')
        band=n(V('MULTIPLY',p,(3.51,4.673,.575)),1.,3.62,'Weather seal runoff',.362)
        if role=='glass':
            # Glass remains transmissive. Variation is locked to the moving chassis.
            line=b(z,1.354,1.571,1.,0.)
            clean=n(V('MULTIPLY',p,(1.7,1.251,1.89)),1.,2.41,'Marbling in tempered glass')
            C(self.bs,'Roughness',m('MULTIPLY_ADD',line,.052,b(clean,.225,.805,.022,.082)))
            C(self.bs,'Base Color',self.mult(base,(.7,.731,.77),b(band,.05,.727,.439,.976)))
            self.bump_add(clean,.004,.283)
        else:
            # Narrow veil near the two wheel shoulders, flecks beneath the luggage sill.
            dy=m('ABSOLUTE',m('SUBTRACT',y,.0875))
            outer=m('ABSOLUTE',m('SUBTRACT',dy,2.25))
            spray=b(outer,.29,.907,1.,0.)
            ring=m('ADD',m('MULTIPLY',outer,outer),m('POWER',m('SUBTRACT',z,.3835),2.))
            splash=m('MULTIPLY',b(ring,.084,.672,.68,.031),spray)
            depth=m('ADD',m('MULTIPLY',splash,.57),b(z,.186,.945,.332,.025))
            dirt=m('MULTIPLY',depth,b(band,.24,.734,.23,1.))
            C(self.bs,'Base Color',self.mix(base,'776655',dirt))
            C(self.bs,'Coat Weight',b(dirt,0.,.433,.717,.292))
            C(self.bs,'Coat Roughness',m('MULTIPLY_ADD',dirt,.357,b(band,.178,.79,.081,.176)))
            C(self.bs,'Roughness',m('MULTIPLY_ADD',dirt,.317,b(band,.191,.76,.215,.341)))
            self.bump_add(band,.0013,.165)

def parked(sc):
    # Sidewalk heights vary across patches. Never take a wheel datum from the bus, louvres or wall.
    meshes=[]
    for ob in sc.objects:
        if ob.type=='MESH' and ob.name in ('建筑散水与场前硬地','主干路人行道','人行步道','主路系统','广场铺地','道路 • 侧石与排水边带'):
            v=[ob.matrix_world@p.co for p in ob.data.vertices]
            meshes.append(BVHTree.FromPolygons(v,[p.vertices[:] for p in ob.data.polygons]))
    frame=sc.objects['Heritage • K05 • relief'].matrix_world.copy()
    def ground(p):
        allhits=[]
        for tree in meshes:
            loc,_,_,_=tree.ray_cast((p.x,p.y,1.02),(0,0,-1),1.19)
            if loc is not None:allhits.append(loc.z)
        if not allhits:return None
        return max(allhits)
    assets={obj.get('asset'):obj for obj in bpy.data.objects if obj.type=='MESH' and obj.name.startswith('原型 |') and obj.get('asset')}
    choice=['bike_city','bike_shared1','ebike_city','bike_ride','bike_shared2','ebike_scooter','bike_shared3','ebike_rain']
    rand=Random(221)
    group=bpy.data.collections.new('K05 · 西体翼楼短停')
    sc.collection.children.link(group)
    done=[];centres=[];seen=[]
    # Leave the actual doors, benches, lamp posts and HVAC units clear. The kinematic bus stays
    # on the opposite lane. Different spacing by group, a few gaps and one reversed bicycle.
    for side,xs,kinds in [(-1,[17.97,18.87,19.72,21.22,22.05,22.94,23.87,24.79,25.76],[3,0,2,1,4,6,0,5,1]),
                           (1,[18.89,19.86,20.75,21.64,23.22,24.18,25.09],[5,4,1,6,0,2,3])]:
        for i,(x,bike) in enumerate(zip(xs,kinds)):
            key=choice[bike]
            orig=assets.get(key)
            if not orig:continue
            # Mesh ground contacts are measured below. Avoid the cast shadows of stair plinths.
            f=frame@Matrix.Translation((side*x,rand.uniform(-2.38,-2.21),0))@Matrix.Rotation(side*rand.uniform(.253,.429)+(pi if x==23.22 else 0),4,'Z')
            scale=rand.uniform(.972,1.026)
            f=f@Matrix.Diagonal(Vector((scale,scale,scale,1.)))
            verts=[p.co for p in orig.data.vertices if p.co.z<.009]
            if len(verts)<2:continue
            contact=[]
            for sign in (1,-1):
                near=[p for p in verts if sign*p.y>.25]
                if not near:continue
                g=f@min(near,key=lambda a:a.z);base=ground(g)
                if base is None:continue
                contact.append(base-g.z)
            if len(contact)!=2 or abs(contact[0]-contact[1])>.032:continue
            angle=(contact[0]-contact[1])/max(.816,max(p.y for p in verts)-min(p.y for p in verts))
            f=f@Matrix.Rotation(angle,4,'X')
            f.translation.z+=.5*sum(contact)
            inst=bpy.data.objects.new('K05 · 西体短停 '+str(len(done)+1),orig.data)
            group.objects.link(inst);inst.matrix_world=f
            inst['paint']=key;done.append(key);centres.append(f.translation.copy())
            seen.append(max(abs(angle),abs(contact[0]-contact[1])))
    sep=min(((b-a).length for i,a in enumerate(centres) for b in centres[i+1:]),default=0)
    print('SHORTSTAY146',len(done),len(set(done)),round(sep,4),round(max(seen,default=0),5),flush=True)
    assert len(done)>7 and sep>.748
def add(sc,cam,spec):
    if spec.get('key')!='K05' or sc.get('west_track146'):return
    coats={}
    for ob in list(sc.objects):
        if ob.type!='MESH':continue
        isbus='熙春路 | shuttle_body' in ob.name
        if not isbus and not ob.name.startswith(('西大操场 | 分道线','西大操场 | 面层')):continue
        for i,src in enumerate(ob.data.materials):
            if not src or not src.node_tree:continue
            if not any(n.type=='BSDF_PRINCIPLED' for n in src.node_tree.nodes):continue
            k=src.name.split('.')[0]
            if isbus:
                role='glass' if k in ('vehglass','windshield') else 'paint' if k.startswith('auto_') else ''
            else:role={'athmark':'stripe','athlane1':'lane','athapron1':'buffer'}.get(k.split('_')[-1],'')
            if not role:continue
            if k not in coats:
                dest=src.copy();dest.name='西操 • '+k
                if isbus:Outside(dest).coach(role)
                else:Outside(dest).rubber(role)
                coats[k]=dest
            ob.data.materials[i]=coats[k]
    print('TRACK146',list(coats),flush=True)
    assert 'fabric_364a80_athlane1' in coats and 'auto_733f8a' in coats
    parked(sc)
    sc['west_track146']=1

