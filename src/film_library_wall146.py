"""K04 only. Attach autumn climbers to the three visible planes of each octagonal tower.
Photo palette and growth habit from libO_01.jpg, openings from the actual old-gallery mesh.
All polygons are assembled in the same portal coordinates as Heritage K04.
"""
from math import sin,cos,pi,sqrt,atan2
from random import Random
import bpy
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

class Sprig:
    def __init__(self):
        self.points=[];self.faces=[];self.shades=[];self.names=[]
    def face(self,verts,shade):
        n=len(self.points)
        self.points.extend(verts)
        self.faces.append(tuple(range(n,n+len(verts))))
        self.shades.append(shade)
    def stem(self,start,end,width,idx,ns=5):
        v=end-start
        if v.length<.0004:return
        a=v.normalized().orthogonal().normalized()*width;b=v.normalized().cross(a)
        now=[cos(j*2*pi/ns)*a+sin(j*2*pi/ns)*b for j in range(ns)]
        for j,q in enumerate(now):
            p=now[j-1]
            self.face((start+p,start+q,end+q,end+p),idx)
    def triple(self,c,axis,across,d,g,rng):
        # Curled tricuspidata blade. Side lobes sit above the midrib.
        a=rng.uniform(-.16,.23);am=rng.uniform(.85,1.2)
        shape=[(-.05,.24),(-.28,.29),(-.38,.11),(-.33,-.07),(-.47,-.237),
               (-.198,-.195),(.0,-.56),(.198,-.195),(.47,-.237),(.33,-.07),(.38,.11),(.28,.29),(.05,.24)]
        q=[c+across*x+axis*(y*am)+d*(.21*abs(x)+a*y-.35*y*y) for x,y in shape]
        for j,p in enumerate(q):self.face((c,q[j-1],p),g)
    def finish(self,group,frame,title):
        me=bpy.data.meshes.new(title)
        me.from_pydata(self.points,[],self.faces)
        me.update()
        for k in self.names:me.materials.append(k)
        me.polygons.foreach_set('material_index',np.array(self.shades,'i4'))
        ob=bpy.data.objects.new(title,me);group.objects.link(ob);ob.matrix_world=frame
        return ob

def leaf_mats():
    tones=('572638','8a3636','ab4334','bf612c','b28c34','8f8934','727331','4c5b2a')
    box=[]
    for i,colour in enumerate(tones):
        mat=bpy.data.materials.new('老馆 • 爬山虎 %02d'%i);mat.use_nodes=True
        rgb=tuple(((int(colour[q:q+2],16)/255+.055)/1.055)**2.4 for q in (0,2,4))+(1.,)
        mat.diffuse_color=rgb
        t=mat.node_tree;bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=rgb;bs.inputs['Roughness'].default_value=.555+.047*sin(i*3)
        bs.inputs['Specular IOR Level'].default_value=.315
        tr=t.nodes.new('ShaderNodeBsdfTranslucent');tr.inputs[0].default_value=rgb
        mix=t.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.21
        out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
        t.links.new(bs.outputs[0],mix.inputs[1]);t.links.new(tr.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],out.inputs['Surface'])
        box.append(mat)
    return box

def add(sc,cam,spec):
    if spec.get('key')!='K04' or sc.get('library146'):return
    detail=sc.objects['Heritage • K04 • relief']
    frame=detail.matrix_world.copy()
    ob=sc.objects['老馆 | 中楼 · 双侧旋梯与卷草栏杆']
    mat=frame.inverted()@ob.matrix_world
    me=ob.data
    tree=BVHTree.FromPolygons([mat@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
    rng=Random(17898);z=Vector((0,0,1))
    q=Sprig();q.names=leaf_mats()+[bpy.data.materials['agedoak'],bpy.data.materials['agedbronze'],bpy.data.materials['iron']]
    count=0;touch=[];pruned=0;rain=0
    for sg in (-1,1):
        for side in (-1,0,1):
            # The two lateral facets and south face all have different exposure to autumn sun.
            angle=-pi*.5+side*pi*.25
            n=Vector((cos(angle),sin(angle),0));r=Vector((-n.y,n.x,0))
            root=Vector((sg*8.796,.302,0))+n*2.977
            def attach(x,h):
                if not (-1.229<x<1.229 and .43<h<12.36):return
                place=root+r*x+z*h
                hit,normal,idx,d=tree.ray_cast(place+n*.57,-n,.643)
                if hit is None or abs(normal.dot(n))<.961:return
                m=me.materials[me.polygons[idx].material_index].name
                if not m.startswith(('oxblood','granite','rosebrick','stone')):return
                if (hit-place).length>.245:return
                return hit
            # Clamp legacy downpipes beside existing masonry, below the cap stones.
            if side==-sg:
                u=-sg*.981
                base=root+r*u+n*.097
                q.stem(base+z*.116,base+z*12.266,.054,9,10)
                q.stem(base+z*12.266,base+z*12.447-n*.104,.062,9,10)
                for j in range(8):
                    c=base+z*(.54+1.594*j)
                    q.stem(c-z*.044,c+z*.046,.067,10,10)
                    q.stem(c-n*.127,c,.027,10,6)
                rain+=1
            # Root each independent runner on the visible skin. Leave many joints exposed.
            for face in (-1,1):
                dominant=face==-sg if not side else face==-side
                length=rng.uniform(5.08,9.49) if dominant else rng.uniform(1.18,4.918)
                crown=rng.uniform(11.6,12.29)
                if side==sg and not dominant:crown-=rng.uniform(1,3.56)
                for shoot in range(2+int(dominant)):
                    phase=rng.uniform(0,6.28)
                    previous=None
                    x0=face*(.847+.123*shoot)
                    for j in range(int(length/.087)):
                        h=crown-.087*j-.193*shoot
                        x=x0+.087*sin(h*2.65+phase)+.032*sin(h*8+phase)
                        hit=attach(x,h)
                        if hit is None:previous=None;continue
                        c=hit+n*(.042+.017*sin(h*4))
                        if previous is not None and (c-previous).length<.154:q.stem(previous,c,.0067,8,4)
                        elif previous is None:q.stem(hit-.004*n,c,.008,8,4)
                        previous=c
                        lobes=.64+.32*sin(1.99*h+phase)+.22*cos(6.13*h)
                        if rng.random()>.75+lobes*.25:continue
                        # Grow up and out along the sills. The BVH test prevents a floating
                        # sheet of leaves over panes or across the gaps between window levels.
                        fan=rng.choice((-1,1))
                        if shoot==0:fan=-face
                        branch=c
                        span=min(14,int(1+lobes*rng.uniform(1.4,7.6)))
                        for k in range(span):
                            a0=x+fan*(.067*k+rng.uniform(-.024,.024))
                            h0=h+.036*sin(k*1.041)+rng.uniform(-.046,.046)+.018*k
                            p=attach(a0,h0)
                            if p is None:pruned+=1;break
                            if side==-sg and abs(a0+sg*.981)<.092:break
                            junction=p+n*(.059+.012*shoot+.018*rng.random())
                            if (junction-branch).length>.21:break
                            q.stem(branch,junction,.00345,8,3);branch=junction
                            touch.append((junction-p).length)
                            hue=3.19+1.88*sin(h*.985+sg*1.77+.84*side)+1.32*cos(2.89*a0+sg*h0*.31)
                            g=min(7,max(0,round(hue+rng.uniform(-1.55,1.55))))
                            scale=rng.uniform(.083,.164)
                            az=rng.uniform(-1.44,1.44);u=z*cos(az)+r*sin(az);v=r*cos(az)-z*sin(az)
                            blade=junction-u*scale*.253+n*rng.uniform(.011,.039)
                            q.triple(blade,u*scale,v*scale,n*scale,g,rng);count+=1
    q.finish(ob.users_collection[0],frame,'K04 · 秋藤与檐沟转角')
    assert count>650 and max(touch)<.11
    print('CLIMBER146',count,'attached',len(touch),'pruned',pruned,'drains',rain,'faces',len(q.faces),flush=True)
    sc['library146']=1

