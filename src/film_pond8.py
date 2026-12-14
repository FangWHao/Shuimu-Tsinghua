"""Shape-keyed beads, feather glints, and wet masonry at the pond datum."""
from math import sin,cos,pi,radians
from mathutils import Matrix,Vector
import bpy
import numpy as np
from film_grasslight import Grass

def dew(sc,cam,spec):
    # Use only the actual hero instance of the floating pad. Follow both reed shape keys.
    q=next(o for o in sc.objects if o.get('asset')=='pad25' and o.data.shape_keys)
    bank=next(o for o in sc.objects if o.get('asset')=='pad25' and o.get('instance_count'))
    mesh=q.data;keys=mesh.shape_keys
    start,n,_=q['aqua_lamina'];rr=len(q['aqua_radii'])
    mid=spec['start']+68;sc.frame_set(mid);bpy.context.view_layer.update()
    inv=cam.matrix_world.inverted()
    def project(p):
        x,y,z=inv@p;return Vector((.5-x*cam.data.lens/(36*z),.5+y*cam.data.lens/(20.25*z)))
    def tr(i):
        p=bank.data.vertices[i].co
        r=bank.data.attributes['rot'].data[i].vector
        s=bank.data.attributes['size'].data[i].vector
        from mathutils import Euler
        return bank.matrix_world @ Matrix.LocRotScale(p,Euler(r),s)
    def dist(i):
        p=tr(i)@mesh.vertices[start].co
        return (p-cam.matrix_world.translation).length
    def err(i):
        uv=project(tr(i)@mesh.vertices[start].co)
        return (uv-Vector((.54,.589))).length+abs(dist(i)-2.47)*.166
    idx=min(range(len(bank.data.vertices)),key=err);T=tr(idx)
    assert dist(idx)<3.62,(idx,dist(idx))
    keys0,k1,k2=keys.key_blocks
    def position(v,a=k1.value,b=k2.value):
        p=keys0.data[v].co
        return T@(p+a*(k1.data[v].co-p)+b*(k2.data[v].co-p))
    def center(j,t):return int(start+1+j*n+t%n)
    picks=[]
    for j in range(2,rr-1,1):
        for t in range(0,n,7):
            v=center(j,t);p=position(v);u=project(p)
            if not .506<u.x<.807 or not .412<u.y<.721:continue
            radial=position(center(j+1,t))-position(center(j-1,t));across=position(center(j,t+3))-position(center(j,t-3))
            normal=radial.cross(across).normalized()
            if normal.z<0:normal=-normal
            if normal.z<.844 or (cam.matrix_world.translation-p).normalized().dot(normal)<.153:continue
            picks.append((v,p,u,normal))
    assert len(picks)>5,len(picks)
    water=bpy.data.materials.new('荷面 · 水滴');water.use_nodes=True
    b=water.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(.93,.974,.998,1)
    b.inputs['Transmission Weight'].default_value=1.;b.inputs['IOR'].default_value=1.333
    b.inputs['Roughness'].default_value=.037
    mat=bpy.data.meshes.new('荷面 · 水珠曲面')
    V=[(0,0,-.295)];F=[];steps=24
    for angle in np.linspace(2.46,.103,16):
        for j in range(steps):
            x=j*2*pi/steps
            V.append((sin(angle)*cos(x),sin(angle)*sin(x),.525+.852*cos(angle)))
            a=len(V)-1;b=1+(a-1)//steps*steps+(j+1)%steps
            if a<=steps:F.append((0,b,a))
            else:F.append((a-steps,b-steps,b,a))
    a=len(V);V.append((0,0,1.377))
    for j in range(steps):F.append((a-steps+j,a-steps+(j+1)%steps,a))
    mat.from_pydata(V,[],F,shade_flat=False);mat.materials.append(water);mat.update()
    taken=[];rng=np.random.default_rng(2084)
    for x,y,r in [(631,566,2.37),(641,571,.91),(650,560,.52),(608,591,1.1),(712,518,1.5),(719,522,.75),(752,501,.83),(569,612,.71),(540,586,.48),(670,584,.64),(682,567,.49),(585,591,.9),(763,507,.49)]:
        v,p,u,normal=min(picks,key=lambda a:(a[2]-Vector((x*.001,y*.001))).length)
        if any((p-z).length<.0049 for z in taken):continue
        taken.append(p)
        drop=bpy.data.objects.new('荷上 · 凝珠',mat);sc.collection.objects.link(drop)
        drop.rotation_mode='QUATERNION';drop.rotation_quaternion=normal.to_track_quat('Z','Y')
        drop.scale=(r*.001,r*.001*rng.uniform(.913,1.01),r*.001*rng.uniform(.927,1.02))
        p0=position(v,0.,0.);d1=position(v,1.,0.)-p0;d2=position(v,0.,1.)-p0
        for c in range(3):
            dr=drop.driver_add('location',c).driver
            for nm,key in [('f',k1),('g',k2)]:
                z=dr.variables.new();z.name=nm;z.type='SINGLE_PROP';target=z.targets[0]
                target.id_type='KEY';target.id=keys;target.data_path=key.path_from_id('value')
            dr.expression=f'{p0[c]:.10f}+f*({d1[c]:.10f})+g*({d2[c]:.10f})'
        drop['leaf_vertex']=v
    sc.frame_set(mid+1);bpy.context.view_layer.update()
    err=max((o.matrix_world.translation-position(o['leaf_vertex'],k1.value,k2.value)).length for o in sc.objects if 'leaf_vertex'in o)
    assert err<.00025,err
    print('LOTUS8',idx,round(dist(idx),3),len(taken),'offset mm',round(err*1000,4),flush=True)

class Wet(Grass):
    def bank(self):
        m,b,n,v=self.math,self.band,self.noise,self.vec
        rough=self.upstream(self.bs,'Roughness');base=self.upstream(self.bs,'Base Color')
        z=self.split(self.p)[2]
        tide=n(self.p,5.4,2.64,'Retreating water')
        scale=n(v('MULTIPLY',self.p,(22.,22.,4.)),1.,3.,'Basal damp',.387)
        soak=m('MULTIPLY_ADD',tide,.103,z)
        contact=b(soak,-.64,-.497,1.,0.)
        moss=m('MULTIPLY',contact,b(scale,.402,.71,.0,.394))
        self.C(self.bs,'Base Color',self.mix(base,'485036',moss))
        self.C(self.bs,'Roughness',m('MULTIPLY',rough,b(moss,.02,.47,1.,.68)))
        self.arrange()
    def plume(self,kind):
        # The contact line already has a dedicated shader. Vary only the glancing response above it.
        m,b,n,v=self.math,self.band,self.noise,self.vec
        p=self.N('TexCoord',0,0,'Plumage coordinates').outputs['Object']
        s=n(v('MULTIPLY',p,(173.,38.,107.)),1.,2.13,'Interlocked barbules',.323)
        old=self.upstream(self.bs,'Roughness')
        f=self.N('LayerWeight',0,0,'Keratin incidence');self.C(f,0,.33)
        self.C(self.bs,'Roughness',m('MULTIPLY',old,b(s,.22,.723,.836,1.11)))
        tint=self.upstream(self.bs,'Base Color')
        broad=n(p,49.2,2.7,'Feather groups')
        brightness=b(broad,.27,.715,.809,1.107)
        tint=self.mult(tint,brightness,.673)
        if kind in ('sail','flank','mantle','crest'):
            tint=self.mult(tint,(.844,1.073,1.117),m('MULTIPLY',b(s,.29,.72,.113,.731),f.outputs['Facing']))
        self.C(self.bs,'Base Color',tint)
        self.arrange()

def add(sc,cam,spec):
    k=spec['key'];n=0
    if k=='D01':dew(sc,cam,spec)
    for mat in list(bpy.data.materials):
        if not mat.users or not mat.node_tree or not any(n.type=='BSDF_PRINCIPLED' for n in mat.node_tree.nodes):continue
        name=mat.name.partition('.')[0];st=name.split('_')[-1]
        if k=='D02' and name.startswith('aqua_') and st in ('down','spot','flank','mantle','sail','crest','bill'):
            Wet(mat).plume(st);n+=1
        if k in ('D03','K07','K08') and (name=='wetstone' or name.startswith('aqua_')and st in ('dressed','ashlar','plinth','landing')):
            Wet(mat).bank();n+=1
    print('POND8',k,n,flush=True)
