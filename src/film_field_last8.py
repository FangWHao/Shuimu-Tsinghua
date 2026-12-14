"""L02. Local dressing for the East sports ground in the loaded ReedOval stage.

Sources are the metre UVs and apron mesh in ReedOval, and the campus views
under checks/athletics_{East59,East69,e24,e64}. The training session is staged.
Put this after film_grasslight and film_altitude8, before film_distance8.
"""
from math import pi, cos, sin, sqrt, atan2, hypot

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import motion
from film_grasslight import Grass
from palette import rgb


_T = pi*2
_HALF = (400.-_T*36.8)/4
_EXT = 'East • sprint extensions'
_G = '东大操场 | '
_ID = 'L02 · '
_Z = Vector((0.,0.,1.))


def _tag_straights(mesh):
    """Identify only the 44 long run-outs across the four tangent points."""
    idx = next(j for j,m in enumerate(mesh.materials) if m.name.endswith('_athmark'))
    flags = np.zeros(len(mesh.polygons),np.float32)
    coords = mesh.uv_layers.active.data
    for p in mesh.polygons:
        if p.material_index != idx or len(p.vertices)!=4:
            continue
        uv = [coords[i].uv for i in p.loop_indices]
        x,y = zip(*uv)
        if abs(max(x)-min(x)-(73.-_HALF))<.003 and abs(max(y)-min(y)-.05)<.001:
            flags[p.index] = 1.
    attr = mesh.attributes.new(_EXT,'FLOAT','FACE')
    attr.data.foreach_set('value',flags)
    return int(flags.sum())


class _Ground(Grass):
    """Keep all the packed scans, their normal maps and the field wear."""
    def __init__(self, source):
        super().__init__(source.copy())
        self.mat.name = _ID+source.name
        coord = next((node for node in self.n.ns if node.type=='TEX_COORD'),None)
        self.uv = (coord or self.N('TexCoord',0,0)).outputs['UV']
        self.x,self.y,_ = self.split(self.uv)
        self.ax = self.math('ABSOLUTE',self.x)
        self.ay = self.math('ABSOLUTE',self.y)
        self.col = self.upstream(self.bs,'Base Color')

    def turf(self):
        m,b = self.math,self.band
        # Use the existing 5.294 m mower path, including the drift in the
        # filmed ground coordinates. Its angular term alone almost disappears
        # at this oblique heading. Keep a diffuse response in the pile.
        lay = next(n for n in self.n.ns if n.label.startswith('Leaf lay')).outputs[0]
        grass = self.noise(self.vec('MULTIPLY',self.uv,(.319,.075,1.)),1.,3.,
                           'Uneven regrowth along each cut',.221)
        blade = self.noise(self.vec('MULTIPLY',self.uv,(1.31,.491,1.)),1.,2.3,
                           'Overlap of individual mower heads',.152)
        body = m('MULTIPLY',b(self.ax,52.26,55.23,1.,0.),b(self.ay,31.9,35.8,1.,0.))
        shade = m('MULTIPLY',body,b(grass,.262,.721,.398,1.))
        # Keep some late-season straw and dirt, suppressing the broad yellow
        # patches just enough to distinguish the bent blades from worn turf.
        col = self.mult(self.col,(.864,1.009,1.048))
        col = self.mix(col,self.mix('546c37','68823e',grass),.141)
        col = self.mult(col,b(lay,-.148,.148,.914,1.087),shade,'Bent fescue')
        col = self.mult(col,b(blade,.299,.715,.946,1.043),body)
        # Irregular arcs of disturbed sod inside the posts, and a lateral
        # drag along the substitute benches. Do not extend to the throwing fans.
        feet = self.noise(self.vec('MULTIPLY',self.uv,(1.113,1.927,1.)),1.,2.2,
                          'Stud shear',.342)
        dx = m('MULTIPLY_ADD',self.ax,-1.,m('MULTIPLY_ADD',blade,.463,51.59))
        d = m('MULTIPLY_ADD',dx,.67,m('MULTIPLY',self.ay,.086))
        fan = m('MULTIPLY',b(m('ABSOLUTE',d),.096,1.35,1.,0.),b(self.ay,2.61,4.73,1.,0.))
        edge = m('ABSOLUTE',m('SUBTRACT',self.ay,m('MULTIPLY_ADD',grass,1.17,33.96)))
        bench = m('MULTIPLY',b(edge,.136,.87,.31,0.),b(self.ax,8.,19.,1.,0.))
        press = m('MULTIPLY',m('MAXIMUM',fan,bench),b(feet,.247,.665,.081,.603))
        self.col = self.mix(col,'907849',press,label='Worn turning points')
        self.C(self.bs,'Roughness',m('MULTIPLY_ADD',press,-.142,self.upstream(self.bs,'Roughness')))

    def track(self):
        m,b = self.math,self.band
        dx = m('MAXIMUM',0.,m('SUBTRACT',self.ax,_HALF))
        radius = m('SQRT',m('MULTIPLY_ADD',dx,dx,m('MULTIPLY',self.y,self.y)))
        patch = self.noise(self.vec('MULTIPLY',self.uv,(.111,.158,1.)),1.,2.1,
                           'Roller overlap in the rubber',.217)
        # Run-outs are a different installation from the well-used oval.
        rim = b(radius,48.656,48.907,0.,1.)
        col = self.mix(self.col,'995349',.146)
        col = self.mult(col,(.934,1.038,1.057),rim)
        col = self.mult(col,b(patch,.27,.671,.951,1.034))
        # The polished inside two lanes are already in the packed shader.
        # Gently fade the binder at the real start/finish and merge lines.
        edge = m('MINIMUM',m('ABSOLUTE',m('SUBTRACT',self.ax,_HALF)),
                              m('ABSOLUTE',m('SUBTRACT',self.ax,100.-_HALF)))
        lift = m('MULTIPLY',b(self.ay,35.,37.5),b(edge,.441,5.382,.113,0.))
        self.col = self.mix(col,'b57767',m('MULTIPLY',lift,b(patch,.263,.668,.164,1.)))

    def marking(self, turf):
        m,b = self.math,self.band
        # The source stripes are literal paint geometry (50 mm lanes). Colour
        # control keeps the narrow crossovers distinct without wider stripes.
        if turf:
            self.col = self.mix(self.col,'f2f0d8',.198)
            return
        attr = self.N('Attribute',0,0,'Straight sprint extension')
        attr.attribute_name = _EXT
        dx = m('MAXIMUM',0.,m('SUBTRACT',self.ax,_HALF))
        radius = m('SQRT',m('MULTIPLY_ADD',dx,dx,m('MULTIPLY',self.ay,self.ay)))
        crossover = m('MULTIPLY',attr.outputs['Fac'],b(radius,48.14,49.72,1.,0.))
        faded = m('MULTIPLY',crossover,b(dx,1.36,6.39))
        col = self.mix(self.col,'eee9df',.117)
        self.col = self.mult(col,(.833,.746,.715),faded,'Earlier white in the crossings')

    def stands(self, east):
        m,b = self.math,self.band
        # Stand coordinates follow the original 18 courses and the single
        # mid-level aisle. Dirt runs from the ends of each precast ledge.
        top = self.split(self.N('NewGeometry',0,0).outputs['Normal'])[2]
        stall,y0,depth = (14.71053,-9.486665,.97913) if east else (17.19007,-8.58505,.87895)
        offs = b(self.y,y0+depth*8+.01,y0+depth*8+1.714,0.,1.728)
        t = m('MULTIPLY_ADD',m('SUBTRACT',self.y,offs),1./depth,-y0/depth)
        end = m('PINGPONG',self.x,stall*.5)
        aisle = b(end,.55 if east else .836,1.432 if east else 1.789,1.,0.)
        salt = self.noise(self.vec('MULTIPLY',self.uv,(.074,.142,1.)),1.,3.1,
                          'Pale and repaired concrete',.296)
        rain = self.noise(self.vec('MULTIPLY',self.uv,(.727,.191,1.)),1.,2.7,
                          'Runoff beside the aisle',.27)
        wash = m('MULTIPLY',aisle,b(rain,.317,.69,.043,.321))
        lip = b(m('FRACT',t),.744,.972,0.,.143 if east else .107)
        seat = m('MULTIPLY',m('MAXIMUM',wash,lip),b(top,.28,.81))
        col = self.mult(self.col,b(salt,.264,.746,.828 if east else .912,1.019))
        self.col = self.mult(col,m('SUBTRACT',1.,seat),label='Damp along the riser')

    def install(self, method, *args):
        getattr(self,method)(*args)
        self.C(self.bs,'Base Color',self.col)
        self.arrange()
        return self.mat


def _surfaces(sc):
    base = sc.objects[_G+'面层、缓冲与灯光']
    oval = sc.objects[_G+'分道线与错列起点']
    flags = _tag_straights(oval.data)
    changes = 0
    for ob in sc.objects:
        if ob.type!='MESH' or not ob.name.startswith(_G):
            continue
        for i,mat in enumerate(ob.data.materials):
            key = mat.name.split('_ath')[-1]
            if key=='grass0':
                operation = ('turf',)
            elif key=='lane0':
                operation = ('track',)
            elif key in ('mark','chalk') and '场务' not in ob.name:
                operation = ('marking',key=='chalk')
            elif key in ('riser','terrace','wash','cap') and '梯级与观众席' in ob.name:
                operation = ('stands','东看台' in ob.name)
            else:
                continue
            ob.data.materials[i] = _Ground(mat).install(*operation)
            changes += 1
    print('FIELD8',changes,'local surfaces,',flags,'sprint extensions',flush=True)
    return base.matrix_world @ Matrix.Rotation(-base['uv_angle'],4,'Z')


# Local X is the running direction, Y is the runner's left, Z is up.
# Dimensions below are for a 1.74 m subject, scaled before solving each gait.
_Y = Vector((0.,1.,0.))
_CIRCLE = [(cos(i*_T/10),sin(i*_T/10)) for i in range(10)]
_INK = '272430'
_SOLE = 'dbddd3'
_HAIR = '201b1e'
_SKIN = ('b98161','cb9071','dfa782','ba7958','d99a79')


def _uniform():
    """One material for the small moving silhouettes. All colours in linear RGB."""
    mat = bpy.data.materials.new(_ID+'运动服')
    mat.use_nodes = True
    tree = mat.node_tree
    bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    dye = tree.nodes.new('ShaderNodeVertexColor')
    dye.layer_name = 'Team'
    dye.location = (-480,240)
    tree.links.new(dye.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = .685
    bs.inputs['Specular IOR Level'].default_value = .246
    return mat


def _link(sc, name, verts, faces, colours, mat):
    mesh = bpy.data.meshes.new(_ID+name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(mat)
    dye = mesh.color_attributes.new(name='Team',type='FLOAT_COLOR',domain='POINT')
    dye.data.foreach_set('color',np.asarray([rgb(c) for c in colours],dtype='f4').ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    mesh.update()
    obj = bpy.data.objects.new(mesh.name,mesh)
    sc.collection.objects.link(obj)
    return obj


def _ease(value):
    x = min(1.,max(.0,value))
    return x*x*(3.-2.*x)


def _ankle(x, y, clearance, tilt):
    # Rotate around the toe when pushing off. The elliptical outsole's front
    # edge is 178 mm from the ankle; it stays down until the foot is clear.
    c,s = cos(tilt),sin(tilt)
    h = .078*c+(.178 if s>0. else -.078)*s
    return Vector((x,y,h+clearance)),Vector((c,0.,-s)),Vector((s,0.,c))


class _Kit:
    """Metric swept sections for the local animated mesh at aerial distance."""
    def __init__(self, idx, shirt, bottom, length, long_sleeve):
        self.idx,self.shirt,self.bottom = idx,shirt,bottom
        self.pants,self.long = length,long_sleeve
        self.skin = _SKIN[idx%len(_SKIN)]
        self.shoe = ('d9ded9','394857','b0634e','4a6167','dbd9cc','35637b')[idx%6]
        self.width = .976+.077*sin(idx*1.724)
        self.lean = .094+.029*cos(idx*4.371)
        self.faces,self.colours = [],[]

    def rings(self, colour, ax, ay, sections):
        first = len(self.verts)
        for p,w,h in sections:
            e,f = w*ax,h*ay
            self.verts.extend(p+c*e+s*f for c,s in _CIRCLE)
        if self.built:
            return
        n = len(_CIRCLE)
        self.colours.extend([colour]*(len(sections)*n))
        self.faces.append(tuple(range(first+n-1,first-1,-1)))
        for j in range(1,len(sections)):
            base = first+(j-1)*n
            for i in range(n):
                a,b = base+i,base+(i+1)%n
                self.faces.append((a,b,b+n,a+n))
        self.faces.append(tuple(range(len(self.verts)-n,len(self.verts))))

    def limb(self, colour, p, q, widths):
        d = q-p
        f = _Y.cross(d).normalized()
        b = d.cross(f).normalized()
        self.rings(colour,f,b,[(p+u*d,r,r*self.width) for u,r in widths])

    def upper(self, root, swing, twist, tilt, reach):
        # Shoulder girdle counter-rotates against the pelvis. The face and
        # neckline are separate silhouettes when viewed obliquely from above.
        ax,ay = Vector((cos(twist),sin(twist),0.)),Vector((-sin(twist),cos(twist),0.))
        lean = Vector((self.lean+tilt,.019*swing,.517))
        def trunk(t):
            return root+lean*t
        w = self.width
        self.rings(self.bottom,ax,ay,[(trunk(-.18),.092,.13*w),(trunk(-.09),.125,.157*w),
                                     (trunk(.155),.116,.143*w)])
        self.rings(self.shirt,ax,ay,[(trunk(.017),.126,.16*w),(trunk(.067),.139,.163*w),
                    (trunk(.221),.123,.149*w),(trunk(.667),.143,.17*w),
                    (trunk(.888),.124,.207*w),(trunk(.976),.092,.182*w),
                    (trunk(1.04),.084,.071*w)])
        neck = trunk(1.047)
        self.limb(self.skin,neck-.021*_Z,neck+.116*_Z,[(0.,.066),(1.,.063)])
        face = neck+.142*_Z+.037*ax
        self.rings(self.skin,ax,ay,[(face-.104*_Z+.036*ax,.047,.051),
                    (face-.032*_Z+.012*ax,.093,.079),(face+.066*_Z,.088,.084)])
        self.rings(_HAIR,ax,ay,[(face-.047*_Z-.04*ax,.062,.074),
                    (face+.029*_Z-.011*ax,.107,.088),(face+.086*_Z,.093,.085),
                    (face+.129*_Z,.049,.048)])
        if self.idx in (1,4,7,12):
            tie = face+.049*_Z-.106*ax
            self.limb(_HAIR,tie,tie-(.122+.019*swing)*ax+.024*swing*ay-.092*_Z,
                      [(0.,.028),(.31,.046),(1.,.019)])
        for side in (-1.,1.):
            pivot = trunk(.893)+side*.183*w*ay
            a = -side*swing
            pitch = -.291+.529*a
            elbow = pivot+.31*sin(pitch)*ax+side*(.058+reach)*ay-.31*cos(pitch)*_Z
            bend = -.126+.562*a-reach*4.71
            wrist = elbow+.257*cos(bend)*ax+.257*sin(bend)*_Z-side*.058*ay
            self.limb(self.shirt,pivot,elbow,[(-.178,.041),(.014,.079),(.37,.076),
                        (1.08 if self.long else .571,.061 if self.long else .071)])
            if not self.long:
                self.limb(self.skin,pivot.lerp(elbow,.48),elbow,[(0.,.055),(1.09,.044)])
            self.limb(self.shirt if self.long else self.skin,elbow,wrist,
                      [(-.103,.045),(.187,.053),(.789,.036),(1.,.035)])
            palm = wrist+.315*(wrist-elbow)
            self.limb(self.skin,wrist,palm,[(-.148,.032),(.51,.043),(1.,.031)])

    def lower(self, hip, foot):
        ankle,front,up = foot
        # Analytic two-segment IK. The knee bends forward in the travel plane.
        path = ankle-hip
        forward = path.cross(_Y).normalized()
        knee = hip.lerp(ankle,.5)+forward*sqrt(max(.0,.443**2-.25*path.length_squared))
        self.limb(self.bottom,hip,knee,[(-.1,.088),(.18,.097),(.523,.089),
                  (1.04 if self.pants else .694,.067 if self.pants else .092)])
        if not self.pants:
            self.limb(self.skin,hip.lerp(knee,.625),knee,[(0.,.075),(1.185,.054)])
        self.limb(self.bottom if self.pants else self.skin,knee,ankle,
                  [(-.111,.052),(.251,.061),(.434,.059),(.89,.035),(1.,.034)])
        legwear = self.bottom if self.pants else (_SOLE if self.idx%3 else _INK)
        self.limb(legwear,knee,ankle,[(.677 if self.idx>=10 else .828,.046),(1.024,.038)])
        self.rings(_SOLE,front,_Y,[(ankle+.050*front-.078*up,.128,.054),
                                     (ankle+.05*front-.052*up,.132,.057)])
        self.rings(self.shoe,front,_Y,[(ankle+.05*front-.057*up,.131,.056),
                    (ankle+.045*front-.026*up,.126,.056),(ankle+.015*front+.021*up,.086,.052)])

    def figure(self, feet, swing, root, twist, tilt=0., reach=0.):
        self.verts = []
        self.built = bool(self.faces)
        # Bound hip travel by the available leg length during toe-off.
        hips = []
        for side,foot in zip((-1.,1.),feet):
            offset = Vector((side*.021*swing,side*.094*self.width,0.))
            dx,dy,_ = foot[0]-root-offset
            root.z = min(root.z,foot[0].z+sqrt(max(0.,.879**2-dx*dx-dy*dy)))
            hips.append(offset)
        self.upper(root,swing,twist,tilt,reach)
        for offset,foot in zip(hips,feet):
            self.lower(root+offset,foot)
        return np.asarray(self.verts,dtype='f4')


def _stride(kit, phase, stride, stance):
    """One planted interval, toe release, recovery and the approaching heel."""
    def foot(u,side):
        u %= 1.
        x0 = .411*stance*stride
        take = x0-stance*stride
        if u < stance:
            roll = .624*_ease((u/stance-.629)/.371)
            pivot = .178*(1.-cos(roll))+.078*sin(roll)
            return _ankle(x0-u*stride+pivot,side*.095,0.,roll)
        # Cubic Hermite keys for the free half of the stride. Use the
        # matching horizontal velocity immediately before the next strike.
        u = (u-stance)/(1.-stance)
        scale = .679+.321*stride/2.34
        path = ((0.,take+.178*(1.-cos(.624))+.078*sin(.624),.0,.624,-stride*(1.-stance),.38,1.73),
                (.211,-.526*scale,.22*scale,1.042,.31,.311,.27),
                (.439,-.25*scale,.263*scale,.918,1.79,-.318,-1.59),
                (.719,.297*scale,.132*scale,.192,1.087,-.64,-2.348),
                (.868,x0+.081,.054,-.041,-.013,-.437,.19),
                (1.,x0,.0,.0,-stride*(1.-stance),0.,0.))
        for a,b in zip(path,path[1:]):
            if u<=b[0]:
                dt = b[0]-a[0]
                s = (u-a[0])/dt
                h = s*s*(3.-2.*s)
                def interpolate(k):
                    return ((1.-h)*a[k]+h*b[k]+dt*(s*(1.-s)**2*a[k+3]-s*s*(1.-s)*b[k+3]))
                return _ankle(interpolate(1),side*(.095+.027*sin(pi*u)),
                              max(.0,interpolate(2)),interpolate(3))
    feet = [foot(phase,-1.),foot(phase+.5,1.)]
    t = _T*(phase-.468*stance)
    root = Vector((0.,-.014*cos(t),.875-.038*cos(2*t)))
    return kit.figure(feet,sin(t),root,-.155*sin(t))


def _lap(radius, s):
    """Counterclockwise in plan. Unwrapped yaw continues through each tangent."""
    a = _HALF
    if s<a:
        return s,-radius,0.
    s -= a
    if s<pi*radius:
        t = s/radius
        return a+radius*sin(t),-radius*cos(t),t
    s -= pi*radius
    if s<2*a:
        return a-s,radius,pi
    t = (s-2*a)/radius
    return -a-radius*sin(t),radius*cos(t),pi+t


def _move(obj, bank, frames, positions, yaw):
    xy = [bank @ Vector(p) for p in positions]
    angle = atan2(bank[1][0],bank[0][0])
    data = {('location',i):[p[i] for p in xy] for i in range(3)}
    data[('rotation_euler',2)] = np.asarray(yaw)+angle
    # Blender 5.3 may place shape time and object keys in two slots of a
    # single action. Write only the transform slot, leaving stride time intact.
    for path,i in data:
        obj.keyframe_insert(path,index=i,frame=float(frames[0]))
    for c in motion.curves(obj):
        if (c.data_path,c.array_index) not in data:
            continue
        values = data[c.data_path,c.array_index]
        c.keyframe_points.add(len(frames)-1)
        c.keyframe_points.foreach_set('co',np.column_stack((frames,values)).astype('f4').ravel())
        for point in c.keyframe_points:
            point.interpolation = 'LINEAR'
        c.update()


def _runners(sc, spec, bank, mat):
    # Distance along a given lane, m/s, steps/min, fractional phase, height,
    # top and pants, training tights and sleeves. The locations retain the
    # walking route along the apron and avoid the blocks on the home straight.
    group = (
        (1, 28.44,3.40,169,.20,1.79,'e0dfd5','242837',False,False),
        (2, 27.09,3.34,177,.71,1.66,'83435e','1e2137',True, True),
        (4,  9.37,4.34,184,.49,1.83,'2c4c6d','232637',False,False),
        (1, 86.06,2.84,161,.72,1.73,'385964','292e35',True,False),
        (2, 88.36,2.71,168,.09,1.62,'dbcec1','42444f',True,True),
        (3,176.31,3.04,172,.57,1.81,'bc553d','25293b',False,True),
        (2,176.09,2.93,164,.21,1.76,'e2e2de','305574',False,False),
        (1,198.88,3.73,181,.46,1.69,'2f4053','272931',True,False),
        (3,274.86,2.69,164,.95,1.72,'f2e6cc','313845',False,True),
        (1,-33.18,3.51,173,.12,1.78,'486da3','202530',False,False),
    )
    fps = sc.render.fps
    frames = range(spec['start']-1,spec['start']+spec['count']+1)
    for j,(lane,s0,speed,cadence,phase,h,top,colour,tights,sleeves) in enumerate(group):
        scale = h/1.74
        period = 120./cadence
        stride = speed*period/scale
        contact = .329-.028*(speed-2.79)
        kit = _Kit(j,top,colour,tights,sleeves)
        # Two samples per film frame catch the change of support. The cycle
        # uses the actor's own period, with no shared rhythm among runners.
        samples = 36
        offset = phase-(spec['start']-1)/(fps*period)
        poses = [_stride(kit,(i/samples+offset)%1.,stride,contact) for i in range(samples)]
        obj = _link(sc,'田径课 %02d'%(j+1),poses[0],kit.faces,kit.colours,mat)
        obj.scale = (scale,)*3
        motion.samples(obj,None,obj.name,period*fps,poses)
        xy,angles = [],[]
        for f in frames:
            t = (f-spec['start'])/fps
            # Slow lateral variation remains well within the same lane.
            radius = 36.5+(lane-.5)*1.22
            x,y,yaw = _lap(radius,s0+t*speed)
            drift = .046*sin(j*2.321+t*.796)
            xy.append((x+drift*sin(yaw),y-drift*cos(yaw),.058))
            angles.append(yaw)
        _move(obj,bank,frames,xy,angles)
        obj['lane'],obj['mps'],obj['cadence'] = lane,speed,cadence
    return len(group)


def _crown(x,y):
    # Same grade as athletics_finish.grass_level inside the two touchlines.
    return .076+.094*(1.-(x/52.5)**2)*(1.-(y/34.)**2)


def _turn(kit, t, offset):
    """One-touch pass. Support stays under the left hip through the kick."""
    def pulse(at, width):
        return _ease(1.-abs(t-at)/width)
    # One short adjustment, backswing, contact, follow-through, settle.
    poised = _ease((t+.91)/.54)
    land = _ease((t-.257)/.381)
    backswing = pulse(-.192,.237)
    kick = _ease((t+.094)/.178)
    on = pulse(.0,.441)
    right = -.086+.107*poised-.301*backswing+.317*kick-.418*land
    height = (.056*pulse(-.618,.272)+.105*backswing+.108*pulse(.172,.237)
              +.039*on+.092*pulse(.434,.212))
    toe = .358*backswing-.169*pulse(.152,.146)
    feet = [_ankle(right,-.137-.039*on,height,toe),_ankle(.018,.169,0.,0.)]
    oscillation = sin(t*3.94+offset)
    turn = sin(t*1.16+offset)
    plant = pulse(-.038,.51)
    root = Vector((.021*turn+.071*on,.082*plant+.029*oscillation,
                   .893+.014*oscillation-.071*pulse(-.052,.416)))
    return kit.figure(feet,.18*turn+.473*plant,root,.183*turn-.272*on,
                      tilt=.045*on,reach=.091+.081*plant)


def _clip(obj, frames, poses):
    key = obj.shape_key_add(name='Start',from_mix=False)
    key.interpolation = 'KEY_LINEAR'
    data = obj.data.shape_keys
    data.use_relative = False
    for f,pose in zip(frames[1:],poses[1:]):
        key = obj.shape_key_add(name='Pass %d'%f,from_mix=False)
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co',pose.ravel())
    for f,t in ((frames[0],0.),(frames[-1],key.frame)):
        data.eval_time = t
        data.keyframe_insert('eval_time',frame=float(f))
    for fc in motion.curves(data):
        for point in fc.keyframe_points:
            point.interpolation = 'LINEAR'


def _ball(sc, mat):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=3,radius=.109)
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = [[v.index for v in face.verts] for face in bm.faces]
    bm.free()
    colours = ['f2ead7' if max(map(abs,p))<.105 else '324462' for p in verts]
    obj = _link(sc,'传球',verts,faces,colours,mat)
    obj.rotation_mode = 'QUATERNION'
    return obj


def _practice(sc,spec,bank,mat):
    # Clockwise four-corner drill, clear of the goal equipment on the side.
    pts = [Vector((x,y,0.)) for x,y in ((5.7,10.7),(17.74,13.96),(26.01,4.57),(16.72,-4.083))]
    steps = (-27,10,44,79,111,153)
    tops = ('e6e2dc','4b548a','eeede1','384567')
    heights = (1.83,1.74,1.69,1.79)
    frames = range(spec['start']-1,spec['start']+spec['count']+1)
    fps = sc.render.fps
    for j,p in enumerate(pts):
        aim = ((pts[j-1]-p).normalized()+(pts[(j+1)%4]-p).normalized()).normalized()
        scale = heights[j]/1.74
        # Account for the fixed ball radius independently of shoe size.
        stand = p-(.342*scale+.110)*aim+.176*scale*_Z.cross(aim)
        stand.z = _crown(stand.x,stand.y)
        kit = _Kit(j+10,tops[j],('24304b','212637','263654','22202a')[j],False,j==1)
        poses = [_turn(kit,(f-spec['start']-steps[j+1])/fps,1.87*j) for f in frames]
        actor = _link(sc,'四角传接 %02d'%(j+1),poses[0],kit.faces,kit.colours,mat)
        _clip(actor,frames,poses)
        actor.scale = (scale,)*3
        actor.location = bank @ stand
        facing = bank.to_3x3() @ aim
        actor.rotation_euler.z = atan2(facing.y,facing.x)
        actor['contact_frame'] = spec['start']+steps[j+1]
    ball = _ball(sc,mat)
    xyz,orient = [],[]
    rot = Quaternion()
    # Twice the film cadence keeps angular travel under half a turn even on
    # the quickest pass, which also preserves the shutter's rolling direction.
    samples = [i*.5 for i in range(frames[0]*2,frames[-1]*2+1)]
    for f in samples:
        local = f-spec['start']
        j = next(i for i in range(5) if local<steps[i+1])
        dur = (steps[j+1]-steps[j])/fps
        dt = (local-steps[j])/fps
        start,goal = pts[j-1],pts[j%4]
        length = (goal-start).length
        # Rolling resistance on turf. Keep both ends exactly on the feet.
        distance = dt*(length/dur+.91*(dur-dt))
        p = start.lerp(goal,distance/length)
        p.z = _crown(p.x,p.y)+.109
        point = bank @ p
        if xyz:
            step = point-xyz[-1]
            axis = _Z.cross(step)
            if axis.length>.00001:
                rot = Quaternion(axis.normalized(),step.length/.109) @ rot
        xyz.append(point)
        orient.append(rot)
    keys = {('location',i):[p[i] for p in xyz] for i in range(3)}
    keys.update({('rotation_quaternion',i):[rot[i] for rot in orient] for i in range(4)})
    motion.plot(ball,samples,keys)
    return len(pts)


def add(sc,cam,spec):
    if spec.get('key')!='L02' or sc.get('East field 8'):
        return
    bank = _surfaces(sc)
    mat = _uniform()
    runners = _runners(sc,spec,bank,mat)
    drill = _practice(sc,spec,bank,mat)
    sc['East field 8'] = 1
    print('FIELD8',runners,'runners,',drill,'passing',flush=True)
