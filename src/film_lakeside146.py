"""K07. Cut limestone, lake rock and willow at the Shuimu landing.

The camera looks up from close to the water. Its early views see the
rockery on the west return and the carved parapet in considerable detail.
Work with the existing photographed stone and the planted willow. All
attachments are in world metres and remain in the scene as the camera
moves. Reference views include refs/research/aqua_hall/18.jpg and the
water-porch photographs used in traditional.waterporch.
"""
from math import cos, sin, exp, pi, tau, sqrt
from random import Random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from film_academy_finish import Surface, _layout
from film_palace_last8 import WATER


SEEP = 'North landing • joint runoff'
TINT = 'Lakeside • leaf pigment'
UP = Vector((0., 0., 1.))
BASE = Vector((-448., 105., 0.))
CROWN = 'willow_2_0'
STATION = Vector((-453.846, 105.021, .041))
# Bifurcations on the four-sided section of real green twigs in the tree.
# Last four numbers are the reach in plan, free drop and relative maturity.
WANDS = (
    (54634, .094, -.236, 1.206, .441),
    (54617, .219, .136, .803, .738),
    (49075, -.246, .144, 1.051, .597),
    (78607, .237, .181, 1.293, .532),
    (68450, .273, .089, 1.844, .739),
    (51533, -.292, -.053, .716, .704),
    (68470, -.174, .291, 1.267, .812),
    (83265, -.378, -.147, .566, .532),
    (61301, .173, -.086, .581, .561),
    (39564, -.132, -.227, .781, .678),
)


def _read(seq, attribute='co', width=3, dtype='f4'):
    out = np.empty((len(seq),width),dtype=dtype)
    seq.foreach_get(attribute,out.ravel())
    return out if width>1 else out[:,0]


def _xf(T,p):
    m = np.asarray(T)
    return p@m[:3,:3].T+m[:3,3]


def _at(obj,index):
    attrs = obj.data.attributes
    return obj.matrix_world@Matrix.LocRotScale(obj.data.vertices[index].co,
            Euler(attrs['rot'].data[index].vector),attrs['size'].data[index].vector)


def _kits(sc):
    return {o.get('asset'):o for o in sc.objects
            if o.type=='MESH' and o.get('asset') and o.data.polygons}


def _stands(sc,tags):
    for obj in sc.objects:
        key = obj.get('asset','')
        if obj.hide_render or not obj.get('instance_count') or not key.startswith(tags):
            continue
        for i in range(len(obj.data.vertices)):
            yield key,_at(obj,i)


def _quarry(obj):
    """Read each existing hewn face and its three rings from aqua_ashlar.

    The wettest points are the ends of pointing in the higher course.
    Their runout falls on the broad, less permeable stones below. The
    other two channels record fresh spall and the age of protected lime.
    """
    me = obj.data
    p = _read(me.vertices)
    field = np.zeros_like(p)
    rng = Random(718433)
    ledges = []
    for a,n,m,w,h in np.asarray(obj['aqua_quarry'],dtype='i4').reshape(-1,5):
        size = (n+1)*(m+1)
        rim = 2*(n+m)
        face = p[a:a+size].reshape(m+1,n+1,3)
        centre = face.mean(axis=(0,1))
        if centre[1]<.53 or centre[0]>3.6 or centre[2]<-.531:
            continue
        run = (face[0,-1]-face[0,0]).astype('f8')
        run[2] = .0
        run /= np.linalg.norm(run)
        outside = np.cross(run,(.0,.0,1.))
        lip = face[0,0].copy()
        if outside[1]<-.1 or outside[0]>.5:
            continue
        ledges.append((a,size,rim,n,m,float(w)*.001,h*.001,lip,run,outside))
    changed = 0
    for a,size,rim,n,m,w,h,origin,run,outside in ledges:
        sl = slice(a,a+size+2*rim)
        relief = p[sl]
        x = (relief-origin)@run
        z = relief[:,2]
        age = field[sl]
        age[:,2] = rng.uniform(.091,.968)
        for i,_,_,_,_,_,_,lip,along,_ in ledges:
            dz = lip[2]-origin[2]
            dx = np.dot(lip-origin,run)
            if not h-.024<dz<h+.294 or not -.22<dx<w+.22 or np.dot(run,along)<.98:
                continue
            down = np.maximum(.0,lip[2]-z)
            centre = dx+.012*np.sin(origin[0]*3.342+13.*down)
            spread = rng.uniform(.027,.063)+.135*down
            strength = rng.uniform(.456,1.)*np.exp(-down*rng.uniform(1.64,5.47))
            age[:,0] = np.maximum(age[:,0],strength*np.exp(-((x-centre)/spread)**2))
        # Small physical flakes at the underside of the overhang. Retreat
        # the rock into the bed. Never lift the walking surface or bridge a
        # mortar joint. Include both chamfer rings to avoid a hanging rim.
        for _ in range(rng.randint(1,4)):
            centre = rng.uniform(.021,w-.022)
            level = origin[2]+(.001 if rng.random()<.736 else h-.013)
            length = rng.uniform(.029,.091)
            depth = rng.uniform(.0014,.0057)
            chip = 1.-((x-centre)/length)**2-((z-level)/(.48*length+.008))**2
            chip = np.clip(chip,.0,1.)**1.18
            chip *= np.clip((p[a+size+2*rim:a+size+3*rim,2].max()+.004-z)*84.,.0,1.)
            age[:,1] = np.maximum(age[:,1],chip)
            relief -= (depth*chip[:,None]*outside).astype('f4')
            changed += int(np.count_nonzero(chip>.04))
    me.vertices.foreach_set('co',p.ravel())
    attr = me.attributes.new(SEEP,'FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',field.ravel())
    me.update()
    return len(ledges),changed


class Waterside(Surface):
    def finish(self):
        self.p.node.label = 'North landing • world metres'
        self.C(self.bs,'Base Color',self.cm)
        self.C(self.bs,'Roughness',self.r)
        if self.nor is not None:
            self.C(self.bs,'Normal',self.nor)
        self.mat['shore146'] = True
        _layout(self.mat.node_tree)

    def stone(self,cap):
        m,b = self.math,self.band
        metric = self.N('Attribute',0,0,SEEP)
        metric.attribute_name = SEEP
        runoff,chip,age = self.split(metric.outputs['Vector'])
        drip = self.noise(self.vec('MULTIPLY',self.p,(2.61,2.77,.337)),12.61,2.,
                          'Hairline flows below the upper bed',.224)
        salts = self.noise(self.p,49.94,2.13,'Open limestone grain',.414)
        damp = m('MULTIPLY',runoff,b(drip,.273,.698,.149,1.))
        bloom = m('MULTIPLY',runoff,b(salts,.413,.721))
        self.dye(b(age,.113,.916,.926 if cap else .853,1.093 if cap else 1.133),
                 b(age,.014,.086))
        self.dye((.458,.511,.387),damp)
        self.cm = self.mix(self.cm,'c9bba5',m('MULTIPLY',bloom,.281))
        self.dye((1.224,1.163,1.121),chip)
        self.r = self.mix(self.r,b(salts,.22,.76,.387,.586),damp)
        self.C(self.bs,'Specular IOR Level',b(age,.193,.846,.307,.236))
        self.bump(m('MULTIPLY',chip,salts),.268,.0043,'Fresh calcite under a flake')
        self.finish()

    def parapet(self):
        """Age exposed caps differently from carved recesses. Preserve
        the existing occlusion, relief, veins and hand-finished arrises.
        """
        m,b = self.math,self.band
        x,y,z = self.split(self.p)
        up = self.split(self.p.node.outputs['True Normal'])[2]
        near = self.N('TexCoord',0,0,'Moulding').outputs['Object']
        u,v,h = self.split(near)
        upright = b(m('ABSOLUTE',up),.19,.638,1.,0.)
        crown = b(z,1.343,1.461)
        face = b(m('ABSOLUTE',u),.289,.608)
        reach = self.noise(self.vec('MULTIPLY',self.p,(.97,.827,.721)),2.146,2.11,
                           'Individual marble blocks',.16)
        dust = self.noise(self.vec('MULTIPLY',self.p,(1.223,1.04,2.387)),11.46,2.71,
                          'Pollen at carving shoulders',.403)
        shoulder = m('MULTIPLY',m('MULTIPLY',face,upright),b(z,.834,1.336,.935,.184))
        pocket = m('MULTIPLY',b(dust,.369,.703),b(reach,.246,.634,.083,.9))
        self.dye((.481,.454,.347),m('MULTIPLY',pocket,shoulder))
        self.dye((.82,.834,.765),m('MULTIPLY',b(reach,.513,.734),upright))
        # Narrow drip emerging from the lower lip at the end of a slab.
        seat = b(m('ABSOLUTE',m('SUBTRACT',h,.613)),.003,.047,1.,0.)
        self.dye((.452,.433,.366),m('MULTIPLY',seat,pocket))
        grain = b(dust,.267,.688,.896,1.123)
        self.dye(grain,b(reach,.191,.782,.372,.831))
        rub = m('MULTIPLY',b(up,.153,.798,.247,.977),crown)
        self.r = self.mix(self.r,b(reach,.236,.692,.306,.537),rub)
        self.C(self.bs,'Coat Weight',m('MULTIPLY',rub,.043))
        self.C(self.bs,'Coat Roughness',b(dust,.19,.698,.317,.467))
        self.finish()

    def crag(self):
        m,b = self.math,self.band
        z = self.split(self.p)[2]
        up = self.split(self.p.node.outputs['True Normal'])[2]
        fold = self.noise(self.p,5.412,3.,'Shaded runs on the limestone',.443)
        grain = self.noise(self.p,24.81,2.4,'Broken lichen margins',.442)
        upper = b(up,.031,.634)
        wet = m('MULTIPLY',b(z,.049,.621,1.,.083),b(fold,.236,.597))
        moss = m('MULTIPLY',wet,m('MULTIPLY',b(grain,.322,.671),b(up,-.087,.882)))
        pale = m('MULTIPLY',b(grain,.576,.715),m('MULTIPLY',upper,b(fold,.532,.734)))
        self.dye((1.193,1.178,1.123),upper)
        self.cm = self.mix(self.cm,'635e31',m('MULTIPLY',moss,.561))
        self.cm = self.mix(self.cm,'b5ad8b',m('MULTIPLY',pale,.486))
        self.r = self.mix(self.r,b(grain,.148,.822,.218,.449),m('MULTIPLY',wet,.684))
        self.C(self.bs,'Coat Weight',m('MULTIPLY',wet,.149))
        self.C(self.bs,'Coat Roughness',b(fold,.31,.658,.173,.342))
        self.finish()


def _foliage(name,thin):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    g = mat.node_tree
    b = next(n for n in g.nodes if n.type=='BSDF_PRINCIPLED')
    out = next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL')
    pigment = g.nodes.new('ShaderNodeVertexColor')
    pigment.layer_name = TINT
    pigment.label = 'Stalk, rib and folded margins'
    g.links.new(pigment.outputs['Color'],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .472 if thin else .688
    b.inputs['Specular IOR Level'].default_value = .201 if thin else .151
    if thin:
        lamina = g.nodes.new('ShaderNodeBsdfTranslucent')
        lamina.label = 'Pale underside of willow or fern'
        tint = g.nodes.new('ShaderNodeMixRGB')
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1.
        tint.inputs[2].default_value = (1.79,1.68,1.22,1.)
        g.links.new(pigment.outputs['Color'],tint.inputs[1])
        g.links.new(tint.outputs[0],lamina.inputs[0])
        mix = g.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = .381
        g.links.new(b.outputs[0],mix.inputs[1])
        g.links.new(lamina.outputs[0],mix.inputs[2])
        g.links.new(mix.outputs[0],out.inputs['Surface'])
        b.inputs['Coat Weight'].default_value = .043
        b.inputs['Coat Roughness'].default_value = .367
    _layout(g)
    return mat


class Sprigs:
    def __init__(self):
        self.v,self.f,self.tint,self.slots,self.flex = [],[],[],[],[]

    def vertex(self,p,colour,gain=1.,weight=0.):
        i = len(self.v)
        self.v.append(p)
        r,g,b = colour
        self.tint.append((r*gain,g*gain,b*gain,1.))
        self.flex.append(weight)
        return i

    def face(self,ids,slot=0):
        self.f.append(tuple(ids))
        self.slots.append(slot)

    def rod(self,path,r0,r1,col,sides=4):
        start = len(self.v)
        steps = len(path)-1
        for i,p in enumerate(path):
            tang = (path[min(steps,i+1)]-path[max(i-1,0)]).normalized()
            if not i:
                x = tang.orthogonal().normalized()
            else:
                x = (x-x.dot(tang)*tang).normalized()
            y = tang.cross(x)
            t = i/steps
            r = r1+(r0-r1)*(1.-t)**1.21
            a = len(self.v)
            for j in range(sides):
                angle = tau*j/sides
                self.vertex(p+(x*cos(angle)+y*sin(angle))*r,col,.78+.323*t)
            if i:
                for j in range(sides):
                    k = (j+1)%sides
                    self.face((a-sides+j,a-sides+k,a+k,a+j),1)
        return start

    def blade(self,rng,centre,side,normal,w,shade,bend,loose=True):
        """Open leaves turn about the midrib in a gust. The petiole and
        the attachment at the twig do not share the flutter of the tip.
        """
        count = len(centre)
        phase = rng.uniform(-pi,pi)
        maturity = rng.uniform(.726,1.184)
        yaw = rng.uniform(-.217,.427)
        for k,p in enumerate(centre):
            t = k/(count-1)
            width = w*(.071+.946*sin(pi*t**.97)**.747)*(1.151-.411*t)
            edge = width*(.331*sin(4.63*t+phase)-.147)
            a = yaw+bend*t
            u = side*cos(a)+normal*sin(a)
            v = normal*cos(a)-side*sin(a)
            turn = 1. if loose else .0
            weight = turn*(t**1.561)*w
            colour = maturity*(1.041-.203*(1.-t)**2)
            start = len(self.v)
            for j in (-1,0,1):
                x = width*j*(1.+.086*cos(11.44*t+phase+j))
                z = edge*abs(j)
                if j:
                    hue = shade
                    gain = colour*(.893+.132*cos(6.83*t+phase) + .064*j)
                else:
                    hue = (shade[0]*1.07+.014,shade[1]*1.057+.012,shade[2])
                    gain = colour
                self.vertex(p+u*x+v*z,hue,gain,weight*(1.+.34*j))
            if k:
                self.face((start-3,start-2,start+1,start))
                self.face((start-2,start-1,start+2,start+1))

    def leaf(self,rng,p,az,dip,L,w,hue):
        x = Vector((cos(az)*cos(dip),sin(az)*cos(dip),sin(dip)))
        y = Vector((-sin(az),cos(az),0.))
        z = x.cross(y)
        h = rng.uniform(.071,.193)
        twist = rng.uniform(-.936,1.116)
        sway = rng.uniform(-.097,.156)
        foot = p+x*(L*.099)
        self.rod([p,foot],.00043,.000281,(.237,.164,.026),3)
        points = []
        for j in range(10):
            t = j/9
            sag = -.251*t*t
            q = foot+L*(x*t+y*sway*sin(pi*t)+z*h*sin(pi*t)+UP*sag)
            points.append(q)
        self.blade(rng,points,y,z,w,hue,twist)

    def emit(self,col,label,mats):
        me = bpy.data.meshes.new(label)
        me.from_pydata(self.v,[],self.f,shade_flat=False)
        for mat in mats:
            me.materials.append(mat)
        me.polygons.foreach_set('material_index',np.asarray(self.slots,'i4'))
        paint = me.color_attributes.new(TINT,'FLOAT_COLOR','POINT')
        paint.data.foreach_set('color',np.asarray(self.tint,'f4').ravel())
        me.update()
        obj = bpy.data.objects.new(label,me)
        col.objects.link(obj)
        obj.location = BASE
        return obj


def _curve(path,u):
    t = min(.999999,max(0.,u))*(len(path)-1)
    n = int(t)
    return path[n].lerp(path[n+1],t-n)


def _salix(g,rng,root,reach,drop,age):
    """Willow filaments hang in an irregular arc with alternating leaves."""
    U = rng.uniform
    side = reach.cross(UP).normalized()
    phase = U(.0,tau)
    def hanging(s):
        flex = .049*sin(6.1*s+phase)-.024*cos(10.743*s-phase)
        arch = (1.-(1.-s)**3.617)*(.884+.162*cos(5.7*s+phase))
        z = -.996*s**1.263+.044*sin(1.31*pi*s)
        return root+arch*reach+drop*(UP*z+side*flex*sqrt(s))
    path = [hanging(i/26) for i in range(27)]
    g.rod(path,.00253,.000761,(.196,.149,.028))
    n = max(7,round(drop*U(17.2,25.88)))
    opening = U(.11,.794)
    phi = U(.0,tau)
    count = 0
    for i in range(n):
        s = (i+U(.207,.902))/n
        if abs(s-opening)<.094 and rng.random()<.74:
            continue
        if rng.random()<.127 and i+2<n:
            continue
        state = age+.168*cos(8.13*s+phase)+U(-.144,.112)
        if state>.827:
            shade = (.497,.342,.039)
        elif state>.636:
            shade = (.312,.338,.052)
        elif state>.393:
            shade = (.194,.294,.037)
        else:
            shade = (.082,.168,.021)
        az = phi+i*2.4092+.54*sin(7.61*s-phase)+U(-.27,.311)
        dip = U(-1.247,-.18)+.396*sin(8.361*s+phase)-.149*s
        L = U(.078,.146)*(.751+.297*sin(s*pi))
        w = U(.00546,.01031)
        g.leaf(rng,_curve(path,s),az,dip,L,w,shade)
        count += 1
    return count


def _shape(ob,title,p):
    key = ob.shape_key_add(name=title,from_mix=False)
    key.slider_min = -1.
    key.slider_max = 1.
    key.data.foreach_set('co',np.ascontiguousarray(p,'f4').ravel())
    return key


def _willow(sc,col,kits,spec,mats):
    T = next(t for name,t in _stands(sc,(CROWN,))
             if name==CROWN and (t.translation-STATION).length<.031)
    keys = kits[CROWN].data.shape_keys
    base = keys.reference_key
    g = Sprigs()
    roots = []
    count = 0
    rng = Random(295117)
    for i,dx,dy,h,s in WANDS:
        root = T@base.data[i].co-BASE
        a = len(g.v)
        count += _salix(g,rng,root,Vector((dx,dy,.0)),h,s)
        roots.append((i,a,len(g.v),root))
    ob = g.emit(col,'K07 · 临水垂柳的新梢',mats)
    ob['Willow anchors'] = [x for line in roots for x in line[:3]]
    ob['New leaves'] = count
    ob.shape_key_add(name='Rest',from_mix=False)
    p = np.asarray(g.v)
    x,y,z = p.T
    for j,mode in enumerate(keys.key_blocks[1:]):
        q = p.copy()
        for vertex,a,b,root in roots:
            delta = T.to_3x3()@(mode.data[vertex].co-base.data[vertex].co)
            free = np.linalg.norm(p[a:b]-np.asarray(root),axis=1)
            free[:4] = 0.
            lag = (.022+.017*np.cos(1.267*z[a:b]+3.417*x[a:b]+j))*free
            breeze = np.asarray((.891,.469,.124) if not j else (.417,-.604,.391))
            q[a:b] += np.asarray(delta)+lag[:,None]*breeze
        hook = _shape(ob,'同枝 · '+str(j+1),q)
        d = hook.driver_add('value').driver
        d.type = 'AVERAGE'
        v = d.variables.new()
        v.name = 'shoot'
        v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'KEY'
        v.targets[0].id = keys
        v.targets[0].data_path = mode.path_from_id('value')
    phase = 3.81*x-1.96*y+4.39*z+.638*np.cos(6.91*x+9.77*z)
    for i,(mode,curve) in enumerate(((np.sin,sin),(np.cos,cos))):
        flap = mode(phase)*np.asarray(g.flex)
        axis = np.array((.551,.063,.684) if not i else (.103,.428,.371))
        a = _shape(ob,'柳叶翻飞 · '+str(i+1),p+flap[:,None]*axis)
        for f in range(spec['start']-2,spec['start']+spec['count']+4,2):
            t = (f-spec['start'])/24.
            a.value = curve(9.37*t+.537*sin(2.59*t))*(.616+.221*cos(3.151*t))
            a.keyframe_insert('value',frame=f,group='Willow flutter')
    ob.cycles.use_motion_blur = True
    ob.cycles.use_deform_motion = True
    ob.cycles.motion_steps = 1
    return count


def _fern(g,rng,stone,point,normal,size):
    """Small clumps of maidenhair in cracks between the crags."""
    U = rng.uniform
    count = 0
    base = point-UP*.0014
    target = rng.randint(5,9)
    for k in range(target*6):
        if count==target:
            break
        angle = (2.4*k+U(-.17,.441))
        along = Vector((cos(angle),sin(angle),0.))
        side = UP.cross(along)
        L = size*U(.647,1.171)
        height = L*U(.422,.978)
        run = L*U(.49,1.06)
        curl = U(-.111,.179)
        def arch(t):
            rise = (.266*t+.707*sin(2.47*t)+.093*t**2)
            p = base+UP*height*rise+along*(run*t**1.773)+side*L*curl*sin(pi*t)
            return p+normal*(height*.261*sin(pi*t)**.81)
        stalk = [arch(i/14) for i in range(15)]
        start,first = len(g.v),len(g.f)
        g.rod(stalk,.001371,.000459,(.139,.083,.025),3)
        hue = rng.choice(((.116,.162,.016),(.156,.231,.026),(.227,.276,.043),
                          (.072,.118,.016),(.243,.21,.024),(.157,.203,.034)))
        for i in range(19):
            s = .186+.043*i
            root = _curve(stalk,s)
            u = U(.117,.18)*L*(.371+.74*sin(3.17*s))
            direction = (side*(1 if i%2 else -1)+along*U(.096,.9)+UP*U(-.27,.266)).normalized()
            across = direction.cross(UP).normalized()
            foot = root+u*direction*U(.211,.321)+UP*u*.256
            g.rod((root,foot),.00036,.000247,(.117,.116,.018),3)
            a = g.vertex(foot,hue,.648)
            for j in range(9):
                t = (j-4)/4
                r = u*(.791+.051*sin(j*5.39)-.147*abs(t)**2)
                pt = foot+direction*r+across*t*u*.412+UP*(.127*t*t-.174*t)*u
                q = g.vertex(pt,hue,U(.951,1.19))
                if j:
                    g.face((a,q-1,q))
        # Test complete triangles, including their interiors. Only the
        # three faces at the base of the rhizome should enter stone.
        check = BVHTree.FromPolygons(g.v[start:],
                     [tuple(i-start for i in f) for f in g.f[first:]])
        hits = check.overlap(stone)
        if not hits or any(i>=3 for i,j in hits):
            del g.v[start:],g.tint[start:],g.flex[start:]
            del g.f[first:],g.slots[first:]
            continue
        count += 1
    return count


def _rockgarden(sc,kits,g):
    """Probe actual upward-facing pockets on the scanned west outcrop."""
    stones = []
    for key,T in _stands(sc,('qing_rock4','qing_rock0','boulder4','boulder11')):
        if (T.translation-BASE).length>1.53:
            continue
        ob = kits[key]
        v = _xf(Matrix.Translation(-BASE)@T,_read(ob.data.vertices))
        if v[:,2].max()<.039:
            continue
        me = ob.data
        f = _read(me.loop_triangles,'vertices',3,'i4')
        stones.append((v,f))
    points,faces = [],[]
    for p,f in stones:
        faces.extend((f+len(points)).tolist())
        points.extend(p.tolist())
    rock = BVHTree.FromPolygons(points,faces,all_triangles=True)
    rng = Random(1742731)
    cracks = (
        (-.560,.494,.163),(-.934,.453,.116),(-.458,.658,.098),
        (.562,-.326,.187),(-.764,.74,.157),(.426,.781,.232),
    )
    sites = []
    for x,y,s in cracks:
        foot,n,_,_ = rock.ray_cast(Vector((x,y,1.189)),-UP)
        if foot is None or n.z<.096:
            continue
        a = len(g.v)
        count = _fern(g,rng,rock,foot,n,s)
        if count:
            sites.append((a,len(g.v),count))
    return sites


def _capleaves(sc,kits,g):
    """A few curled leaves have caught on the outward coping.

    The base of each leaf sits on the dressed cap, and the margin bends
    down past its real outer lip. No leaf is on a walking surface.
    """
    rail = kits['qing_rail']
    top = max(v.co.z for v in rail.data.vertices)
    edge = max(abs(v.co.y) for v in rail.data.vertices if abs(v.co.z-top)<.001)
    rng = Random(1341604)
    U = rng.uniform
    sites = []
    for key,T in _stands(sc,('qing_rail',)):
        if key!='qing_rail' or T.translation.x>-442.1:
            continue
        v = _xf(Matrix.Translation(-BASE)@T,_read(rail.data.vertices))
        tri = _read(rail.data.loop_triangles,'vertices',3,'i4')
        ledge = BVHTree.FromPolygons(v,tri,all_triangles=True)
        track = (T.to_3x3()@Vector((1.,0.,0.))).normalized()
        toward = -(T.to_3x3()@Vector((0.,1.,0.))).normalized()
        for x in rng.choice(((-.404,),(.311,),(-.298,-.252),(.406,),(-.181,.031),(.279,))):
            p = T@Vector((x,-edge,top))-BASE
            peak = p.z
            bend = U(-.417,.397)
            width = U(.0057,.00831)
            tone = rng.choice(((.316,.191,.018),(.418,.306,.033),
                               (.577,.296,.016),(.318,.084,.009)))
            a = len(g.v)
            # A continuous blade lies across the lip. Roots sit 0.1 mm
            # above the upper face to avoid coincident triangles in Cycles.
            flat = U(.049,.078)
            drop = U(.022,.061)
            for j,s in enumerate((-.995,-.861,-.731,-.561,-.394,-.224,-.081,
                                  -.021,.076,.168,.283,.401,.562,.71,.86,.981)):
                t = (s+.998)*.504
                u = flat*s if s<0 else (.0117+.021*abs(bend))*(1.-exp(-3.23*s))
                z = .000121+.0027*(sin(t*3.71)**2)-drop*max(.0,s-.088)**1.431
                if j==0:
                    z = .000117
                m = p+t*track*bend*.081+toward*u+UP*z
                ix = len(g.v)
                for side in (-1,0,1):
                    q = m+track*width*side*(.042+sin(pi*t)**.837)
                    q += UP*(.00179*side*side+.00066*side*sin(11.*t))
                    hit = ledge.ray_cast(Vector((q.x,q.y,peak+.071)),-UP)[0]
                    if hit is not None:
                        q.z = max(q.z,hit.z+.000116)
                    g.vertex(q,tone,.913+.174*sin(2.89*t)+.139*(not side))
                if j:
                    g.face((ix-3,ix-2,ix+1,ix))
                    g.face((ix-2,ix-1,ix+2,ix+1))
            sites.append((a,len(g.v)))
    return sites


def _shade(home,kits):
    from film_river_bank146 import Autumn
    chosen = set()
    for slot in home.material_slots:
        if not slot.material:
            continue
        mat = slot.material
        if mat.name not in ('aqua_b2a491_dressed','aqua_bfb8ac_plinth'):
            continue
        Waterside(mat,'K07',home.matrix_world).stone(mat.name.endswith('_plinth'))
        chosen.add(mat)
    for key in ('qing_post','qing_scroll','qing_rail','qing_rock0','qing_rock4',
                'boulder4','boulder11','willow_2_0','willow_2_1'):
        for mat in kits[key].data.materials:
            if not mat or not mat.node_tree or mat in chosen:
                continue
            if mat.name.endswith('.K07.rail'):
                Waterside(mat,'K07',home.matrix_world).parapet()
            elif mat.name.endswith('_scan'):
                Waterside(mat,'K07',home.matrix_world).crag()
            elif mat.name.startswith('fol_') and mat.name.endswith('_willow'):
                Autumn(mat,'K07',home.matrix_world).leaf(True)
            else:
                continue
            chosen.add(mat)
    return len(chosen)


def add(sc,cam,spec):
    if spec.get('key')!='K07' or sc.get('lakeside146'):
        return
    original = sc.frame_current
    home = sc.objects[WATER]
    kits = _kits(sc)
    col = bpy.data.collections.new('K07 · 檐下的白石台')
    sc.collection.children.link(col)
    if home.data.users>1:
        home.data = home.data.copy()
    stones = _quarry(home)
    finishes = _shade(home,kits)
    mats = (_foliage('K07 · 柳叶与铁线蕨',True),_foliage('K07 · 叶轴与嫩枝',False))
    shoots = _willow(sc,col,kits,spec,mats)
    g = Sprigs()
    sites = _rockgarden(sc,kits,g)
    cap = _capleaves(sc,kits,g)
    garden = g.emit(col,'K07 · 岩隙蕨叶和栏边落柳',mats)
    garden['West crags'] = [q for group in sites for q in group]
    garden['Coping leaves'] = [q for group in cap for q in group]
    sc.frame_set(original)
    bpy.context.view_layer.update()
    sc['lakeside146'] = True
    print('LAKESIDE146',stones,finishes,'leaves',shoots,'ferns',
          len(sites),sum(t[2] for t in sites),'dry',len(cap),flush=True)
