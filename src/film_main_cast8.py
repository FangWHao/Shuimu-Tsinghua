"""Raking light on actual cladding courses. Keep the original stone maps and room apertures."""
import bpy,bmesh,math
import numpy as np
from mathutils import Matrix,Vector
from film_grasslight import Grass
from math import radians
LAYER='masonry8'
class Stone(Grass):
    def polish(self):
        m,b=self.math,self.band
        A=self.N('Attribute',0,0,'Actual dressed stone face');A.attribute_name=LAYER
        u,h,t=self.split(A.outputs['Vector'])
        # Front-facing panel coordinates run from -1..1 in each direction.
        edge=m('MAXIMUM',m('ABSOLUTE',u),m('ABSOLUTE',h))
        edge=b(edge,.824,1.)
        horizontal=b(h,-1.,-.731,1.,0.)
        real=b(t,.04,.123)
        tide=m('MULTIPLY',real,m('MULTIPLY',horizontal,b(t,.16,.979,.22,.96)))
        line=self.noise(self.vec('MULTIPLY',self.p,(6.5,7.6,.409)),1.,3.,'Dried traces beside joints',.22)
        restore=self.noise(self.vec('MULTIPLY',self.p,(.187,.187,.097)),1.,3.71,'Wash and replacement batches',.326)
        br=self.upstream(self.bs,'Base Color');r=self.upstream(self.bs,'Roughness')
        wash=m('MULTIPLY',b(line,.265,.669,.19,.82),b(restore,.266,.688,.25,.86))
        aged=m('MULTIPLY_ADD',edge,.358,m('MULTIPLY',tide,.537))
        grad=m('MULTIPLY',b(line,.343,.696,.51,1.0),aged)
        # Retain the pale warm stone. Only tiny islands adjacent to the saw cuts
        # have a cooler porous rim. The surface immediately below a sill is darker.
        warm=self.mix((.856,.815,.774),(1.131,1.108,1.093),b(t,.1,1.))
        rgb=self.mult(br,warm,m('MULTIPLY',real,.538))
        rgb=self.mult(rgb,(.631,.683,.719),grad)
        rgb=self.mult(rgb,(.679,.654,.618),m('MULTIPLY',wash,.765))
        self.C(self.bs,'Base Color',rgb)
        self.C(self.bs,'Roughness',m('MULTIPLY_ADD',grad,.213,m('MULTIPLY',r,b(line,.18,.817,.895,1.068)),limit=True))
        self.arrange()
    def tint(self,wide=False):
        m,b=self.math,self.band
        layer=self.N('ObjectInfo',0,0,'Window assembly').outputs['Random']
        geo=self.N('NewGeometry',0,0,'Sash')
        leaf=geo.outputs['Random Per Island']
        mix=m('MULTIPLY_ADD',layer,.835,m('MULTIPLY',leaf,.165))
        factor=leaf if wide else mix
        trans=next(n for n in self.n.ns if n.type=='BSDF_TRANSPARENT')
        t0=self.upstream(trans,0);r0=self.upstream(self.bs,'Roughness')
        self.C(trans,0,self.mult(t0,self.mix((.825,.852,.913),(1.154,1.107,1.012),factor)))
        self.C(self.bs,'Roughness',m('MULTIPLY',r0,b(factor,.02,.983,.794,1.369)))
        glossy=self.upstream(self.bs,'Base Color')
        self.C(self.bs,'Base Color',self.mult(glossy,self.mix((.914,.939,.95),(1.024,1.021,1.0),factor)))
        self.arrange()

def edge(sc,spec):
    obj=next(o for o in sc.objects if o.name.startswith('中央主楼 |'))
    data=obj.data
    n=len(data.polygons)
    idx=[data.materials.find('mainext_'+k) for k in ('apron','pier')]
    assert all(i>=0 for i in idx)
    bm=bmesh.new();bm.from_mesh(data);bm.normal_update()
    L=bm.loops.layers.float_vector.new(LAYER)
    loc=(Matrix.Translation((372.84,-74.23,.1))@Matrix.Rotation(radians(1.644),4,'Z')).inverted()@obj.matrix_world
    r=loc.to_3x3()
    panels=[];covered=set()
    for f in bm.faces:
        if f.material_index not in idx or len(f.verts)!=4:continue
        v=r@f.normal
        # South and west form the silhouette from the pool and the stairs.
        if v.y>-.988 and v.x>-.988:continue
        A=0 if v.y<-.98 else 1
        if A and spec['key']=='E01':continue
        pts=[loc@l.vert.co for l in f.loops]
        u=[p[A] for p in pts];h=[p.z for p in pts]
        w=max(u)-min(u);z=max(h)-min(h)
        if w<.267 or z<.231 or w>3.7 or z>5.:continue
        if A and min(u)>39.5:continue
        if not A and pts[0].y>6.:continue
        center=loc@f.calc_center_median()
        t=.151+.84*((math.sin(center.x*.914+center.z*19.164+center.y*14.317)*721.71)%1.)
        for i,l in enumerate(f.loops):
            l[L]=(2.*(u[i]-min(u))/w-1.,2.*(h[i]-min(h))/z-1.,t)
        panels.append(f)
        covered.add(f.material_index)
    assert len(panels)>650 and covered==set(idx)
    if spec['key']=='E02':
        # Shallow hand-dressed arris on the surface. Each slab is a separate closed solid.
        bmesh.ops.inset_individual(bm,faces=panels,thickness=.0082,depth=.0048,use_even_offset=True)
    bm.normal_update()
    bm.to_mesh(data);bm.free();data.update()
    for i in idx:
        m=data.materials[i].copy();data.materials[i]=m
        m.name='主楼 • 斧凿石材 '+str(i)
        Stone(m).polish()
    attr=data.attributes[LAYER];assert attr.domain=='CORNER'
    values=np.empty((len(attr.data),3),np.float32);attr.data.foreach_get('vector',values.ravel())
    assert np.isfinite(values).all()
    assert np.count_nonzero(values[:,2])>=len(panels)*4
    print('ASHLAR8',spec['key'],len(panels),'visible sides',len(data.polygons)-n,'new chamfer faces',flush=True)

def add(sc,cam,spec):
    if spec['key'] not in ('E01','E02') or sc.get('ashlar8'):return
    edge(sc,spec);counter=0
    for k in ('smoke','light','sea','silver','clear','crown','veil','loggia'):
        mat=bpy.data.materials.get('mainext_'+k)
        if mat and mat.users and mat.node_tree and any(n.type=='BSDF_TRANSPARENT'for n in mat.node_tree.nodes):
            Stone(mat).tint(k in ('crown','veil','loggia'));counter+=1
    sc['ashlar8']=True
    print('WINDOW8',spec['key'],counter,flush=True)

