"""Rebuild the marble sundial as freestanding stonework on the existing lawn apron.
The four relief fields come from dial_carve.py, with hand-drawn inscription splines.
Profile dimensions estimated from frontal, three-quarter and low-angle photographs.
"""
import bpy, numpy as np
from pathlib import Path
from math import pi,cos,sin,radians
from mathutils import Vector,Matrix
from mathutils.noise import noise
from functools import lru_cache
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
UNIT=.00237
TOP=1.817
FOOT=TOP-440*UNIT
def stone(name,chip,depth=1.,streak=False):
    mat=bpy.data.materials.new('庚申 · '+name);mat.use_nodes=True
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    def node(kind,**kw):
        n=nodes.new('ShaderNode'+kind)
        for k,v in kw.items():setattr(n,k,v)
        return n
    def setv(n,i,v):
        if hasattr(v,'node'):link(v,n.inputs[i])
        else:n.inputs[i].default_value=v
        return n
    def math(op,a,b):
        n=node('Math',operation=op);setv(n,0,a);setv(n,1,b);return n.outputs[0]
    def blend(f,a,b,op='MIX'):
        n=node('MixRGB',blend_type=op)
        for i,v in enumerate([f,a,b]):setv(n,i,v)
        return n.outputs[0]
    def col(r):return tuple(r)+(1.,)
    def tint(v):return col([x*v for x in chip])
    coord=node('TexCoord').outputs['Object']
    def field(s,d,stretch=None):
        c=coord
        if stretch:
            q=node('VectorMath',operation='MULTIPLY');setv(q,0,c);setv(q,1,stretch);c=q.outputs[0]
        n=node('TexNoise');setv(n,0,c);setv(n,'Scale',s);setv(n,'Detail',d);setv(n,'Roughness',.68);return n.outputs[0]
    def remap(x,a,b):
        n=node('MapRange');setv(n,0,x);setv(n,1,a);setv(n,2,b);n.clamp=True;return n.outputs[0]
    def attribute(n):
        t=node('Attribute',attribute_name=n);return t.outputs['Fac']
    def tex(file):
        n=node('TexImage',projection='BOX',projection_blend=.235)
        n.image=bpy.data.images.load(str(ROOT/'assets/pbr'/file),check_existing=True)
        setv(n,'Vector',coord)
        return n.outputs['Color']
    grain=field(302,2.4);pore=field(116,3.2)
    band=field(3.72,5,(1.05,1,.59))
    efflorescence=tex('marble_rock_01_albedo.jpg')
    erosion=tex('concrete_wall_004_albedo.jpg')
    n=field(44 if streak else 19,3.2,(1,1,.075 if streak else .348))
    br=blend(remap(band,.29,.697),tint(.695),tint(1.21))
    br=blend(.37*depth,br,efflorescence,'MULTIPLY')
    br=blend(.22*depth,br,erosion,'MULTIPLY')
    br=blend(math('MULTIPLY',remap(n,.47,.749),(.38 if streak else .23)*depth),br,col((.102,.085,.062)))
    br=blend(math('MULTIPLY',remap(pore,.575,.782),.43*depth),br,col((.119,.095,.071)))
    br=blend(math('MULTIPLY',remap(grain,.54,.776),.2),br,col((.74,.72,.687)))
    attr=attribute('recess');gold=attribute('leaf')
    br=blend(attr,br,col((.065,.051,.039)))
    gil=blend(remap(pore,.25,.74),col((.26,.132,.031)),col((.857,.525,.119)))
    br=blend(gold,br,gil)
    rough=math('ADD',.41,math('MULTIPLY',.45,pore))
    nm=node('Bump');setv(nm,'Height',blend(.386,grain,erosion));setv(nm,'Strength',.52);setv(nm,'Distance',.0024*depth)
    fs=node('Bump');setv(fs,'Height',blend(.56,pore,efflorescence));setv(fs,'Strength',.44);setv(fs,'Distance',.0056*depth)
    setv(fs,'Normal',nm.outputs[0])
    b=nodes.get('Principled BSDF')
    setv(b,'Base Color',br);setv(b,'Normal',fs.outputs[0]);setv(b,'Metallic',math('MULTIPLY',gold,.83));setv(b,'Roughness',math('SUBTRACT',rough,math('MULTIPLY',gold,.217)))
    setv(b,'Subsurface Weight',.026);setv(b,'Subsurface Radius',(.006,.004,.003))
    setv(b,'Subsurface Scale',.58)
    for j,u in enumerate(nodes):
        if u!=b and u.type!='OUTPUT_MATERIAL':u.location=(-2200+(j//10)*215,740-(j%10)*315)
    return mat
def metal(name,c,r,m):
    mat=bpy.data.materials.new('庚申 · '+name);mat.use_nodes=True
    n=mat.node_tree.nodes.get("Principled BSDF");n.inputs['Base Color'].default_value=(*c,1)
    n.inputs['Metallic'].default_value=m;n.inputs['Roughness'].default_value=r
    return mat
def sculpture(sc,origin):
    coll=bpy.data.collections.new('1920 · 日晷 | 行勝於言')
    sc.collection.children.link(coll)
    master=bpy.data.objects.new('庚申級 · 草坪南端',None);master.location=origin;master.location.z=.098
    master.rotation_euler.z=radians(4.1);coll.objects.link(master);master.empty_display_size=.21
    main=stone('石灰华与残金',(.55,.504,.429),1.035)
    top=stone('承盘石 · 滴痕',(.515,.47,.394),1.117,True)
    drum=stone('晷面 · 浅云石',(.57,.535,.474),1.06)
    plinth=stone('须弥座 · 洗磨',(.495,.466,.422),.88)
    lower=stone('座脚 · 砂眼',(.364,.342,.312),1.08)
    oxide=metal('晷针 · 铁锈',(.125,.055,.018),.57,.32)
    needle=metal('晷针 · 旧铁',(.083,.071,.063),.345,.77)
    channel=metal('石刻阴线',(.162,.131,.10),.76,0)
    seam=metal('灰口',(.102,.092,.07),.82,0)
    def make(name,verts,faces,mat,smooth=True,attrs=()):
        me=bpy.data.meshes.new(name);obj=bpy.data.objects.new(name,me)
        coll.objects.link(obj);obj.parent=master
        if isinstance(verts,np.ndarray):
            v=np.ascontiguousarray(verts.reshape(-1,3),dtype=np.float32)
            f=np.ascontiguousarray(faces.reshape(-1,4),dtype=np.int32)
            me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel())
            me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel())
            me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype='i'))
            me.polygons.foreach_set('use_smooth',np.full(len(f),True,dtype=bool))
            me.update(calc_edges=True)
        else:
            me.from_pydata(verts,[],faces,shade_flat=not smooth)
            me.update()
        me.materials.append(mat)
        for key,data in attrs:
            att=me.attributes.new(key,'FLOAT','POINT')
            att.data.foreach_set('value',np.ascontiguousarray(data,dtype=np.float32).ravel())
        return obj
    def panel(name,xyz,j,attrs=()):
        nr,nc=xyz.shape[:2];ii=np.arange(nr*nc,dtype='i').reshape(nr,nc)[:-1,:-1]
        f=np.stack((ii,ii+nc,ii+nc+1,ii+1),axis=-1)
        obj=make(name,xyz,f,main,attrs=attrs);obj.rotation_euler.z=j*pi/2
        return obj
    # Keep relief heights in real metres, with a softly eroded shoulder radius at each corner.
    for j,side in enumerate(['行勝於言','CLASS 1920','FACTA NON VERBA','庚申級立']):
        file=ROOT/'assets/dial'/f'side{j}.npz'
        data=np.load(file);w,r,h,g,d=(data[k]for k in ['w','r','h','g','d']);n=len(w)
        w=w[:,None];r=r[:,None];z=np.linspace(TOP,FOOT,n)[:,None]
        x=(w-r)*np.linspace(-1.,1.,n)
        xyz=np.stack(np.broadcast_arrays(x*UNIT,-(w+h)*UNIT,z),axis=-1)
        ob=panel('浮雕 · '+side,xyz,j,[('recess',d),('leaf',g)])
        ob['height_source']=sha256(file.read_bytes()).hexdigest()
        a=np.linspace(0,pi/2,36)[None,:];t=np.linspace(1.,0,n)[:,None]
        edge=np.sin(a*2)**2
        wear=(.9*np.sin(87*t+5*a)+.46*np.sin(291*t-17*a)+.29*np.sin(807*t+13*a))*edge
        groove=np.exp(-((a-.44)/.16)**2)+np.exp(-((a-1.131)/.163)**2)
        rt=r+wear+(3.55*groove+3*np.cos(a*2)**2)*edge
        xyz=np.stack(np.broadcast_arrays((w-r+rt*np.sin(a))*UNIT,(-w+r-rt*np.cos(a))*UNIT,z),axis=-1)
        panel('海棠转角 · '+side,xyz,j,[('recess',.12+wear*.036+.08*groove)])
    def rows(name,rings,mat,sm=True,caps=True):
        n=len(rings[0]);v=[tuple(u) for ring in rings for u in ring]
        assert len(v)==n*len(rings)
        f=[(i+j,i+(j+1)%n,i+(j+1)%n+n,i+j+n) for i in range(0,len(v)-n,n)for j in range(n)]
        if caps:f.extend([tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))])
        ob=make(name,v,f,mat,sm)
        if caps and sm:
            for p in ob.data.polygons[-2:]:p.use_smooth=False
        return ob
    def square(name,profile,mat,curve=.044):
        rings=[]
        for z,w in profile:
            r=min(curve,w*.28);ring=[]
            for j in range(4):
                theta=j*pi/2
                for a in np.linspace(0,pi/2,12):
                    x=w-r+r*sin(a);y=-w+r-r*cos(a)
                    ring.append((x*cos(theta)-y*sin(theta),x*sin(theta)+y*cos(theta),z))
            rings.append(ring)
        return rows(name,rings,mat)
    def rot(name,ax,o,prof,mat,n=64):
        axis=Vector(ax).normalized()
        u=axis.orthogonal().normalized();v=axis.cross(u)
        points=[cos(2*pi*j/n)*u+sin(2*pi*j/n)*v for j in range(n)]
        return rows(name,[[Vector(o)+axis*z+x*r for x in points]for z,r in prof],mat)
    def tube(name,path,r,mat):
        pts=list(map(Vector,path));n=10;circs=[];last=None
        for j,pt in enumerate(pts):
            t=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
            u=t.orthogonal().normalized() if not last else (last-t*last.dot(t)).normalized()
            v=t.cross(u);last=u
            size=r if type(r) in (float,int)else r[j]
            circs.append([pt+(cos(2*pi*i/n)*u+sin(2*pi*i/n)*v)*size for i in range(n)])
        return rows(name,circs,mat)
    # Lower die, coved waist, staggered lotus wreaths. The shoe intercepts the paving bedding.
    square('压地石',[(-.051,.766),(.006,.766),(.016,.761),(.024,.749),(.025,.730),(.043,.729),(.048,.721)],lower,.021)
    square('下枋',[ (.044,.715),(.055,.717),(.123,.717),(.132,.709),(.139,.691),(.146,.687),(.154,.682),(.168,.669),(.188,.647),(.207,.638),(.215,.635)],plinth,.026)
    square('束腰',[ (.207,.637),(.215,.637),(.22,.629),(.221,.617),(.231,.614),(.256,.606),(.314,.603),(.35,.608),(.357,.62),(.365,.627),(.376,.644),(.403,.666),(.428,.673),(.44,.676)],lower,.024)
    square('上枋',[(.436,.677),(.446,.681),(.449,.697),(.455,.7),(.526,.7),(.534,.697),(.542,.686),(.544,.679)],plinth,.024)
    square('座脚 · 嵌线',[(.544,.587),(.553,.586)],seam,.056)
    square('座脚 · 斜收八角',[(.55,.571),(.562,.579),(.571,.581),(.669,.581),(.682,.579),(.716,.535),(.75,.502),(.77,.487),(.778,.482)],main,.089)
    # Blunt lotus petals in shallow relief on each face. Fluted creases are sculpted in the successive rings.
    for row in range(2):
        acc=[];faces=[];base=.146 if not row else .362
        for j in range(4):
            R=Matrix.Rotation(j*pi/2,3,'Z')
            for i in range(15):
                shift=(i-7)*.085
                start=len(acc)
                for b in range(11):
                    t=b/10
                    z=base+t*.069
                    dd=np.interp(t,[0,.18,.45,.8,1],[.684,.673,.654,.639,.632] if not row else [.62,.637,.659,.666,.673])
                    shape=t if not row else 1-t
                    for a in range(21):
                        x=a/10-1
                        w=(.04-.012*shape**3)*(.23+.77*sin(pi*shape)**.24)
                        lobe=(.014-.004*cos(x*2*pi))*sin(pi*t)**.64*np.clip(1-x*x,0,1)**.4
                        p=R@Vector((shift+x*w,-dd+.0035-lobe,z+.004*(1-x**2)*sin(pi*t)))
                        acc.append(tuple(p))
                        if a and b:
                            q=len(acc)-1;faces.append((q-22,q-21,q,q-1))
        make(('覆莲','仰莲')[row],acc,faces,plinth)
    square('座顶灰缝',[(TOP-.012,.264),(TOP+.01,.254)],seam,.021)
    square('晷托 · 水垂石板',[(TOP+.003,.254),(TOP+.008,.261),(TOP+.013,.264),(TOP+.103,.264),(TOP+.111,.26),(TOP+.115,.253)],top,.009)
    z=TOP+.114
    # A bored equatorial dial. The meridian is independent of the plinth's 4.1 degree alignment.
    beta=radians(40.0)
    M=Matrix.Rotation(radians(-4.1),3,'Z')
    axis=M@Vector((0,cos(beta),sin(beta)))
    U=M@Vector((1,0,0));V=M@Vector((0,-sin(beta),cos(beta)));O=Vector((0,-.010,2.205))
    def annular(name,ax,profile,mat,n):
        u=U;v=ax.cross(u)
        ring=[cos(2*pi*j/n)*u+sin(2*pi*j/n)*v for j in range(n)]
        out=rows(name,[[O+ax*s+r*p for p in ring]for s,r in profile+[profile[0]]],mat,True,False)
        return out
    # Radial/axial section from the front bore to the dressed rim, back through the sleeve.
    edge=[(-.034,.211),(-.033,.215),(-.030,.2195),(-.025,.223),(-.016,.225),
          (.016,.225),(.024,.223),(.03,.219),(.033,.214),(.034,.211)]
    annular('南面 · 素石晷盘',axis,[(-.031,.0155),(-.034,.017)]+edge+[(.034,.017),(.031,.0155)],drum,256)
    for side in (-1,1):
        ax=axis*side
        annular('针孔 · 锈圈',ax,[(.034,.015),(.034,.029),(.0347,.0285),(.0356,.0147)],oxide,80)
        annular('压圈',ax,[(.0001,.00715),(.0001,.0146),(.035,.0146),(.038,.015),
                           (.043,.0139),(.046,.0112),(.046,.00715)],needle,72)
    rot('晷针 · 极轴',axis,O,[(-.209,.00084),(-.188,.0039),(-.094,.0050),(-.04,.006),(.044,.006),(.216,.004),(.225,.00095)],needle,36)
    for j in range(48):
        a=j*pi/24;u=U*cos(a)+V*sin(a)
        tube('盘背 · 时辰',[O+axis*.034+u*v for v in ((.157 if not j%4 else .18),.203)],.0012 if j%4==0 else .00082,channel)
    # A limestone saddle that follows the underside of the rim. Its front flank
    # leans back under the disc, leaving open space below the full gnomon.
    baseZ=TOP+.115
    def basePoint(x,a,b):
        return U*x+M@Vector((0,a,b))
    def arch(x,t,r):
        return O+U*x-V*(r*r-x*x)**.5+axis*t
    def face(x,t):
        shoulder=arch(x,-.025,.223)
        foot=basePoint(x,-.113+.035*(x/.158)**2,baseZ)
        c1=foot+M@Vector((0,.093,.025))
        c2=shoulder+M@Vector((0,-.054,-.039))
        q=1-t
        return q**3*foot+3*q*q*t*c1+3*q*t*t*c2+t**3*shoulder
    loop=[]
    for x in np.linspace(-.159,.159,165):
        x=float(x)
        edgeback=arch(x,.024,.223)
        backfoot=basePoint(x,.221-.013*(x/.159)**2,baseZ)
        arc=[face(x,0.),backfoot,backfoot+M@Vector((0,-.005,.009)),
             edgeback+M@Vector((0,.016,-.042)),edgeback+M@Vector((0,.004,-.016))]
        arc.extend(arch(x,t,r)for t,r in reversed(edge[3:7]))
        arc.extend(face(x,float(t))for t in np.linspace(.96,.04,24))
        loop.append(arc)
    rows('承盘 · 随弧凿石莲台',loop,main)
    # Incised petals lie on the curved face of the saddle and the stone immediately above it.
    for j in (-2,-1,0,1,2):
        for k in (.76,1.):
            path=[]
            for a in np.linspace(0,2*pi,60):
                x=j*.052+sin(a)*.027*k
                t=.104+(.412-.043*abs(j))*(1-cos(a))*k-.049*abs(sin(a))
                path.append(face(x,t))
            tube('莲台 · 仰莲阴线',path,.00128,channel)
        # Two converging arcs form an open, pointed lotus petal. The foot dissolves into the saddle.
        for sign in (-1,1):
            path=[]
            for t in np.linspace(0,1,30):
                x=j*(.038+.015*t)+sign*.0238*sin(pi*t)**.88
                y=-.181+(.101-.009*abs(j))*t
                path.append(O-axis*.03401+U*x+V*y)
            tube('晷面 · 莲瓣阴线',path,.00113,channel)
    for j in (-1,1):
        c=basePoint(j*.141,.062,2.016)
        rot('托头 · 回云',M@Vector((0,-1,0)),c,[(-.026,.027),(-.021,.037),(.012,.036),(.019,.032)],main,52)
        points=[c+M@Vector((j*cos(a)*r,-.019,sin(a)*r))for a,r in zip(np.linspace(0,pi*3.38,52),np.linspace(.029,.003,52))]
        tube('云钩',points,.0036,top)
    return master
def add(sc,cam,spec):
    orig=next(o for o in sc.objects if o.name.startswith('1920 • 日晷与须弥座'))
    master=sculpture(sc,orig.matrix_world.translation.copy())
    orig.hide_render=True;orig.hide_viewport=True
    print('GIFT',len(master.children),sum(len(o.data.polygons) for o in master.children),flush=True)
    return master
