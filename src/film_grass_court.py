"""Low, shaded lawns outside Gongzi Hall. Blades and soft weeds are rooted in the actual court meshes."""
import bpy, math, numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def ground(spec):
    d=(ROOT/spec['blend']).with_suffix('')
    meta=json.loads((d/'assembly.json').read_text(encoding='utf8'))
    yes={'grass','meadow','shadegrass'}
    v=[];tri=[];grow=[]
    with (ROOT/'assets/film/lawn.bin').open('rb')as src:
        for obj in meta['objects']:
            if obj['attrs'].get('asset'):continue
            low=np.array(obj['min'])+obj['org'];hi=np.array(obj['max'])+obj['org']
            if low[2]>.76 or hi[2]<0 or low[1]>67 or hi[1]<53 or low[0]>-425 or hi[0]<-455:continue
            nv,nl,nf=obj['verts'],obj['loops'],obj['faces']
            src.seek(obj['byte'])
            pts=np.fromfile(src,'<f4',nv*3).reshape(-1,3)+np.array(obj['org'])
            idx=np.fromfile(src,'<i4',nl)
            n=np.fromfile(src,'u1',nf)
            ids=np.fromfile(src,'<u2',nf)
            i=np.cumsum(n,dtype='i')-n
            a=np.minimum.reduceat(pts[idx],i,axis=0)
            b=np.maximum.reduceat(pts[idx],i,axis=0)
            fits=(a[:,2]<.73)&(b[:,2]>.0)&(a[:,1]<67.)&(b[:,1]>53.)&(a[:,0]<-425.)&(b[:,0]>-455.)
            for j in np.flatnonzero(fits):
                p=pts[idx[i[j]:i[j]+n[j]]];first=len(v)
                v.extend(p.tolist())
                for u in range(1,len(p)-1):
                    tri.append((first,first+u,first+u+1));grow.append(meta['materials'][ids[j]]in yes)
    bvh=BVHTree.FromPolygons(v,tri,all_triangles=True)
    def cast(x,y):
        hit,normal,fid,dist=bvh.ray_cast((x,y,.731),(0.,0.,-1.),.752)
        return hit.z if hit and grow[fid] and normal.z>.825 else -1.
    return cast
def material():
    m=bpy.data.materials.new('工字厅 · 林下冷季草 / 裂叶与枯尖');m.use_nodes=True
    ns=m.node_tree.nodes;ns.clear();L=m.node_tree.links.new
    def node(k,x,y):
        n=ns.new('ShaderNode'+k);n.location=(x,y);return n
    col=node('VertexColor',-520,40);col.layer_name='chlorophyll'
    p=node('BsdfPrincipled',-230,170);tr=node('BsdfTranslucent',-219,-480)
    p.inputs['Roughness'].default_value=.64;p.inputs['Specular IOR Level'].default_value=.14;p.inputs['Sheen Weight'].default_value=.036
    L(col.outputs[0],p.inputs['Base Color']);L(col.outputs[0],tr.inputs[0])
    mix=node('MixShader',100,70);mix.inputs[0].default_value=.207;L(p.outputs[0],mix.inputs[1]);L(tr.outputs[0],mix.inputs[2])
    out=node('OutputMaterial',360,80);L(mix.outputs[0],out.inputs[0]);return m
def add(sc,cam,spec):
    if spec['key']!='K06':return
    cast=ground(spec);r=np.random.default_rng(40919)
    points=[]
    for x,y in zip(r.uniform(-450.3,-426.35,52500),r.uniform(53.44,66.31,52500)):
        if abs(x-(-441.45+.294*(y-53)))>1.07*(y-53)+4.35:continue
        z=cast(x,y)
        if z<0:continue
        around=[cast(x+dx,y+dy)for dx,dy in [(.053,0),(-.053,0),(0,.053),(0,-.053)]]
        if any(abs(h-z)>.026 for h in around):continue
        shade=math.sin(.7*x+.3*y)*.39+math.sin(2.25*y-1.12*x)*.25+math.sin(x*5.44+y*7.12)*.201+math.cos(y*9.12-x*4.91)*.139
        if r.random()<.119-.145*shade:continue
        points.append([x,y,z,shade])
    print('COURT FLOOR',len(points),flush=True)
    assert 130<len(points)<42000
    n0=len(points);n=n0*9
    x,y,z,g=np.repeat(np.array(points),9,axis=0).T
    u=r.random(n);a=r.uniform(0,2*math.pi,n);flag=(u<.046);gold=(u>.905)
    rad=.046*np.sqrt(r.random(n));x+=np.cos(a)*rad;y+=np.sin(a)*rad
    h=np.repeat(r.uniform(.035,.079,n0),9)*r.uniform(.62,1.231,n)*(1.+.322*g)
    h*=np.where(gold,.82,1.);h*=np.where(flag,.885,1.)
    # Three bends for the swept tips, a low central fold and wider plantain leaves.
    phi=a+r.uniform(-.48,.48,n)
    vx=np.cos(phi);vy=np.sin(phi);theta=phi+r.normal(0,.48,n)
    w=r.uniform(.00163,.00317,n)*np.where(flag,2.31,1.)
    lean=h*r.uniform(.21,1.1,n)
    pale=np.clip(.43-.492*g+np.repeat(r.normal(.0,.138,n0),9)+r.normal(.0,.11,n),.01,1.)
    base=np.array([.038,.079,.018])+(np.array([.203,.211,.056])-np.array([.038,.079,.018]))*pale[:,None]
    base[gold]=[.242,.168,.06];base[flag]=[.061,.154,.029]
    base*=r.uniform(.7,1.25,n)[:,None]
    col=[];pos=[]
    for pct,taper,lit in [(0,.782,.35),(.425,1.,.845),(.797,.556,1.074),(1.,.078,1.234)]:
        slope=pct**1.742
        ww=w*(np.where(flag,1.45 if pct==.797 else .44 if not pct else 1.,1.)*taper)
        tx=x+slope*(vx*lean+.0094);ty=y+slope*(vy*lean-.0037)
        tz=z-.0037+h*(1.197*pct-.246*slope**2)
        shade=base*lit
        if pct==1.:
            shade=shade.copy()
            dry=(pale>.69)&~flag
            shade[dry]=shade[dry]*.58+np.array([.149,.112,.044])
        for side in (-1.,1.):
            pos.append(np.stack([tx-np.sin(theta)*ww*side,ty+np.cos(theta)*ww*side,tz+side*w*.29],1))
            col.append(np.column_stack((shade,np.ones(n))))
    xyz=np.ascontiguousarray(np.stack(pos,1).reshape(-1,3),'f')
    colors=np.ascontiguousarray(np.stack(col,1).reshape(-1,4),'f')
    faces=(np.arange(n,dtype='i')[:,None,None]*8+np.array([[0,1,3,2],[2,3,5,4],[4,5,7,6]],dtype='i')).reshape(-1,4)
    me=bpy.data.meshes.new('工字厅草坪 • 三段弯曲')
    me.vertices.add(len(xyz));me.vertices.foreach_set('co',xyz.ravel())
    me.loops.add(faces.size);me.loops.foreach_set('vertex_index',faces.ravel())
    me.polygons.add(len(faces));me.polygons.foreach_set('loop_start',np.arange(0,faces.size,4,dtype='i'))
    me.update(calc_edges=True)
    attr=me.color_attributes.new(name='chlorophyll',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',colors.ravel());me.materials.append(material())
    ob=bpy.data.objects.new('工字厅 · 阶前秋草',me);sc.collection.objects.link(ob)
    ob['blades']=n;ob['rosettes']=int(flag.sum());ob['dry']=int(gold.sum())
    # Gentle differential tip motion. Roots do not slide with the camera.
    ob.shape_key_add(name='扎根')
    z0=xyz.reshape(-1,8,3)[:,:1,2];amp=np.clip((xyz.reshape(-1,8,3)[:,:,2]-z0)/.08,0,1.4)**1.67
    for j in (0,1):
        key=ob.shape_key_add(name=('庭风','回风')[j])
        v=xyz.copy().reshape(-1,8,3)
        phase=x*(1.67+j*.81)+y*(-1.126+j*2.474)
        bend=amp*(np.sin(phase)*.00481)[:,None];v[:,:,0]+=bend;v[:,:,1]+=bend*.56
        key.data.foreach_set('co',v.ravel());key.slider_min=-1.
        for frame in range(0,145,6):
            key.value=.58*math.sin(frame*(.069+.022*j)+j*.655)+.22*math.sin(frame*.124)
            key.keyframe_insert('value',frame=frame+spec['start'])
    print('COURT BLADES',n,len(faces),int(flag.sum()),int(gold.sum()),flush=True)
