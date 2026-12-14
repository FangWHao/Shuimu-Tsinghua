"""Distant roof and traffic unit. The traffic is illustrative; its lanes are the master survey."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
import streams
from film_grasslight import Grass
ROOT=Path(__file__).resolve().parents[1]

def collectors(sc):
    collection=bpy.data.collections.new('海淀 · 航拍车流')
    sc.collection.children.link(collection)
    def link(name,layer,data):
        ob=bpy.data.objects.new(name,data)
        collection.objects.link(ob)
        if layer.startswith('99 '):
            ob.hide_render=True;ob.hide_set(True)
        return ob
    def paint(name,c,rough,met):
        n='空中 · '+name
        if n in bpy.data.materials:return bpy.data.materials[n]
        m=bpy.data.materials.new(n);m.use_nodes=True
        b=m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value=tuple(c)+(1.,)
        b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=met
        return m
    glass=paint('天窗',(.027,.042,.065),.115,.478)
    asphalt=paint('轮胎',(.012,.011,.010),.72,.04)
    def small(key,ob):
        # One body shell, two wheel strips and a raked greenhouse, instead of tens of millions of rim triangles.
        bus=key.endswith(('bus','lorry'))
        u=ob.dimensions.x/2;w=ob.dimensions.y/2*.867;h=ob.dimensions.z
        assert .78<w<1.55 and 1.15<h<4.8 and u>1.6,(u,w,h,key)
        chip={'taxi':'caa04e','taxi2':'5c9296','van':'cfc9c3','bus':'e3e0db','lorry':'939a86','sedan':'c7c5c1','liftback':'46535d','blackcar':'202125','whitecar':'e3dfd4','short':'ebebed','silver':'969a9d','grey':'65615d','scarlet':'843136'}[key.split('_')[1]]
        auto=paint(key,[(int(chip[i:i+2],16)/255)**2.2 for i in (0,2,4)],.239,.23)
        verts=[];faces=[];mats=[]
        def block(course):
            layers=[]
            for j,(l,r,y,z,v) in enumerate(course):
                idx=len(verts)
                layers.append(idx)
                for x,q in ((l,-y),(r,-y),(r,y),(l,y)):
                    verts.append((x*u,q*w,z*h))
                if not j:
                    faces.append((3+idx,2+idx,idx+1,idx));mats.append(v);continue
                for a in range(4):
                    b=(a+1)%4
                    faces.append((idx-4+a,idx-4+b,idx+b,idx+a));mats.append(v)
            faces.append((idx,idx+1,idx+2,idx+3));mats.append(0)
        block([(-.762,.749,.897,.002,2),(-.854,.841,.91,.238,2)])
        block([(-.97,.947,.907,.139,0),(-1,1,1,.324,0),(-.99,.986,.989,.548,0),
               (-.961,.938,.979,.622,0),(-.96 if bus else -.82,.91 if bus else .55,.939,.654,0),
               (-.945 if bus else -.584,.894 if bus else .277,.891 if bus else .807,.951,1),
               (-.889 if bus else -.554,.87 if bus else .24,.765,1,0)])
        me=bpy.data.meshes.new(key+' · aerial');me.from_pydata(verts,[],faces)
        for m in (auto,glass,asphalt):me.materials.append(m)
        for p,idx in zip(me.polygons,mats):p.material_index=idx
        me.update()
        return link('车体 · '+key,'99 航拍原型',me)
    meta=json.loads((ROOT/'assets/film/L01_lanes.json').read_text(encoding='utf8'))
    keys={x[0]for x in meta['motorway_flow']}
    existing={ob.get('asset'):ob for ob in sc.objects if ob.get('asset')in keys and ob.type=='MESH' and len(ob.data.polygons)>0 and ob.dimensions.x<20}
    assert set(existing)==keys,keys-set(existing)
    assets={k:small(k,o)for k,o in existing.items()}
    streams.make(sc,link,dict(props=meta),assets)
    print('LANES8',sc['Metropolitan lanes'],sc['Metropolitan moving vehicles'],len(assets),flush=True)

class Roof(Grass):
    def humidity(self,high):
        # Meter-scale faded mineral runs. Darker membranes retain a broken grazing reflection.
        v,m,b=self.vec,self.math,self.band
        normal=self.N('NewGeometry',390,310,'Upward caps').outputs['Normal']
        nz=self.split(normal)[2]
        top=b(nz,.73,.94)
        cover=self.noise(v('MULTIPLY',self.p,(.042,.042,.09)),1.,3.,'Alternate roof repairs',.236)
        local=self.noise(v('MULTIPLY',self.p,(.123,.163,.29)),1.,2.,'Drain fields')
        district=self.noise(self.p,.0056,2.,'Roof replacement age')
        shade=m('MULTIPLY',b(district,.27,.71,.728,1.073),b(cover,.287,.749,.673,1.115))
        shade=m('MULTIPLY',shade,b(local,.278,.752,.847,1.18))
        upstream=self.upstream(self.bs,'Base Color')
        dim=self.N('MixRGB',960,510,'Diffuse roof response');dim.blend_type='MULTIPLY'
        self.C(dim,0,m('MULTIPLY',top,.894 if high else .695))
        self.C(dim,1,upstream);self.C(dim,2,shade)
        self.C(self.bs,'Base Color',dim.outputs[0])
        r=self.upstream(self.bs,'Roughness')
        self.C(self.bs,'Roughness',b(m('ADD',r,m('MULTIPLY',top,b(local,.29,.71,-.139,.089))),0.,1.,.042,.978))
        self.arrange()

def add(sc,cam,spec):
    k=spec['key']
    if k=='L01':collectors(sc)
    count=0
    for mat in bpy.data.materials:
        if not mat.users or not mat.node_tree:continue
        if mat.name.partition('.')[0] not in ('darkroof','roof','felt','roofrepair0','roofrepair1','roofrepair2','parapet','metalroof','redroof','leadcap','flashing','tin_aged','tarseam'):continue
        if not any(n.type=='BSDF_PRINCIPLED' for n in mat.node_tree.nodes):continue
        Roof(mat).humidity(k=='L01');count+=1
    if k=='L01':
        # Broken morning light. Keep the unoccluded sun warm and the ambient field cool.
        sun=bpy.data.objects['Sun • 北京'];sun.data.energy*=1.078
        sc.world.node_tree.nodes['Ambient'].inputs['Strength'].default_value*=.86
        cloud=bpy.data.objects.get('卷层云 • 地表日照')
        if cloud:
            nt=cloud.data.materials[0].node_tree
            q=nt.nodes['Optical transmission']
            q.inputs[1].default_value=.355;q.inputs[2].default_value=.557
            q.inputs[3].default_value=.245;q.inputs[4].default_value=1.
            nt.nodes['Shear'].inputs[1].default_value=(.00128,.00155,.001)
    print('AERIAL8',k,count,flush=True)
