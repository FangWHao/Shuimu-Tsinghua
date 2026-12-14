"""Mown autumn turf for moving shots on the central quadrangle.

The interlude adds grass blades, small rosettes and a scattering of curled
ginkgo leaves. Read the turf, relief and hardscape of the set in metres.
Cull once against the complete camera track so a take can be split among
render workers with identical scatter. The source turf materials are left
alone. Uses the standard library, Blender and its bundled NumPy.
"""
from math import atan2, cos, pi, sin, sqrt, tau
import random
import time

import bpy
from mathutils import Euler
from mathutils.bvhtree import BVHTree
import numpy as np

from leaf_space import Frusta, channels


GROUND = ('大草坪与公共绿地',)
RELIEF = ('草坪面 • 局部坡度和排水坡',)
PAVING = ('日晷南端', '日晷草坪', '1920 • 日晷', '建筑散水与场前硬地',
          '人行步道', '主路系统', '支路', '骑行路', '广场铺地', '道路 • 侧石',
          '停放区划线', '集中停车场')
FIXTURES = {'treebed':1.174, 'streetlid':.454, 'poster':.485,
            'board':2.884, 'garden_':.281, 'light_':.215,
            'bench_':1.211, 'bin_':.455}
PALETTE = (
    '3f6128', '52762e', '647c32', '788c3a', '688438', '447034',
    '73863a', '566c29', '7c8539', '859344', '758037', '637731')
DRY = ('a39753', 'ae9853', '8d8145', 'b19e60', '857a43')


def _array(seq, field, dim, dtype=np.float32):
    data=np.empty(len(seq)*dim,dtype=dtype)
    seq.foreach_get(field,data)
    return data.reshape(-1,dim)


def _mesh(ob,lo,hi):
    """World triangles. Use Blender's diagonals on the drainage quads."""
    me=ob.data
    xyz=_array(me.vertices,'co',3)
    m=np.asarray(ob.matrix_world)
    xyz=xyz@m[:3,:3].T+m[:3,3]
    idx=_array(me.loop_triangles,'vertices',3,np.int32)
    if not len(idx):
        return np.empty((0,3,3))
    tris=xyz[idx]
    use=(tris.min(1)<hi).all(1)&(tris.max(1)>lo).all(1)
    return tris[use]


def _bvh(tris):
    if not len(tris):
        return None
    return BVHTree.FromPolygons(tris.reshape(-1,3).tolist(),
                                np.arange(3*len(tris)).reshape(-1,3).tolist(),
                                all_triangles=True)


def _border(tris):
    # Shared edges of the two triangles under a patch must not mow a
    # diagonal line through the lawn. Quantise only for matching edges.
    edges=tris[:,((0,1),(1,2),(2,0)),:2].reshape(-1,2,2)
    pairs={}
    for a,b in edges:
        key=tuple(sorted((tuple(np.round(a,5)),tuple(np.round(b,5)))))
        if key in pairs:
            pairs.pop(key)
        else:
            pairs[key]=(a,b)
    return np.array(list(pairs.values()))


def _terrain(sc,lo,hi,opts):
    zones=tuple(opts.get('ground',GROUND))
    slopes=tuple(opts.get('relief',RELIEF))
    paving=PAVING+tuple(opts.get('avoid',()))
    flat,relief,hard,fixtures=[],[],[],[]
    for ob in sc.objects:
        if ob.type!='MESH' or ob.hide_render:
            continue
        if 'asset' in ob:
            if 'instance_count' not in ob:
                continue
            radius=next((r for k,r in FIXTURES.items() if ob['asset'].startswith(k)),None)
            if radius is None:
                continue
            size=_array(ob.data.attributes['size'].data,'vector',3)
            pos=_array(ob.data.vertices,'co',3)
            mat=np.asarray(ob.matrix_world)
            pos=pos@mat[:3,:3].T+mat[:3,3]
            r=size[:,:2].max(1)*radius
            ok=((pos[:,:2]+r[:,None]>lo[:2]).all(1)&
                (pos[:,:2]-r[:,None]<hi[:2]).all(1)&(pos[:,2]<hi[2]))
            fixtures.extend(zip(pos[ok,:2],r[ok]))
        elif ob.name.startswith(zones):
            flat.extend(_mesh(ob,lo,hi))
        elif ob.name.startswith(slopes):
            relief.extend(_mesh(ob,lo,hi))
        elif ob.name.startswith(paving):
            hard.extend(_mesh(ob,lo,hi))
    if not flat:
        return None
    hard=np.asarray(hard).reshape(-1,3,3)
    if len(hard):
        # Project caps of pavers, flower boxes and slabs to the ground.
        # Retain the whole footprint even when a slab rises above grade.
        hard[:,:,2]=0.
        a,b=hard[:,1,:2]-hard[:,0,:2],hard[:,2,:2]-hard[:,0,:2]
        hard=hard[np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])>1.e-10]
    flat=np.asarray(flat)
    return (_bvh(flat),_bvh(np.asarray(relief)),_bvh(hard),
            _border(flat),fixtures)


def _sites(shot,reach,seed):
    """A fixed, jittered ENU lattice culled by a union of shot frusta."""
    rng=np.random.default_rng(seed)
    lo,hi=shot.bounds(reach,-.02,1.)
    spacing=.163
    x,y=np.mgrid[tuple(slice(int(np.floor(lo[i]/spacing)),int(np.ceil(hi[i]/spacing)))
                       for i in (0,1))]
    points=(np.column_stack((x.ravel(),y.ravel()))+rng.uniform(-.084,1.084,(x.size,2)))*spacing
    distance=np.full(len(points),1.e6)
    p=np.column_stack((points,np.full(len(points),.144)))
    for k in sorted(set([*range(0,shot.count,5),shot.count-1])):
        d=(p-shot.c[k])@shot.axes[k].T
        depth=d[:,2]
        size=depth[:,None]*shot.gate[k]
        lateral=d[:,:2]-shot.shift[k]*size
        # Include the narrow off-frame band which may cast a shadow or
        # enter during a rolling camera move between samples.
        keep=(depth>.08)&(np.abs(lateral)<size*.533+.615).all(1)
        distance[keep]=np.minimum(distance[keep],depth[keep])
    x,y=points.T
    # Mowing and irrigation are tied to the quad, not to camera depth.
    patch=.51+.255*np.sin(x*1.26+y*.322)*np.cos(.78*y-.562*x)
    patch+=.178*np.sin(x*4.65-y*2.116)*np.sin(x*1.92+y*6.74)
    patch+=.065*np.sin(x*10.732+y*16.16)
    p_keep=np.minimum(1.,.263+.843*np.exp(-(distance/21.7)**2))
    p_keep*=np.clip((reach-distance)/6.,0.,1.)*(.58+.724*patch)
    ids=(distance<reach)&(rng.random(len(points))<p_keep)
    return points[ids],distance[ids],patch[ids]


def _plant(points,distance,patch,terrain,seed,wind):
    """Use the highest actual turf triangle and a conservative edge setback."""
    base,relief,hard,borders,fixtures=terrain
    clearance=np.full(len(points),3.)
    for a,b in borders:
        v=b-a
        f=np.clip((points-a)@v/max(1.e-10,v@v),0.,1.)
        d=np.linalg.norm(points-a-f[:,None]*v,axis=1)
        np.minimum(clearance,d,out=clearance)
    for center,radius in fixtures:
        np.minimum(clearance,np.linalg.norm(points-center,axis=1)-radius,out=clearance)
    rng=random.Random(seed)
    U=rng.uniform
    rows={}
    stats={'setbacks':0,'edge':0,'on_relief':0}
    for (x,y),d,moist,edge in zip(points,distance,patch,clearance):
        start=(float(x),float(y),2.)
        pos,n,face,_=base.ray_cast(start,(0.,0.,-1.),3.)
        if pos is None:
            continue
        if hard is not None:
            q=hard.find_nearest((x,y,0.),.65)[3]
            if q is not None:
                edge=min(edge,q)
        if edge<.077:
            stats['setbacks']+=1
            continue
        if relief is not None:
            peak,norm,_,_=relief.ray_cast(start,(0.,0.,-1.),3.)
            if peak is not None and peak.z>pos.z:
                pos,n=peak,norm
                stats['on_relief']+=1
        if n.z<0:
            n=-n
        # Blend neighbouring passes of the mower, including the shallow
        # pressed turn next to the kerb.
        margin=min(1.,max(.0,(edge-.04)/.466))
        axis=x+.057*y+.109*sin(y*.167+x*.073)
        pass_lay=sin(2.057*axis)
        yaw=wind+.238*sin(y*.741+x*.173)+.344*pass_lay+U(-.384,.384)
        height=U(.82,1.125)*(.778+.437*moist)*(.641+.359*margin)
        height*=1.+.084*pass_lay
        spread=U(.864,1.184)
        if margin<1.:
            stats['edge']+=1
        # A narrow mixture of finer turf, broad leaves and paler
        # maturing shoots prevents regular dark dots in the distance.
        k=rng.randrange(5)
        if moist>.578 and rng.random()<.49:
            k=5+rng.randrange(3)
        elif moist<.393 and rng.random()<.57:
            k=8+rng.randrange(2)
        if d>18. and rng.random()<min(.93,(d-18.)/12.):
            k=10+rng.randrange(4)
        if d<4.95 and edge>.573:
            # Full blades only matter in the opening rack focus. The
            # choice is permanent for the take, including the lift.
            k+=16
        if margin<.69:
            k=14+rng.randrange(2)
        # Store the actual clearing radius for a final check against
        # the fully formed and wind-deformed prototype before instancing.
        rows.setdefault(k,[]).append((x,y,pos.z,n.x,n.y,n.z,yaw,
                                      spread,height,edge,d))
    return rows,stats


def _linear(hexcode):
    return tuple(((v/255.+.055)/1.055)**2.4 for v in bytes.fromhex(hexcode))


class _Shoots:
    """Individual tillers, their attached blades, and occasional plantains."""
    def __init__(self,k):
        self.v=[]
        self.colors=[]
        self.faces=[]
        self.roots=[]
        self.close=k>=16
        self.rng=random.Random(768083+k*13861)
        self.detail=random.Random(478633+k*19751)
        k%=16
        self.slender=10<=k<=13
        self.pressed=k>=14
        self.dry=k in (8,9,13)
        self.wide=k in (5,6,7,12)
        self.tint=(.911,.982,.876,1.031,1.067,.895,.964,1.04,
                   1.07,1.036,.938,1.097,1.,1.052,1.,.921)[k]
        self.make()

    def point(self,p,color,mul):
        self.v.append(p)
        self.colors.append(tuple(c*mul*self.tint for c in color)+(1.,))

    def blade(self,x,y,h,a,w,lean,color,pale,clipped):
        """Ribbon with a curved centreline and independent lateral twist."""
        U=self.rng.uniform
        turn=U(-.88,.79)
        curl=U(.029,.211)
        bend=U(-.253,.248)*lean
        c,s=cos(a),sin(a)
        fresh=U(.773,1.189)
        i=len(self.v)
        self.roots.append(i)
        count=6 if self.close else 2 if self.slender else 3
        cut=self.detail.uniform(-.825,1.193) if self.close else 0.
        bow=self.detail.uniform(-.417,.521) if self.close else 0.
        fold=self.detail.uniform(.12,.365) if self.close else 0.
        for j in range(count+1):
            t=j/count
            dx=lean*(.183*t+.817*t*t)
            side=bend*sin(t*pi)
            cx=x+c*dx-s*side+.0076*t*t
            cy=y+s*dx+c*side
            z=-.014+h*(t-curl*t*t*t)
            # Blades finish at different angles. Dry exposed tips retain
            # a short lighter portion above the last live node.
            r=w*(1.-(.61 if clipped else .953)*t**1.565)
            pitch=a+turn*(t-.26)
            u,v=-sin(pitch)*r,cos(pitch)*r
            light=(.311+.915*min(1.,t*1.421))*fresh
            pigment=pale if j==count and pale else color
            if self.close:
                # A channel along the midrib. Cupping flattens on the
                # outward turn, where the clipped end shows a pale bevel.
                dz=r*bow*(.562+.438*t)+w*cut*t**9*(.716 if clipped else .088)
                dip=r*fold*(1.03-.54*t)
                self.point((cx-u,cy-v,z-dz),pigment,light*.887)
                self.point((cx,cy,z-dip),pigment,light*1.123)
                self.point((cx+u,cy+v,z+dz),pigment,light)
                if j:
                    self.faces.extend(((i,i+1,i+4,i+3),(i+1,i+2,i+5,i+4)))
                    i+=3
            else:
                self.point((cx-u,cy-v,z-r*.145),pigment,light*.895)
                self.point((cx+u,cy+v,z+r*.145),pigment,light)
                if j:
                    self.faces.append((i,i+1,i+3,i+2))
                    i+=2

    def rosette(self,x,y):
        U=self.rng.uniform
        for k in range(self.rng.randint(5,8)):
            a=2.399963*k+U(-.313,.329)
            c,s=cos(a),sin(a)
            length=U(.032,.073)
            w=U(.0045,.0091)
            lift=U(.046,.082)
            color=_linear(self.rng.choice(('3a652d','537832','5c853e','678637')))
            i=len(self.v)
            self.roots.append(i)
            for t,b in ((0.,.108),(.44,.453),(.715,1.),(.914,.698),(1.,.129)):
                xx=x+c*length*t
                yy=y+s*length*t
                z=lift*sin(t*1.891)-.012
                u,v=-s*w*b,c*w*b
                self.point((xx-u,yy-v,z),color,.55+.47*t)
                self.point((xx,yy,z+.0019*b),color,.66+.71*t)
                self.point((xx+u,yy+v,z),color,.51+.39*t)
                if t:
                    self.faces.extend(((i,i+1,i+4,i+3),(i+1,i+2,i+5,i+4)))
                    i+=3

    def make(self):
        U=self.rng.uniform
        count=32 if self.pressed else 49 if self.slender else 62
        radius=.091 if self.pressed else .141
        phase=U(-pi,pi)
        for idx in range(count):
            a=phase+2.399963*idx+U(-.186,.189)
            r=radius*sqrt((idx+U(.04,.95))/count)
            x,y=r*cos(a),r*sin(a)
            h=U(.066,.113)*(.918+.185*sin(19.4*x+8.731*y+phase))
            h*=.91 if self.dry else 1.065 if self.wide else 1.
            color=_linear(self.rng.choice(PALETTE))
            az=U(-pi,pi)
            for j in range(self.rng.randint(3,5)):
                heading=az+j*2.39996+U(-.412,.365)
                length=h*U(.771,1.197)
                width=U(.00162,.00365)*(1.172 if self.wide else 1.)
                lean=length*U(.144,.581)*(.758 if self.pressed else 1.)
                dry=self.rng.random()<(.184 if self.dry else .031)
                pigment=_linear(self.rng.choice(DRY)) if dry else color
                tip=_linear(self.rng.choice(DRY)) if self.rng.random()<.117 else None
                self.blade(x+U(-.003,.003),y+U(-.003,.003),length,heading,width,
                           lean,pigment,tip,self.rng.random()<.617)
        if self.wide and not self.slender:
            self.rosette(U(-.075,.079),U(-.075,.079))


def _material():
    mat=bpy.data.materials.new('Quadrangle • bent fescue and clover')
    mat.use_nodes=True
    tree=mat.node_tree
    links=tree.links
    nodes=tree.nodes
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in nodes if n.type=='OUTPUT_MATERIAL')
    bs.location=(0,0)
    out.location=(645,160)
    def node(t,x,y):
        n=nodes.new('ShaderNode'+t)
        n.location=(x,y)
        return n
    col=node('VertexColor',-773,428)
    col.layer_name='Cuticle'
    info=node('ObjectInfo',-893,-92)
    geo=node('NewGeometry',-1180,209)
    grain=node('TexNoise',-943,192)
    grain.inputs['Scale'].default_value=1.519
    grain.inputs['Detail'].default_value=2.47
    grain.inputs['Roughness'].default_value=.613
    links.new(geo.outputs['Position'],grain.inputs['Vector'])
    wet=node('MapRange',-684,117)
    for j,v in enumerate((.321,.698,.15,1.),1):
        wet.inputs[j].default_value=v
    links.new(grain.outputs['Fac'],wet.inputs[0])
    tilt=node('MixRGB',-473,107)
    tilt.inputs[1].default_value=(.523,.679,.794,1.)
    tilt.inputs[2].default_value=(1.344,1.144,.932,1.)
    links.new(wet.outputs[0],tilt.inputs[0])
    strength=node('MapRange',-465,-139)
    strength.inputs[3].default_value=.57
    strength.inputs[4].default_value=1.
    links.new(info.outputs['Random'],strength.inputs[0])
    dye=node('MixRGB',-229,358)
    dye.blend_type='MULTIPLY'
    links.new(strength.outputs[0],dye.inputs[0])
    links.new(col.outputs['Color'],dye.inputs[1])
    links.new(tilt.outputs[0],dye.inputs[2])
    links.new(dye.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.581
    bs.inputs['Specular IOR Level'].default_value=.223
    bs.inputs['Sheen Weight'].default_value=.052
    through=node('MixRGB',-13,480)
    through.blend_type='MULTIPLY'
    through.inputs[0].default_value=1.
    through.inputs[2].default_value=(1.493,1.553,1.13,1.)
    links.new(dye.outputs[0],through.inputs[1])
    tr=node('BsdfTranslucent',210,466)
    links.new(through.outputs[0],tr.inputs[0])
    blend=node('MixShader',425,199)
    blend.inputs[0].default_value=.304
    links.new(bs.outputs[0],blend.inputs[1])
    links.new(tr.outputs[0],blend.inputs[2])
    links.new(blend.outputs[0],out.inputs['Surface'])
    return mat


def _near_grass(mesh,verts,pos,angle,scale,sites,cache,motion=None):
    """Gather only local blade triangles for supporting curled fallen leaves."""
    radius=np.linalg.norm(verts[:,:2],axis=1).max()
    index=None
    for j,((x,y,*_),bucket) in enumerate(zip(sites,cache)):
        d=np.linalg.norm(pos[:,:2]-(x,y),axis=1)
        take=np.flatnonzero(d<radius*scale.max(1)+.126)
        if not len(take):
            continue
        if index is None:
            index=_array(mesh.loop_triangles,'vertices',3,np.int32)
        for i in take:
            rotation=np.asarray(Euler(tuple(angle[i]),'XYZ').to_matrix())
            p=(verts*scale[i])@rotation.T+pos[i]
            mask=((np.abs(p[:,:2]-(x,y))<.121).all(1))&(p[:,2]>.05)
            triangles=index[mask[index].any(1)]
            if len(triangles):
                bucket.append(p[triangles])
                if motion is not None:
                    curves,tips=motion
                    transform=scale[i,:,None]*rotation.T
                    tips[j].append((triangles,transform,curves))


def _stock_grass(sc,sites,cache,tips=None,start=None):
    masters={ob.get('asset'):ob for ob in sc.objects
             if 'asset' in ob and 'instance_count' not in ob}
    for inst in sc.objects:
        name=inst.get('asset','')
        if ('instance_count' not in inst or inst.hide_render
                or not name.startswith(('lawn_','sod_'))):
            continue
        pos=_array(inst.data.vertices,'co',3)
        rot=_array(inst.data.attributes['rot'].data,'vector',3)
        size=_array(inst.data.attributes['size'].data,'vector',3)
        mesh=masters[name].data
        coords=_array(mesh.vertices,'co',3)
        curves=[]
        if mesh.shape_keys:
            basis=coords.copy()
            paths=channels(mesh.shape_keys)
            for key in list(mesh.shape_keys.key_blocks)[1:]:
                delta=_array(key.data,'co',3)-basis
                phase=paths.get((key.path_from_id('value'),0))
                weight=key.value
                if phase and start is not None:
                    weight=phase.evaluate(start)
                    curves.append((delta,phase,weight))
                coords+=weight*delta
        _near_grass(mesh,coords,pos,rot,size,sites,cache,(curves,tips) if tips else None)


def _rest(obj,touch,grass,tuft,motions,spec):
    """Carry a dry leaf on the supporting live blade as it flexes.

    Use one material point for the entire take. Changing its support on
    every frame would cause a jump whenever another tip passes the rim.
    """
    p,_,face,_=grass.find_nearest(touch)
    index=face
    for triangles,transform,curves in motions:
        if index>=len(triangles):
            index-=len(triangles)
            continue
        if not curves:
            return
        a,b,c=tuft[face]
        u,v=np.linalg.lstsq(np.column_stack((b-a,c-a)),np.asarray(p)-a,rcond=None)[0]
        basis=np.array([1.-u-v,u,v])
        support=[(basis@delta[triangles[index]]@transform,phase,opening)
                 for delta,phase,opening in curves]
        origin=np.array(obj.location)
        first=spec['start']
        for frame in range(first-4,first+spec['count']+5,4):
            obj.location=origin+sum((phase.evaluate(frame)-opening)*delta
                                    for delta,phase,opening in support)
            obj.keyframe_insert('location',frame=frame)
        obj.location=origin
        return


def _fallen(sc,collection,sites,cache,tips,spec):
    """Settle each real ginkgo fan on several blade tips near its centre.

    Probe the underside against the individual blades in both directions.
    This also detects projecting lips and the petiole. Each leaf settles
    once and follows the local motion of its supporting tip thereafter.
    """
    import leaf_lamina
    _stock_grass(sc,sites,cache,tips,spec['start'])
    supports=[]
    for i,((x,y,size,yaw,roll,pitch),bucket) in enumerate(zip(sites,cache)):
        if not bucket:
            continue
        tuft=np.concatenate(bucket)
        grass=_bvh(tuft)
        p=np.unique(tuft.reshape(-1,3).astype('f'),axis=0)
        mesh,v,_,_=leaf_lamina.blade(6544+i*183,size,detail=True,broad=i%2==0)
        # Older, smaller litter is duller than the most recent fall.
        tint=mesh.color_attributes['Pigment']
        rgba=_array(tint.data,'color',4)
        rgba[:,:3]*=((1.057,.964,.817) if i in (0,2)
                     else (.684,.453,.557) if i%2 else (.811,.691,.72))
        tint.data.foreach_set('color',rgba.ravel())
        e=Euler((roll,pitch,yaw))
        vertices=v@np.asarray(e.to_matrix()).T
        fans=_bvh(vertices[_array(mesh.loop_triangles,'vertices',3,np.int32)])
        best=None
        for dx,dy in ((0.,0.),(-.027,.004),(.031,.017),(.013,-.031),(-.024,.033)):
            xy=np.array((x+dx,y+dy))
            local=p[:,:2]-xy
            contact=[]
            for j in np.flatnonzero((np.abs(local)<size*1.38).all(1)):
                u,w=local[j]
                underside=fans.ray_cast((u,w,-.23),(0.,0.,1.),.46)[0]
                if underside is not None:
                    contact.append((u,w,p[j,2]-underside.z,p[j,2]))
            if len(contact)<4:
                continue
            for u,w,z in vertices[::5]:
                tip=grass.ray_cast((u+xy[0],w+xy[1],.6),(0.,0.,-1.),.6)[0]
                if tip is not None:
                    contact.append((u,w,tip.z-z,tip.z))
            a=np.array(contact)
            z=a[:,2].max()
            touching=a[a[:,2]>z-.0047,:2]
            score=np.linalg.norm(np.ptp(touching,axis=0))-.75*np.linalg.norm(touching.mean(0))
            if best is None or score>best[0]:
                u,w,_,h=a[a[:,2].argmax()]
                best=score,xy,z,(u+xy[0],w+xy[1],h)
        if best is None:
            continue
        _,xy,z,touch=best
        # Check every rim vertex at the selected spot. A fraction of a
        # millimetre of contact allows the supporting tips to bend.
        for u,w,h in vertices:
            tip=grass.ray_cast((u+xy[0],w+xy[1],.6),(0.,0.,-1.),.6)[0]
            if tip is not None and tip.z-h>z:
                z,touch=tip.z-h,tip
        obj=bpy.data.objects.new('Quad • resting ginkgo %02d'%i,mesh)
        collection.objects.link(obj)
        obj.rotation_euler=e
        obj.location=(xy[0],xy[1],z-.00072)
        _rest(obj,touch,grass,tuft,tips[i],spec)
        supports.append(round(float(z),4))
    return supports


def _scatter(sc,collection,material,rows,spec,sites):
    total=verts=faces=blades=0
    min_edge=100.
    cache=[[] for _ in sites]
    tips=[[] for _ in sites]
    for k,values in sorted(rows.items()):
        tree=_Shoots(k)
        xyz=np.asarray(tree.v,dtype=np.float32)
        h=np.clip((xyz[:,2]+.0005)/.107,0.,1.)
        gust=xyz.copy()
        gust[:,0]+=.0081*h**1.93
        gust[:,1]+=.0027*h**1.63
        gust[:,2]-=.0023*h**1.87
        radius=max(np.linalg.norm(a[:,:2],axis=1).max() for a in (xyz,gust))
        v=np.asarray(values)
        n=v[:,3:6]
        # Rotate the local z axis onto the surveyed tangent normal.
        yaw=v[:,6]
        nx=n[:,0]*np.cos(yaw)+n[:,1]*np.sin(yaw)
        ny=n[:,1]*np.cos(yaw)-n[:,0]*np.sin(yaw)
        angle=np.column_stack((-np.arcsin(np.clip(ny,-1.,1.)),
                               np.arctan2(nx,n[:,2]),yaw))
        lean=np.sqrt(np.maximum(0.,1.-n[:,2]**2))*xyz[:,2].max()*v[:,8]
        scale=np.minimum(v[:,7],(v[:,9]-.006-lean)/radius)
        ok=scale>.342
        if not ok.any():
            continue
        min_edge=min(min_edge,float((v[:,9]-scale*radius-lean)[ok].min()))
        scale=np.column_stack((scale,scale,v[:,8]))
        name='Quad turf • %02d'%k
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(xyz.tolist(),[],tree.faces)
        mesh.materials.append(material)
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
        pigment=mesh.color_attributes.new(name='Cuticle',type='FLOAT_COLOR',domain='POINT')
        pigment.data.foreach_set('color',np.asarray(tree.colors,dtype=np.float32).ravel())
        mesh.update()
        master=bpy.data.objects.new(name,mesh)
        collection.objects.link(master)
        master.hide_render=True
        master.hide_set(True)
        master.shape_key_add(name='Rooted')
        wind=master.shape_key_add(name='Breeze')
        wind.data.foreach_set('co',gust.ravel())
        start=spec['start']
        for frame in range(start-8,start+spec['count']+10,8):
            wind.value=.51+.309*sin(frame*.086+k*.273)+.148*sin(frame*.181-k*.816)
            wind.keyframe_insert('value',frame=frame)
        if sites:
            phase=channels(mesh.shape_keys)[wind.path_from_id('value'),0]
            opening=phase.evaluate(start)
            _near_grass(mesh,xyz+(gust-xyz)*opening,v[ok,:3],angle[ok],scale[ok],sites,cache,
                        ([(gust-xyz,phase,opening)],tips))
        points=bpy.data.meshes.new(name+' • positions')
        count=int(ok.sum())
        points.vertices.add(count)
        points.vertices.foreach_set('co',np.ascontiguousarray(v[ok,:3],np.float32).ravel())
        for key,data in (('inclination',angle),('mow',scale)):
            attr=points.attributes.new(key,'FLOAT_VECTOR','POINT')
            attr.data.foreach_set('vector',np.ascontiguousarray(data[ok],np.float32).ravel())
        points.update()
        scatter=bpy.data.objects.new(name+' × '+str(count),points)
        collection.objects.link(scatter)
        group=bpy.data.node_groups.new(name,'GeometryNodeTree')
        for side in ('INPUT','OUTPUT'):
            group.interface.new_socket(name='Geometry',in_out=side,socket_type='NodeSocketGeometry')
        def new(t,x,y):
            node=group.nodes.new(t)
            node.location=(x,y)
            return node
        wire=group.links.new
        src=new('NodeGroupInput',-485,285)
        dst=new('NodeGroupOutput',329,195)
        inst=new('GeometryNodeInstanceOnPoints',47,209)
        obj=new('GeometryNodeObjectInfo',-475,48)
        obj.transform_space='ORIGINAL'
        obj.inputs['Object'].default_value=master
        obj.inputs['As Instance'].default_value=True
        wire(src.outputs[0],inst.inputs['Points'])
        wire(obj.outputs['Geometry'],inst.inputs['Instance'])
        for key,port,y in (('inclination','Rotation',-184),('mow','Scale',-364)):
            field=new('GeometryNodeInputNamedAttribute',-238,y)
            field.data_type='FLOAT_VECTOR'
            field.inputs['Name'].default_value=key
            wire(field.outputs['Attribute'],inst.inputs[port])
        wire(inst.outputs['Instances'],dst.inputs[0])
        scatter.modifiers.new(name,'NODES').node_group=group
        total+=count
        verts+=len(tree.v)
        faces+=len(tree.faces)
        blades+=count*len(tree.roots)
    fallen=_fallen(sc,collection,sites,cache,tips,spec) if sites else []
    return dict(instances=total,vertices=verts,faces=faces,shoots=blades,leaf_beds=fallen,
                min_setback_mm=round(min_edge*1000,2))


def add(sc,cam,spec):
    """Add mown turf only to the loaded shot. No change to the source scene.

    Other views may opt in via spec['grass_heritage'] with ground and
    relief object-name prefixes, extra avoid prefixes, reach in metres
    and a deterministic seed. The optional fallen list contains coordinates
    (x, y, blade length, yaw, roll, pitch) in metres and radians. Set it to
    an empty list to omit resting ginkgo leaves. Skip a shot with no turf.
    """
    opts=spec.get('grass_heritage') or {}
    if spec['key'] not in ('K02','K03') and not opts:
        return {}
    t=time.monotonic()
    reach=float(opts.get('reach',37.5 if spec['key']=='K02' else 43.))
    seed=int(opts.get('seed',78133))
    shot=Frusta(sc,cam,spec['start'],spec['count'])
    points,distance,patch=_sites(shot,reach,seed)
    if not len(points):
        return {}
    lo=np.r_[points.min(0)-.946,.0349]
    hi=np.r_[points.max(0)+.946,.413]
    terrain=_terrain(sc,lo,hi,opts)
    if terrain is None:
        print('SWARD-QUAD no meadow polygons',flush=True)
        return {}
    direction=spec.get('wind',(.71,.263,.0))
    rows,stats=_plant(points,distance,patch,terrain,seed,atan2(direction[1],direction[0]))
    if not rows:
        print('SWARD-QUAD no visible turf',flush=True)
        return {}
    collection=bpy.data.collections.new('Film • quadrangle fescue')
    sc.collection.children.link(collection)
    # A sparse fall of five leaves in the shaded corner of the quad.
    # These are inferred placements in the survey coordinate system.
    sites=((-301.532,38.735,.049,-1.176,-.236,.142),
           (-302.68,39.19,.031,.342,-.073,.264),
           (-301.597,39.485,.041,1.918,.088,-.211),
           (-303.435,40.131,.039,-2.891,.227,.144),
           (-304.612,38.843,.047,-.36,-.121,.178))
    sites=opts.get('fallen',sites if spec['key']=='K03' else ())
    stats.update(_scatter(sc,collection,_material(),rows,spec,sites))
    stats['seconds']=round(time.monotonic()-t,3)
    print('SWARD-QUAD',spec['key'],stats,flush=True)
    return stats
