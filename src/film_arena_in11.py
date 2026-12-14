"""I11. Camera-facing surfaces in the competition hall. Distances in campus metres."""
import bpy,math
from math import cos,sin,pi
from mathutils import Vector, Matrix
from film_grasslight import Grass
A=.03411817176764553
X,Y=365.123,232.9155
class Court(Grass):
    def light(self,k):
        m,V,n,b,C=self.math,self.vec,self.noise,self.band,self.C
        base=self.upstream(self.bs,'Base Color')
        seed=self.N('ObjectInfo',0,0,'Cast variation').outputs['Random']
        def finish(h,w=.14,depth=.00057):
            node=self.N('Bump',0,0,'Break the grazing highlight')
            C(node,'Distance',depth);C(node,'Height',h);C(node,'Strength',w)
            if self.bs.inputs['Normal'].is_linked:C(node,'Normal',self.upstream(self.bs,'Normal'))
            C(self.bs,'Normal',node.outputs[0])
        if k in ('sportwood','paint_183855','paint_2a526a','lines'):
            x,y,_=self.split(V('ADD',self.p,(-X,-Y,-.106)))
            u=m('ABSOLUTE',m('MULTIPLY_ADD',x,cos(A),m('MULTIPLY',y,sin(A))))
            v=m('MULTIPLY_ADD',x,-sin(A),m('MULTIPLY',y,cos(A)))
            r=m('SQRT',m('ADD',m('POWER',m('SUBTRACT',u,12.425),2.),m('MULTIPLY',v,v)))
            arc=b(m('ABSOLUTE',m('SUBTRACT',r,6.73)),.082,1.811,1.,0.)
            worn=m('MAXIMUM',arc,b(r,1.62,5.12,.77,0.))
            buff=n(V('MULTIPLY',self.p,(.258,2.639,1.)),1.,3.69,'Strip mop on maple',.21)
            tread=n(self.p,4.48,3.45,'Rubber heel',.61)
            shoe=m('MULTIPLY',worn,b(tread,.372,.772,.037,.874))
            clear=m('MULTIPLY_ADD',buff,.127,m('MULTIPLY_ADD',shoe,.143,.134))
            C(self.bs,'Coat Roughness',clear)
            C(self.bs,'Coat IOR',1.486)
            C(self.bs,'Coat Weight',b(buff,.105,.807,.71,.417))
            C(self.bs,'Roughness',m('MULTIPLY_ADD',shoe,.14,b(buff,.198,.801,.204,.346)))
            C(self.bs,'Base Color',self.mult(base,(.849,.867,.885),shoe))
            finish(tread,.182,.00032)
        elif k in ('cream','panel','whitepanel','limestone','concrete'):
            warp=n(V('MULTIPLY',self.p,(.27,.27,.533)),1.,3.39,'Roof bays and aisle traffic',.16)
            pores=n(self.p,18.63,2.27,'Cast skin')
            C(self.bs,'Base Color',self.mult(base,b(warp,.195,.813,.791,1.094)))
            C(self.bs,'Roughness',b(pores,.21,.732,.387,.698))
            finish(pores,.14,.0015)
        elif k in ('paint_1d4e79','paint_2b699b','paint_457caa','paint_648cab'):
            shell=self.N('TexCoord',0,0,'Seat shell').outputs['Object']
            polish=n(shell,19.,2.46,'Contact wear')
            C(self.bs,'Roughness',m('MULTIPLY_ADD',seed,.152,b(polish,.28,.799,.165,.287)))
            C(self.bs,'Base Color',self.mult(base,b(seed,0.,1.,.838,1.113)))
            C(self.bs,'Coat Weight',.169);C(self.bs,'Coat Roughness',b(seed,0.,1.,.135,.291))
            finish(polish,.123,.00054)
        elif k=='steel':
            grain=n(self.p,7.84,2.56,'Service rail')
            C(self.bs,'Roughness',b(grain,.21,.813,.201,.504))
            C(self.bs,'Base Color',self.mult(base,b(grain,.2,.8,.806,1.051)))
            finish(grain,.099,.00052)

def sideline(sc):
    # Small mobile rack on the sideline, in front of the far bench. Pole centres
    # leave a 172 mm cradle beneath each 238 mm ball. The four casters rest at z .162.
    import bmesh
    mat=[]
    for name,color,rough,metal in [
        ('Powder enamel',(.028,.085,.125),.384,.46),('Caster',(.022,.021,.019),.628,0),
        ('Leather',(.447,.095,.025),.632,0),('Worn leather',(.541,.138,.042),.564,0),
        ('Aluminium',(.464,.523,.584),.341,.76)]:
        a=bpy.data.materials.new('综体 • '+name);a.use_nodes=True
        p=next(z for z in a.node_tree.nodes if z.type=='BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value=(*color,1.)
        p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
        mat.append(a)
    bm=bmesh.new()
    def make(fn,k,**kw):
        v=fn(bm,**kw)['verts']
        for x in v:
            for f in x.link_faces:f.material_index=k;f.smooth=True
    def tube(a,b,k=0,r=.014):
        v=Vector(b)-Vector(a)
        t=Matrix.Translation(Vector(a)+.5*v)@v.to_track_quat('Z','Y').to_matrix().to_4x4()
        make(bmesh.ops.create_cone,k,cap_ends=True,segments=9,radius1=r,radius2=r,depth=v.length,matrix=t)
    for s in (-1.,1.):
        x=.648*s
        for side in (-1,1):
            y=.166*side
            tube((x,y,.079),(x,y,1.041),0,.018)
            tube((x,y-.019,.053),(x,y+.019,.053),1,.053)
            tube((x,y-.024,.053),(x,y+.024,.053),4,.022)
        for z in (.171,.54,.909,1.024):tube((x,-.184,z),(x,.184,z),4 if z>1 else 0)
        for z in (.171,.54,.909):tube((-.657,s*.086,z),(.657,s*.086,z),4,.013)
    for j,z in enumerate((.171,.54,.909)):
        for i in range([4,5,3][j]):
            c=Vector((-.493+i*.246,0,z+math.sqrt(.132**2-.086**2)))
            make(bmesh.ops.create_uvsphere,2+(i+2*j)%3//2,u_segments=18,v_segments=12,radius=.119,matrix=Matrix.Translation(c))
            for normal in ('X','Z'):
                M=Matrix.Rotation(i*1.97+j*.431,3,'Y')@Matrix.Rotation(1.57,3,normal)
                def p(t):return c+M@Vector((.118*cos(t),.118*sin(t),0))
                for h in range(24):tube(p(h*pi/12),p((h+1)*pi/12),1,.0042)
    mesh=bpy.data.meshes.new('主场 · 活动球架');bm.to_mesh(mesh);bm.free()
    for m in mat:mesh.materials.append(m)
    ob=bpy.data.objects.new('综体 · 训练球架',mesh);sc.collection.objects.link(ob)
    ob.rotation_euler.z=A-.073
    ob.location=(X-10.153*cos(A)-9.544*sin(A),Y-10.153*sin(A)+9.544*cos(A),.268)
    return len(mesh.polygons)

def add(sc,cam,spec):
    if spec['key']!='I11' or sc.get('arena_11'):return
    used={}
    keys={'sportwood','paint_183855','paint_2a526a','lines','panel','whitepanel','limestone','concrete','cream','steel',
          'paint_1d4e79','paint_2b699b','paint_457caa','paint_648cab'}
    for obj in list(sc.objects):
        if obj.type!='MESH' or not obj.name.startswith(('比赛场 |','金属屋面 |','主馆 | 花岗石','二层固定看台','活动看台 ·','座壳 • ','吊挂灯桥')):continue
        for i,src in enumerate(obj.data.materials):
            if not src or src.name not in keys or not src.node_tree:continue
            if not any(n.type=='BSDF_PRINCIPLED'for n in src.node_tree.nodes):continue
            if src.name not in used:
                dst=src.copy();dst.name='综体 • '+src.name;Court(dst).light(src.name)
                used[src.name]=dst
            obj.data.materials[i]=used[src.name]
    assert {'sportwood','steel','panel','paint_1d4e79'}<=set(used)
    for lamp in sc.objects:
        if lamp.type=='LIGHT' and '综体 |' in lamp.name:
            pos=lamp.matrix_world.translation
            lamp.data.energy*=(.712 if '看台' in lamp.name else 1.12+.154*cos(pos.x*.27+pos.y*.14))
    print('ARENA11',list(used),sideline(sc),flush=True)
    sc['arena_11']=1

