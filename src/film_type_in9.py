"""Old Library. Binder's front, 0.20 mm hot press on cloth. Position in unscaled cover space."""
import bpy,bmesh,math
from mathutils import Matrix,Vector
from film_grasslight import Grass
class Ink(Grass):
    def ink(self):
        m,b=self.math,self.band
        p=self.N('TexCoord',0,0,'Binding cloth').outputs['Object']
        fibre=self.noise(self.vec('MULTIPLY',p,(541.,326.,776.)),1.,2.3,'Linen tooth',.17)
        touch=self.noise(self.p,31.2,2,'Thumb rub',.233)
        br=self.upstream(self.bs,'Base Color')
        self.C(self.bs,'Base Color',self.mult(br,b(touch,.17,.762,.698,1.07)))
        self.C(self.bs,'Roughness',m('MULTIPLY_ADD',fibre,.158,b(touch,.21,.723,.259,.467)))
        bump=self.N('Bump',0,0,'Ink')
        self.C(bump,'Strength',.245);self.C(bump,'Distance',.000166);self.C(bump,'Height',fibre)
        self.C(self.bs,'Normal',bump.outputs[0]);self.arrange()
def add(sc,cam,spec):
    if spec['key']!='I03' or sc.get('book9'):return
    ob=bpy.data.objects['新书 | 雷雨'];data=ob.data
    t=Matrix.Translation((0,0,.0195))@Matrix.Rotation(math.radians(-7.75),4,'X')
    inv=t.inverted();ink=data.materials.find('teal')
    mat=data.materials[ink].copy();mat.name='雷雨 • 蓝绿油墨'
    Ink(mat).ink();data.materials[ink]=mat
    bm=bmesh.new();bm.from_mesh(data)
    vs={v for f in bm.faces if f.material_index==ink for v in f.verts}
    old=set()
    for v in vs:
        p=inv@v.co
        if p.z<.109 and p.x<.0:old.add(v);continue
        p.y=-.020709+(.023+p.y)*.065
        v.co=t@p
    assert len(old)==12
    bmesh.ops.delete(bm,geom=list(old),context='VERTS')
    # Small type follows the page instead of floating in front of the jacket.
    curve=bpy.data.curves.new('四幕话剧','FONT')
    curve.body='四幕话剧';curve.align_x='CENTER';curve.align_y='CENTER'
    curve.font=bpy.data.fonts.load('C:/Windows/Fonts/simsun.ttc',check_existing=True)
    curve.space_character=1.16;curve.size=.0121;curve.resolution_u=3;curve.fill_mode='FRONT'
    overlay=bpy.data.objects.new('衬字',curve);sc.collection.objects.link(overlay)
    bpy.context.view_layer.update()
    ob2=overlay.evaluated_get(bpy.context.evaluated_depsgraph_get())
    letter=ob2.to_mesh()
    text=[bm.verts.new(t@Vector((v.co.x-.036,-.02064,v.co.y+.1035)))for v in letter.vertices]
    for f in letter.polygons:bm.faces.new([text[j]for j in f.vertices]).material_index=ink
    ob2.to_mesh_clear()
    bpy.data.objects.remove(overlay,do_unlink=True);bpy.data.curves.remove(curve)
    bm.normal_update();bm.to_mesh(data);bm.free();data.update()
    front=[(inv@data.vertices[i].co).y for p in data.polygons if p.material_index==ink for i in p.vertices]
    assert min(front)>-.02076 and min(front)<-.02056
    print('TYPE9',len(text),'vertices',round((-min(front)-.0205)*1e3,3),'mm',flush=True)
    sc['book9']=True

