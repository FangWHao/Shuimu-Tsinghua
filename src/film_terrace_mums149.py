"""K06. Replace the six bulbs on each of the uncut stems with curled ray florets."""
from mathutils import Vector
from math import pi,cos,sin
from random import Random
import bpy,bmesh
from palette import rgb

def paint(name,hex1,hex2):
    mat=bpy.data.materials.new('庭菊 · '+name)
    mat.use_nodes=True;tree=mat.node_tree
    ns,L=tree.nodes,tree.links.new
    bs=next(n for n in ns if n.type=='BSDF_PRINCIPLED')
    out=next(n for n in ns if n.type=='OUTPUT_MATERIAL')
    ob=ns.new('ShaderNodeObjectInfo');ob.location=(-772,254)
    fade=ns.new('ShaderNodeMixRGB');fade.location=(-511,307)
    fade.inputs[1].default_value=rgb(hex1);fade.inputs[2].default_value=rgb(hex2)
    L(ob.outputs['Random'],fade.inputs[0])
    leaf=ns.new('ShaderNodeBsdfTranslucent');leaf.location=(-124,-83)
    L(fade.outputs[0],leaf.inputs[0]);L(fade.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value=.579
    bs.inputs['Specular IOR Level'].default_value=.228
    bs.inputs['Sheen Weight'].default_value=.128
    fade2=ns.new('ShaderNodeMixShader');fade2.location=(265,137)
    fade2.inputs[0].default_value=.242
    L(bs.outputs[0],fade2.inputs[1]);L(leaf.outputs[0],fade2.inputs[2])
    L(fade2.outputs[0],out.inputs[0])
    return mat

def add(sc,cam,spec):
    if spec.get('key')!='K06' or sc.get('Terrace149'):return
    asset=next(o for o in bpy.data.objects if o.type=='MESH' and o.get('asset')=='qing_box' and len(o.data.polygons))
    assert asset.data.shape_keys is None
    me=asset.data.copy()
    bm=bmesh.new();bm.from_mesh(me)
    mat=[m.name for m in me.materials]
    ids={i for i,n in enumerate(mat) if n.split('.')[0] in ('fol_ac2820','fol_dd9833','fol_dca454','fol_bd5d2e')}
    pol=mat.index('pollen')
    allfaces=[f for f in bm.faces if f.material_index in ids]
    # Find the corolla centre from the retained receptacle mesh. Keep all
    # original stem vertices and all the hand-drawn leaves and inflorescences.
    v={v for f in bm.faces if f.material_index==pol for v in f.verts}
    heads=[]
    while v:
        a=v.pop();group={a};queue=[a]
        while queue:
            u=queue.pop()
            for e in u.link_edges:
                b=e.other_vert(u)
                if b in v:group.add(b);v.remove(b);queue.append(b)
        pts=sorted(group,key=lambda x:x.index)
        heads.append(sum((v0.co for v0 in pts),Vector((0.,0.,0.)))/len(pts))
    heads.sort(key=lambda p:tuple(p))
    assert len(heads)==56 and allfaces
    oldverts={v for f in allfaces for v in f.verts}
    assert all(all(f.material_index in ids for f in v.link_faces) for v in oldverts)
    bmesh.ops.delete(bm,geom=list(oldverts),context='VERTS')
    offset=len(me.materials)
    for p in [('胭脂','b3382a','872d29'),('绛色','ce5133','ba3024'),('秋杏','dc8129','c65d1d'),
              ('初霜','eda939','d08a3c'),('黄玉','ffce62','edac37'),('米白','eddbb0','fff0ce')]:
        me.materials.append(paint(*p))
    rng=Random(89314)
    axis=Vector((0,0,1))
    def face(a,i):
        f=bm.faces.new(a);f.material_index=offset+i;f.smooth=True
    count=0
    for pivot in heads:
        k=rng.choice((0,1,2,2,3,3,3,4,4,4,5))
        n=Vector((pivot.x+rng.uniform(-.388,.388),pivot.y+rng.uniform(-.377,.297),rng.uniform(.748,1.3))).normalized()
        u=n.orthogonal().normalized()
        v=n.cross(u)
        r=rng.uniform(.704,1.08)
        for row,(rays,radius,h,width) in enumerate(((15,.056,-.008,.0108),(11,.044,.008,.0111),(8,.035,.021,.0095))):
            for i in range(rays):
                a=2*pi*(i+rng.uniform(-.126,.129))/rays+row*2.4
                forward=u*cos(a)+v*sin(a)
                side=n.cross(forward)
                length=radius*r*rng.uniform(.842,1.134)
                high=h*r+rng.uniform(-.005,.006)
                w=width*r*rng.uniform(.815,1.041)
                tilt=rng.uniform(-.244,.208)
                shade=k if rng.random()>.27 else max(0,min(k+rng.choice((-1,1)),5))
                prev=None
                for t,b in ((0,.27),(.381,.78),(.823,1.),(1.,.73)):
                    tri=[]
                    for j in (-1.,0.,1.):
                        # Natural edge curl, a cupped tip and fine twist.
                        z=-.008*(1.-t)+high*t+.006*sin(t*3.68)+j*j*w*b*.304+j*w*b*t*tilt
                        pt=pivot+n*z+side*(w*b*j+tilt*w*t*t)+forward*(length*t-j*j*w*.24*t+.005)
                        tri.append(bm.verts.new(pt))
                    if prev is not None:
                        for b0 in (0,1):face((prev[b0],tri[b0],tri[b0+1],prev[b0+1]),shade)
                    prev=tri
                count+=1
    bm.normal_update()
    bm.to_mesh(me);bm.free();me.update()
    asset.data=me
    sc['Terrace149']=1
    print('MUM149',len(heads),'flower heads',count,'florets',len(me.polygons),'faces',flush=True)

