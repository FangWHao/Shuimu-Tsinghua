"""Local corrections for the reflecting pool, Main Building and final flight.

Run after the shot's existing interludes and before film_distance8. No
camera, wind, flag, leaf, water-animation or flight channels are edited.
"""
from math import cos, pi, radians, sin
import bpy
import numpy as np
from mathutils import Matrix, Vector
from film_chamber8 import Skin
from film_inside import Detail


def _bind(ob, names, edit, tag):
    """Change only the specified slots on this set piece."""
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    slots = ob.data.materials
    for i,source in enumerate(list(slots)):
        if source and source.name in names:
            mat = source.copy()
            mat.name = tag+' · '+source.name
            s = Skin(mat)
            edit(s,source.name)
            s.arrange()
            slots[i] = mat


def _base(s):
    p = s.bs.inputs['Base Color']
    return s.upstream(s.bs,'Base Color') if p.is_linked else tuple(p.default_value)


def _opal(s,key):
    # The original fixtures have both a clear outer shell and an opaque
    # warm core. Mottled dust settles above the shoulder of each globe.
    b,m = s.band,s.math
    n = s.split(s.p.node.outputs['Normal'])[2]
    dust = s.noise(s.p,9.84,2.4,'Weathered opal crown',.19)
    bloom = m('MULTIPLY',b(n,.14,.87),b(dust,.27,.79,.063,.74))
    tone = s.mult(_base(s),(.828,.791,.751),bloom)
    s.set('Base Color',s.mix(tone,(.731,.741,.706),.162))
    s.set('Roughness',b(dust,.246,.768,.321,.571))
    s.set('Coat Weight',b(n,-.83,.79,.089,.031))


def _pool(sc):
    # The nine solid support sleeves from the submerged bed ended at
    # 439 mm. This covered the original nickel nozzles and pierced the
    # 433 mm water sheet. Seat each between its foot (279–291 mm) and
    # head (382–403 mm), preserving the actual outlet and all nine axes.
    floor = sc.objects['镜池 | 水下深灰花岗岩板']
    stone = sc.objects['镜池 | 溢流槽与池壁']
    me = floor.data
    sleeve = me.materials.find('aqua_303633_pooljoint')
    ids = {j for f in me.polygons if f.material_index==sleeve for j in f.vertices}
    phi = radians(1.939)
    local = Matrix.Rotation(-phi,3,'Z')
    locations = {}
    for i in ids:
        v = me.vertices[i].co
        p = local @ v
        xy = round(p.x/2.88), round(p.y/2.88)
        assert abs(p.x-xy[0]*2.88)<.091 and abs(p.y-xy[1]*2.88)<.091
        assert min(abs(p.z-.322),abs(p.z-.439))<1e-4
        v.z = .286 if p.z<.38 else .394
        locations.setdefault(xy,set()).add(round(v.z,3))
    assert len(locations)==9 and all(len(h)==2 for h in locations.values())
    me.update()
    # Match the existing six lower flange bolts. A flat washer catches
    # only a small highlight through the water, below the original lip.
    d = Detail('E01 · 喷口法兰垫圈和螺栓',floor.location,phi)
    for i,j in sorted(locations):
        for k in range(6):
            a = k*pi/3
            pos = (i*2.88+.109*cos(a), j*2.88+.109*sin(a), .4024)
            d.spindle('steel',pos,(0,0,1),[(0,.0127),(.0021,.0127),(.0033,.0113)],12)
            d.spindle('nickel',pos,(0,0,1),[(.003,.0085),(.008,.0085),(.009,.007)],6)
    d.finish(sc)

    def patina(s,key):
        # Dilute mineral deposit and a wider specular lobe at the waterline.
        b,m = s.band,s.math
        grain = s.noise(s.p,37.1,2.75,'Oxide on submerged metal',.27)
        d = b(s.split(s.p)[2],.391,.423,.67,.251)
        film = m('MULTIPLY',d,b(grain,.26,.72,.183,.832))
        s.set('Base Color',s.mult(_base(s),(.43,.543,.569),film))
        s.set('Roughness',m('MULTIPLY_ADD',film,.17,b(grain,.22,.74,.218,.357)))
    _bind(stone,{'nickel'},patina,'镜池')
    _bind(sc.objects['原型 | 主楼 | 五球庭院灯'],
          {'paint_e2d6aa','paint_e4d8ac'},_opal,'镜池')
    print('POOL146',len(ids),'vertices on',len(locations),'submerged sockets',flush=True)


_STEP = 'step146'
_ORIGIN = (372.84,-74.23,.10)
_YAW = radians(1.644)


def _noses(stairs):
    """Record the real slab ends and front edges, including staggered joints."""
    me = stairs.data
    to_stair = Matrix.Rotation(-_YAW,4,'Z') @ Matrix.Translation(-Vector(_ORIGIN)) @ stairs.matrix_world
    data = np.zeros((len(me.loops),3),np.float32)
    top = me.materials.find('mainext_tread')
    front = me.materials.find('mainext_riser')
    counts = [0,0]
    for f in me.polygons:
        if f.material_index not in (top,front):
            continue
        n = to_stair.to_3x3() @ f.normal
        horizontal = f.material_index==top
        if (horizontal and n.z<.996) or (not horizontal and n.y>-.996):
            continue
        pts = [to_stair @ me.vertices[j].co for j in f.vertices]
        x0,x1 = min(p.x for p in pts),max(p.x for p in pts)
        y0 = min(p.y for p in pts)
        low = min(p.z for p in pts)
        if x1-x0<.14:
            continue
        age = .19+.79*((sin(x0*1.617+y0*7.309+low*4.277)*1739.4)%1.)
        for j,p in zip(f.loop_indices,pts):
            data[j] = (2*(p.x-x0)/(x1-x0)-1., p.y-y0 if horizontal else p.z-low, age)
        counts[int(horizontal)] += 1
    assert min(counts)>800
    layer = me.attributes.new(_STEP,'FLOAT_VECTOR','CORNER')
    layer.data.foreach_set('vector',data.ravel())
    me.update()
    return counts


def _stair_surface(s,key):
    """Worn noses below the three doors, darker joints at the stair cheeks."""
    b,m = s.band,s.math
    original = _base(s)
    rough = s.upstream(s.bs,'Roughness')
    v = s.vec('SUBTRACT',s.p,_ORIGIN)
    x = s.vec('DOT_PRODUCT',v,(cos(_YAW),sin(_YAW),0.)).node.outputs['Value']
    x = m('ABSOLUTE',x)
    y = s.vec('DOT_PRODUCT',v,(-sin(_YAW),cos(_YAW),0.)).node.outputs['Value']
    z = s.split(v)[2]
    if key=='mainext_column':
        grime = s.noise(s.vec('MULTIPLY',s.p,(2.51,2.51,.39)),1.,3.,'Marble grain below the canopy',.178)
        base = m('MULTIPLY',b(z,3.894,4.69,.87,0.),b(grime,.19,.711,.27,1.))
        s.set('Base Color',s.mult(original,(.761,.742,.718),base))
        s.set('Coat Roughness',b(grime,.25,.716,.241,.418))
        s.set('Roughness',m('MULTIPLY_ADD',base,.089,rough))
        return
    layer = s.N('Attribute',0,0,'Tread and riser coordinates, metres')
    layer.attribute_name = _STEP
    u,d,age = s.split(layer.outputs['Vector'])
    real = b(age,.023,.132)
    butt = b(m('ABSOLUTE',u),.843,1.)
    scuff = s.noise(s.p,2.46,2.87,'Passing shoes',.27)
    run = s.noise(s.vec('MULTIPLY',s.p,(1.09,.24,.38)),1.,3.63,'Differential drying',.336)
    # The main approaches spread apart across the lower flight. Keep the
    # central route softer than the two outside the paired doors.
    offset = m('SUBTRACT',x,b(y,-14.02,-28.38,4.157,9.359))
    paths = m('MAXIMUM',b(x,.436,3.83,.68,0.),
              b(m('ABSOLUTE',offset),.117,4.68,1.,0.))
    traffic = m('MULTIPLY',paths,b(run,.272,.74,.23,.92))
    grime = m('MULTIPLY',real,m('MAXIMUM',b(x,21.65,24.97,0.,.89),
             m('MULTIPLY',butt,b(age,.19,.977,.222,.689))))
    grime = m('MULTIPLY',grime,b(scuff,.186,.771,.367,1.))
    col = s.mult(original,(.678,.664,.633),grime)
    if key=='mainext_tread':
        tip = b(d,.058,.364,1.,.16)
        polish = m('MULTIPLY',real,m('MULTIPLY',tip,traffic))
        col = s.mult(col,(1.135,1.142,1.153),polish)
        s.set('Roughness',m('MAXIMUM',.282,m('MULTIPLY_ADD',polish,-.194,rough)))
        s.set('Coat Weight',m('MULTIPLY',polish,.106))
        s.set('Coat Roughness',b(scuff,.29,.701,.266,.423))
    else:
        tide = m('MULTIPLY',real,b(d,.008,.082,.794,.0))
        damp = m('MULTIPLY',tide,b(run,.277,.719,.273,.89))
        col = s.mult(col,(.681,.694,.701),damp)
        s.set('Roughness',m('MULTIPLY_ADD',damp,.08,rough))
    s.set('Base Color',col)


def _forecourt(sc):
    stairs = sc.objects['台基 | 前廊与礼仪大阶梯']
    poles = sc.objects['主楼广场 | 低栏与界石']
    counts = _noses(stairs)
    _bind(stairs,{'mainext_tread','mainext_riser','mainext_column'},_stair_surface,'台基')
    # The west rank of bare flagpoles crosses the lower part of this shot.
    # Recover its actual feet and halyard height from the existing tubes.
    local = Matrix.Rotation(-_YAW,4,'Z') @ Matrix.Translation(-Vector(_ORIGIN)) @ poles.matrix_world
    me = poles.data
    shaft = me.materials.find('nickel')
    vertices = {i for f in me.polygons if f.material_index==shaft for i in f.vertices}
    groups = {}
    for i in vertices:
        v = local @ me.vertices[i].co
        if v.x<0. and abs(v.y+62.437)<.067:
            groups.setdefault(round(v.x/3.542),[]).append(v)
    d = Detail('E02 · 广场杆座与系绳羊角',_ORIGIN,_YAW)
    for points in groups.values():
        bottom = min(p.z for p in points)
        foot = [p for p in points if p.z-bottom<.0005]
        v = sum(foot,Vector())/len(foot)
        x,y,z = v.x,v.y,bottom-.579
        # The foot sits fractionally below paver level. Leave the concrete
        # base intact and set a brushed annulus around the tube above it.
        d.spindle('steel',(x,y,z),(0,0,1),
                  [(.457,.11),(.462,.12),(.482,.12),(.491,.102),(.506,.088)],20)
        d.spindle('nickel',(x,y,z),(0,0,1),
                  [(.611,.081),(.629,.081),(.647,.064),(.649,.052)],20)
        for side in (-1.,1.):
            d.box('steel',(x+.043,y,z+1.318+side*.063),(.044,.066,.044))
        d.box('steel',(x+.073,y,z+1.318),(.024,.038,.182))
        for side in (-1.,1.):
            d.rod('steel',(x+.077,y,z+1.318+side*.048),
                  (x+.097,y,z+1.318+side*.133),.009)
    assert len(groups)>=5
    d.finish(sc,.0017)

    def brushed(s,key):
        nap = s.noise(s.vec('MULTIPLY',s.p,(3.,3.,.49)),1.,2.83,'Brushed steel',.21)
        original = _base(s)
        stain = s.band(s.split(s.p)[2],.69,2.336,.644,.015)
        s.set('Base Color',s.mult(original,(.751,.735,.711),stain))
        s.set('Roughness',s.math('MULTIPLY_ADD',stain,.098,s.band(nap,.27,.73,.194,.32)))
    _bind(poles,{'nickel'},brushed,'广场')
    print('STEPS146',counts,'risers and treads, pole sockets',len(groups),flush=True)


_SLOPE = 'drain146'


def _weather_map(roof):
    """Project the shoulders of existing metal aprons down their actual rake.

    At this camera height each tile is about a pixel across. Use continuous
    wetting over several metres and leave the individually fired tiles alone.
    """
    me = roof.data
    p = np.empty((len(me.vertices),3),np.float32)
    me.vertices.foreach_get('co',p.ravel())
    runoff = np.zeros((len(p),3),np.float32)
    # Leave the short southwest return as built. It passes behind the lower
    # edge of the title. Blend the treatment out across the hip in local
    # metres so there is no travelling matte or frame-dependent lighting.
    runoff[:,2] = np.maximum(np.clip((p[:,0]+25.)/8.,0.,1.),
                             np.clip((p[:,1]+1.)/9.,0.,1.))
    flashing = me.materials.find('flashing')
    gutters = set()
    count = 0
    for f in me.polygons:
        if f.material_index!=flashing:
            continue
        n = f.normal
        if n.z>.996 and f.area>4.:
            gutters.add(round(f.center.z,3))
            continue
        # 686 × 928 mm vent aprons and 1296 × 1626 mm access covers.
        if not (.83<n.z<.987 and (.626<f.area<.647 or 2.08<f.area<2.13)):
            continue
        c = f.center
        if c.x<-25. and c.y<-1.:
            continue
        count += 1
        idx = np.flatnonzero((abs(p[:,0]-c.x)<14.) & (abs(p[:,1]-c.y)<14.) &
                             (p[:,2]<c.z+.28) & (p[:,2]>c.z-5.96))
        dx,dy,dz = (p[idx]-np.asarray(c)).T
        slope = (n.x*n.x+n.y*n.y)**.5
        along = (dx*n.x+dy*n.y)/slope
        across = abs(dx*n.y-dy*n.x)/slope
        # Exclude neighbouring roofs below the same vent in plan.
        plane = abs(along*slope+n.z*dz)
        breadth = .647 if f.area>1. else .343
        width = .311+.045*np.maximum(along,0.)
        wet = np.exp(-((across-breadth)/width)**2)
        decay = np.clip((along+.19)/.83,0.,1.)*np.clip((11.94-along)/10.68,0.,1.)
        wet *= decay*np.clip((.257-plane)/.134,0.,1.)
        runoff[idx,0] = np.maximum(runoff[idx,0],wet)
    for z in gutters:
        dz = p[:,2]-z
        skirt = np.clip((1.24-dz)/1.18,0.,1.) * np.clip((dz+.124)/.144,0.,1.)
        runoff[:,1] = np.maximum(runoff[:,1],skirt)
    runoff[:,:2] *= runoff[:,2,None]
    assert count>=6 and len(gutters)>=2 and np.count_nonzero(runoff[:,0]>.3)>1000
    layer = me.attributes.new(_SLOPE,'FLOAT_VECTOR','POINT')
    layer.data.foreach_set('vector',runoff.ravel())
    me.update()
    print('PITCH146',count,'aprons at',len(gutters),'eaves levels, vertices',
          np.count_nonzero(runoff[:,0]>.3),np.count_nonzero(runoff[:,1]>.3),flush=True)


def _slates(s,key):
    b,m = s.band,s.math
    v = s.N('Attribute',0,0,'Downhill distance from field flashings')
    v.attribute_name = _SLOPE
    strip,eave,_ = s.split(v.outputs['Vector'])
    exposed = s.noise(s.p,.291,3.23,'Long drying gradients',.177)
    pot = s.noise(s.p,.746,2.5,'Drying at ridge returns',.22)
    wet = m('MULTIPLY',strip,b(pot,.227,.733,.447,1.))
    rim = m('MULTIPLY',eave,b(exposed,.271,.72,.107,.811))
    dose = m('MAXIMUM',wet,rim)
    col = s.mult(_base(s),(.588,.643,.646),dose)
    s.set('Base Color',col)
    rough = s.upstream(s.bs,'Roughness')
    s.set('Roughness',m('MAXIMUM',.348,m('MULTIPLY_ADD',wet,-.163,rough)))


def _flight(sc):
    roof = sc.objects['陶瓦 | 新水利馆 | 主体 | 楼板与交通核']
    _weather_map(roof)
    _bind(roof,{'fired_grey'+str(i) for i in range(5)},_slates,'水利馆')

    def zinc(s,key):
        field = s.N('Attribute',0,0,'Exposed roof wings')
        field.attribute_name = _SLOPE
        amount = s.split(field.outputs['Vector'])[2]
        wipe = s.noise(s.p,.752,3.27,'Worn galvanized seams',.271)
        s.set('Base Color',s.mult(_base(s),s.band(wipe,.27,.749,.889,1.077),amount))
        old = s.upstream(s.bs,'Roughness')
        change = s.math('SUBTRACT',s.band(wipe,.239,.723,.327,.514),old)
        s.set('Roughness',s.math('MULTIPLY_ADD',amount,change,old))
    _bind(roof,{'flashing','tin_aged'},zinc,'水利馆')


def add(sc,cam,spec):
    fn = {'E01':_pool, 'E02':_forecourt, 'F01':_flight}.get(spec['key'])
    if fn and not sc.get('evening146'):
        fn(sc)
        sc['evening146'] = spec['key']
