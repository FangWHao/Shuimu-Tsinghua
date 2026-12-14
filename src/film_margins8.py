"""Notes follow the actual piecewise-linear arc of the paper in the library."""
from pathlib import Path
from math import sin,cos,pi,radians
from film_grasslight import Grass
import random,bpy
from mathutils import Vector

def manuscript(sc):
    note=sc.objects['老馆 · 读书笔记']
    verts=[];faces=[];shades=[];rng=random.Random(1919)
    def point(x,y):
        t=max(.0,min(1.,(abs(x)-.001)/.155))*32.
        j=min(int(t),31);u=t-j
        def high(t):
            v=t/32.
            return .0033+.00452+.0071*max(0.,sin(pi*v))**.8+.005*(1-v)
        # This is the same piecewise top signature as film_inside.notebook, not its smooth limit.
        return x,y,(1-u)*high(j)+u*high(j+1)+.000093
    def pen(path,w,shade=0):
        count=0
        for i,(a,b)in enumerate(zip(path,path[1:])):
            d=Vector(b)-Vector(a);n=max(1,int(d.length/.00123));side=Vector((-d.y,d.x)).normalized()
            for j in range(n+1):
                t=j/n;r=w*rng.uniform(.843,1.113)
                pos=Vector(a)+t*d
                for s in (-1,1):
                    u=pos+s*r*side;verts.append(point(*u))
                if j:
                    a0=len(verts)-4;faces.append((a0,a0+2,a0+3,a0+1));shades.append(shade)
                count+=1
    font=bpy.data.fonts.load('C:/Windows/Fonts/simkai.ttf',check_existing=True)
    cache={}
    def outline(k):
        if k not in cache:
            c=bpy.data.curves.new('Pen font','FONT');c.body=k;c.align_x='LEFT';c.font=font;c.size=1.;c.resolution_u=3;c.fill_mode='FRONT'
            o=bpy.data.objects.new('Pen wire',c);sc.collection.objects.link(o);bpy.context.view_layer.update()
            d=bpy.context.evaluated_depsgraph_get()
            e=o.evaluated_get(d);mesh=e.to_mesh()
            co=[tuple(v.co[:2])for v in mesh.vertices]
            polys=[tuple(p.vertices)for p in mesh.polygons]
            cache[k]=(co,polys);e.to_mesh_clear()
            bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(c)
        return cache[k]
    def text(k,x,y,s,shade=0):
        tilt=rng.uniform(-.014,.014);x0=x
        for ch in k:
            if ch!=' ':
                v,f=outline(ch);a=rng.uniform(-.075,.075);size=s*rng.uniform(.961,1.031)
                rise=y+rng.uniform(.00022,.00093)+tilt*(x-x0)
                idx=len(verts)
                for u,w in v:
                    X=x+size*(cos(a)*u-sin(a)*w);Y=rise+size*(sin(a)*u+cos(a)*w)
                    assert .001<X<.154 and abs(Y)<.102
                    verts.append(point(X,Y))
                for face in f:faces.append(tuple(idx+j for j in face));shades.append(shade)
            x+=s*rng.uniform(.978,1.073)
        return x
    text('读  雷雨',.021,.079,.0085)
    text('第二幕',.1115,.079,.0065,1)
    pen([(.021,.076),(.044,.0754),(.058,.0759)],.000279)
    text('窗  与  旧日的房间',.024,.060,.0065)
    text('周朴园     关窗',.027,.042,.0057)
    text('鲁侍萍     停顿',.027,.0322,.0057)
    pen([(.05,.045),(.061,.045),(.071,.045)],.00018,1)
    pen([(.05,.0354),(.062,.0358),(.069,.0354)],.00016,1)
    text('台词之间的沉默',.0216,.013,.0067)
    text('长短    轻重    节奏',.033,.0033,.0059,1)
    # A faint pencil plan of the room with two blocking positions and a curved walk.
    pen([(.035,-.066),(.034,-.021),(.044,-.020),(.087,-.0205),(.119,-.021),(.1195,-.044),(.119,-.067)],.00029,1)
    pen([(.054,-.019),(.079,-.0195)],.00032,1)
    pen([(.062,-.045),(.082,-.045),(.082,-.058),(.062,-.0577),(.062,-.045)],.00018,1)
    for x,y in ((.096,-.049),(.055,-.034)):
        pen([(x+.0027*cos(a*.1*pi),y+.0027*sin(a*.1*pi))for a in range(21)],.00026)
    pen([(.092,-.048),(.089,-.041),(.079,-.035),(.065,-.034),(.060,-.035)],.000215)
    pen([(.064,-.036),(.060,-.035),(.063,-.033)],.00021)
    text('雷声',.086,-.081,.0068)
    # A few narrow graphite strokes on the opposite page, away from the fountain pen.
    for i in range(4):
        y=.079-i*.00931
        for j in range(rng.randrange(8,14)):
            x=-.131+j*.0068
            for s in range(3):
                pen([(x+rng.uniform(.0005,.005),y+rng.uniform(.001,.0054))for c in range(4)],.000135,1)
    m=bpy.data.meshes.new('老馆 · 阅读札记');m.from_pydata(verts,[],faces)
    for hue in [(.023,.038,.061),(.132,.127,.12)]:
        mat=bpy.data.materials.new('纸上 · 墨与石墨');mat.use_nodes=True
        cl=mat.node_tree.nodes.get('Principled BSDF')
        cl.inputs['Base Color'].default_value=(*hue,1);cl.inputs['Roughness'].default_value=.718
        m.materials.append(mat)
    for f,s in zip(m.polygons,shades):f.material_index=s
    m.update();ob=bpy.data.objects.new('《雷雨》· 阅读札记和舞台草图',m);sc.collection.objects.link(ob)
    ob.matrix_world=note.matrix_world.copy()
    return len(verts)

class Study(Grass):
    def finish8(self):
        m,b,n,v=self.math,self.band,self.noise,self.vec
        cast=self.upstream(self.bs,'Base Color');rough=self.upstream(self.bs,'Roughness')
        if self.k in ('gold','agedbronze','bronze'):
            # Variation in handling of the pull switch, lamp foot, pen rings and brass display cradle.
            grain=n(v('MULTIPLY',self.p,(53.,53.,288.)),1.,2.5,'Fine turning',.28)
            oxide=n(self.p,16.,4.,'Tarnish patina',.19)
            self.C(self.bs,'Base Color',self.mult(cast,b(oxide,.227,.698,.612,1.127),.73))
            self.C(self.bs,'Roughness',b(m('MULTIPLY',rough,b(grain,.18,.707,.82,1.407)),0.,1.,.085,1.))
        elif self.k in ('paper','oat','cream'):
            grain=n(v('MULTIPLY',self.p,(218.,363.,172.)),1.,2.,'Paper fibres')
            self.C(self.bs,'Base Color',self.mult(cast,b(grain,.2,.85,.804,1.075),.445))
            self.C(self.bs,'Roughness',b(grain,.18,.85,.647,.821))
        else:
            grain=n(v('MULTIPLY',self.p,(3.7,167.,11.)),1.,3.6,'Long use',.145)
            smudge=n(self.p,15.9,3.,'Touch polish')
            self.C(self.bs,'Roughness',m('MULTIPLY',rough,b(grain,.23,.724,.771,1.146)))
            self.C(self.bs,'Coat Roughness',b(smudge,.235,.678,.117,.365))
        bump=self.N('Bump',0,0,'Undercoat');self.C(bump,'Height',grain);self.C(bump,'Distance',.00028);self.C(bump,'Strength',.31)
        if self.bs.inputs['Normal'].is_linked:self.C(bump,'Normal',self.upstream(self.bs,'Normal'))
        self.C(self.bs,'Normal',bump.outputs[0]);self.arrange()

def add(sc,cam,spec):
    count=manuscript(sc)
    n=0
    for k in ('gold','agedbronze','bronze','paper','oat','cream','wood','agedoak','oak','paint_4c9636','paint_7eb447'):
        mat=bpy.data.materials.get(k)
        if not mat or not mat.node_tree or not mat.users:continue
        if any(node.type=='BSDF_PRINCIPLED'for node in mat.node_tree.nodes):Study(mat).finish8();n+=1
    print('LIBRARY8',count,n,flush=True)
