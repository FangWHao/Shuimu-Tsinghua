"""Measured additions to the two east-campus shots.

Place after the existing, per-building finish and before film_distance8.
Use only the loaded assembly and its own vegetation, lighting and glass.
"""
from math import atan, cos, sin, pi, radians

import bpy
import numpy as np
from mathutils import Matrix, Vector

from film_edu_finish import Skin, fitting, world_vertices
from film_teaching_finish146 import Joinery


def _metal(name,lo,hi,rough=.418,metal=.593):
    return fitting('146E · '+name,lo,hi,rough,metal)


def _letters(front, west):
    """Keep the six actual outlines. Refine the exposed return and finish."""
    old = front.data.materials.find('gold')
    if old<0:
        return 0
    ids = {i for f in front.data.polygons if f.material_index==old for i in f.vertices}
    transform = west.inverted() @ front.matrix_world
    inv = transform.inverted()
    mesh = front.data.copy()
    for i in ids:
        v = mesh.vertices[i]
        p = transform @ v.co
        # The previous 142 mm extrusion was made to bridge the old backing.
        # The dressed stone front is at -.017. Leave a 63 mm folded return.
        p.y = -.080 + (p.y+.119)*.523
        v.co = inv @ p
    mesh.update()
    front.data = mesh
    s = Skin(mesh.materials[old],'J06','磨砂铜字')
    grain = s.noise(s.vec('MULTIPLY',s.p,(19.2,19.2,2.68)),1.,2.1,
                    'Fine horizontal brushing on light brass',.086)
    champagne = s.mix('b2874b','d7ba7a',s.band(grain,.24,.75))
    s.tint = s.mix(s.tint,champagne,.793)
    s.rough = s.band(grain,.276,.77,.262,.359)
    s.C(s.bs,'Metallic',.787)
    s.C(s.bs,'Coat Weight',.113)
    # Keep the original material on all unrelated signs.
    slot = front.material_slots[old]
    slot.link = 'OBJECT'
    slot.material = s.finish()
    return len(ids)


def _west_blinds(sc, west, bays):
    """A few partially lowered blinds inside the actual high offices."""
    q = Joinery({
        'bronze': _metal('帘盒','514c45','847461'),
        'cord': _metal('导索','5b5756','716e6a',.685,.053),
        'slate': _metal('银灰帘','8f9592','acb3b4',.532,.168),
        'flax': _metal('麦色帘','a18c71','c8b89d',.633,.081),
    })
    total = 0
    for j,ceiling,material,n,angle in (
            (3,14.049,'slate',17,36), (4,18.089,'flax',20,46),
            (5,14.049,'slate',27,39), (6,18.089,'flax',14,31)):
        x,y = bays[j],1.179
        # Rail screwed to the slab, with a shallow metal cover and
        # the two pairs of ladder strings spanning the whole drop.
        q.box('bronze',x,y,ceiling-.048,1.584,.128,.107)
        q.box('cord',x,y-.061,ceiling-.091,1.558,.021,.018)
        for sign in (-1.,1.):
            x0 = x + sign*.523
            for off in (-.028,.028):
                q.box('cord',x0,y+off,ceiling-.096-.025*n,.006,.006,.05*n+.027)
        for i in range(n):
            q.slat(material,x,y,ceiling-.124-.05*i,1.528,.059,.0037,-radians(angle))
        q.box('bronze',x,y,ceiling-.095-.05*n,1.531,.061,.024)
        total += n
    obj = q.link(sc,'J06 · 石窗后的金属帘')
    obj.matrix_world = west
    return total


def _return(sc, south, H):
    """The return at the corner is solid in Humanities_01 and _04.

    The earlier layer dressed the piers but left a glint of the generic
    iron frame showing through two of the first bays. Fill only these
    narrow intervals. Retain the oblique view of the fins further back.
    """
    obj = sc.objects['J06 · 转角收边']
    q = H._Parts({'stone':obj.data.materials[0],'seal':obj.data.materials[1]},62816)
    length = (Vector(H._END)-Vector(H._CORNER)).length
    bay = length / max(5,round(length/3.327))
    for i in range(2):
        mid = (i+.5-.553*.543)*bay
        left, right = mid+.457*bay/2, mid+bay-.457*bay/2
        q.panels(left+.009,right-.009,H._BASE,18.088,(1,2,1,2),-.092,i+2)
    return q.link(sc,'西南角石板补齐',south)


def _locust(sc,west):
    """Link the shot's animated, high-detail pagoda-tree mesh on the lawn.

    At this elevation the tips of one crown leave the left edge of frame.
    Use the actual tree for its moving reflection and low afternoon shade.
    """
    mesh = next((o.data for o in sc.objects if o.name.startswith('原型 | ') and
                 o.get('asset')=='green_2_2'),None)
    if mesh is None:
        return False
    trunk = bpy.data.objects.new('J06 · 西侧草地国槐',mesh)
    sc.collection.objects.link(trunk)
    trunk.matrix_world = (west @ Matrix.Translation((1.739,-11.20,-.108)) @
                          Matrix.Rotation(2.98,4,'Z') @
                          Matrix.Diagonal(Vector((1.367,1.41,1.668,1.))))
    return True


def _humanities(sc):
    import film_humanities_finish as H
    if not sc.get('J06 finish'):
        return {}
    front = sc.objects['蒙民伟人文楼 · 西门 七道深窗']
    side = sc.objects['深檐、竖翼与北面架空门厅']
    west = H._axis(front,H._START,H._CORNER,True)
    south = H._axis(side,H._CORNER,H._END)
    return dict(glyph_vertices=_letters(front,west),
                slats=_west_blinds(sc,west,H._BAYS),
                stone_faces=_return(sc,south,H),
                tree=_locust(sc,west))


_NORTH = radians(1.554)
_LEVELS = (0.,4.898,9.337,13.72,18.04,22.373,26.712,31.101,35.467,39.853)


def _west_slots(west, origin, azimuth):
    """Lower the middle rail of the west windows, as in M1_00.

    The generic curtain-wall module has equal high and low panes. On this
    elevation the rail is just above the sill. The glass is a single sheet,
    so all optical attributes and glazing deflections can stay in place.
    """
    mesh = west.data
    p = (world_vertices(west)-np.asarray(origin)) @ np.asarray(Matrix.Rotation(azimuth,3,'Z'))
    slot = mesh.materials.find('iron')
    ids = np.unique([i for f in mesh.polygons if f.material_index==slot for i in f.vertices])
    x,y,z = p[ids].T
    changes = []
    for floor,ceiling in zip(_LEVELS,_LEVELS[1:]):
        low,high = floor+.346,ceiling-.423
        for a,b in ((22.658,24.572),(35.325,38.494),(40.103,40.819)):
            center = (low+high)/2.
            rail = ids[(x>a-.027)&(x<b+.027)&(np.abs(y)<.070)&(np.abs(z-center)<.027)]
            if len(rail)==8:
                changes.append((rail,low+.196*(high-low)-center))
    if len(changes)!=27:
        return 0
    mesh=mesh.copy()
    for indices,dz in changes:
        for i in indices:
            mesh.vertices[int(i)].co.z += dz
    mesh.update()
    west.data = mesh
    return len(changes)


def _corner(work):
    """Continuous glazed corner and recessed jamb, no extra vision glass.

    The return of the tower is narrow enough to read as one dark reveal
    in the photograph. Wrap the exposed brick slab edges, and retain the
    full-height glazing already present between floors.
    """
    h = _LEVELS[-1]
    for x in (40.122,40.663):
        work.box('black',x,-.078,h*.5,.072,.234,h)
        work.box('edge',x,-.198,h*.5,.065,.026,h)
    work.box('black',40.817,-.095,h*.5,.332,.202,h)
    work.box('edge',40.986,-.086,h*.5,.041,.228,h)
    for j,(a,b) in enumerate(zip(_LEVELS,_LEVELS[1:])):
        # Opaque enamel spandrel at the slab edge. The bevel wraps the
        # corner onto the 370 mm wide end return of the first south jamb.
        t = a-.422 if j else .002
        work.box('enamel',40.389,-.181,(t+a+.346)/2.,.497,.027,a+.348-t)
        work.box('enamel',40.819,-.203,(a+b)*.5,.251,.018,b-a-.035)
        work.box('enamel',41.003,.195,(a+b)*.5,.021,.348,b-a-.035)
        for z in (a+.345,b-.427):
            work.box('black',40.53,-.193,z,.83,.036,.046)
            work.box('black',41.014,.074,z,.021,.574,.046)
        for x,w in ((36.9095,3.169),(23.615,1.914)):
            # The dark reveal receives an outward-sloping sill with a
            # folded drip. It beds on the existing .346 m sill course.
            work.slat('zinc',x,-.096,a+.353,w+.014,.236,.017,.091)
            work.box('edge',x,-.208,a+.319,w+.019,.024,.061)
    work.box('enamel',40.389,-.181,h-.206,.497,.027,.409)
    # Return flange and the narrow shadow line on the adjoining stone.
    work.box('edge',27.814,-.418,h*.5,.051,.066,h)
    work.box('zinc',26.201,-.138,h+.028,3.337,.663,.061)


def _tower_offices(work):
    """Pair neighbouring roller cloth shades on individual office levels."""
    for f,panel,depth,tone in (
            (2,0,1.627,'smoke'),(2,1,1.482,'smoke'),
            (3,2,.921,'sand'),(5,1,1.384,'smoke'),(5,2,1.774,'smoke'),
            (6,0,1.013,'sand'),(8,1,.917,'smoke'),(8,2,1.183,'smoke')):
        x = 35.325+(panel+.5)*3.169/3.
        c = _LEVELS[f+1]-.254
        work.box('edge',x,.282,c-.042,1.048,.134,.096)
        work.box(tone,x,.238,c-.035-depth*.5,1.033,.012,depth)
        work.box('edge',x,.238,c-.035-depth,1.049,.041,.039)


def _vent(sc, materials):
    """One low louvred housing and a short, folded supply duct.

    In the shot this is the clear eastern end of the print works. Keep
    it below the view of the name pier and clear of the old patched
    channel, drain baskets and existing bank of extract fans.
    """
    q = Joinery(materials)
    # Curbed penetration under the box with a resilient seat and metal hem.
    q.box('tar',0.,0.,.011,1.863,1.481,.025)
    q.box('base',0.,0.,.114,1.518,1.087,.192)
    q.box('edge',0.,0.,.216,1.557,1.126,.061)
    q.box('black',0.,0.,.253,1.435,1.068,.047)
    q.box('coat',0.,0.,.573,1.532,1.139,.612)
    q.box('edge',0.,0.,.873,1.587,1.197,.049)
    q.box('zinc',0.,0.,.906,1.612,1.222,.026)
    q.box('black',.221,-.568,.579,.912,.041,.491)
    for i in range(6):
        q.slat('edge',.221,-.611,.373+i*.083,.909,.112,.017,-.409)
    q.box('edge',-.493,-.573,.574,.399,.041,.499)
    q.box('coat',-.493,-.591,.574,.351,.024,.441)
    q.box('black',-.598,-.613,.568,.034,.039,.145)
    for s in (-1.,1.):
        q.box('edge',s*.668,-.092,.932,.043,1.037,.036)
    # Horizontal duct over two sleepers. The far elbow turns back into
    # a second, independently flashed roof sleeve.
    for x in (1.383,3.405):
        q.box('tar',x,0.,.012,.487,1.155,.027)
        q.box('base',x,0.,.132,.26,.869,.221)
        q.box('edge',x,0.,.252,.314,.81,.046)
        q.box('black',x,0.,.277,.305,.678,.027)
    q.box('tar',4.884,0.,.012,1.115,1.242,.028)
    q.box('base',4.884,0.,.094,.847,.971,.152)
    q.box('edge',4.884,0.,.173,.892,1.016,.048)
    q.box('coat',2.533,0.,.492,3.612,.671,.421)
    for x in (.855,1.774,2.664,3.524,4.336):
        q.box('edge',x,0.,.492,.033,.713,.473)
        q.box('zinc',x,0.,.725,.042,.725,.027)
    # The elliptical elbow ends in the curb at z=.162. It cannot protrude
    # through the roof or leave a gap at the top edge of the curb.
    rings=[]
    for t in np.linspace(0.,pi*.5,8):
        ring=[]
        for y,r in ((-.3355,.338),(.3355,.338),(.3355,.759),(-.3355,.759)):
            ring.append((4.336+r*sin(t),y,.162+(r-.2185)*cos(t)))
        rings.append(ring)
    q.loft('coat',rings)
    q.box('zinc',4.884,0.,.204,.506,.734,.077)
    return q.link(sc,'J07 · 印刷厂东部风管与消声箱',(588.537,406.518,21.805),.02878)


def _bicycle(sc,spec):
    """Use the linked, already pedalling actor. Do not redirect the source.

    The 4.84 m service road is straight here. Its north edge runs from
    (621,396.1538) to (717.72,398.88). A westbound rider stays 1.35 m
    inside that edge. The existing walker uses the opposite, south edge.
    """
    import motion
    old = sc.objects.get('002 • 单车 · 至善路')
    if not old or len(old.children)!=6 or not old.get('m/s'):
        return False
    root = bpy.data.objects.new('J07 · 南楼前往西骑行',None)
    sc.collection.objects.link(root)
    root.scale = old.scale.copy()
    root['m/s'] = old['m/s']
    def attach(src,parent):
        for child in src.children:
            part = child.copy()
            part.name = 'J07 · 骑行 | '+child.name.rsplit(' | ',1)[-1]
            part.parent = parent
            sc.collection.objects.link(part)
            attach(child,part)
    attach(old,root)
    a = atan((398.88-396.1538)/(717.72-621.))
    root.rotation_euler.z = pi/2.+a
    root.location.z = .0703
    frames = np.array([-4.,124.])
    x = 644.85-(frames-60.)*root['m/s']*cos(a)/24.
    y = 394.805+(x-621.)*sin(a)/cos(a)
    motion.plot(root,frames+spec['start'],{('location',0):x,('location',1):y})
    return True


def _north(sc,spec):
    west = sc.objects['蒙民伟 · 北楼题名与南楼分缝']
    origin = west.location + Matrix.Rotation(_NORTH,3,'Z') @ Vector((-35.043,0.,0.))
    azimuth = _NORTH-pi/2.
    rails = _west_slots(west,origin,azimuth)
    materials = {
        'enamel': _metal('蓝黑釉面','192f3d','364e5c',.166,.668),
        'edge': _metal('氧化铝','4e5252','6f7373'),
        'black': _metal('黑色胶条','191a1d','292d30',.566,.014),
        'zinc': _metal('压边镀锌板','87837c','aca99f',.396,.611),
        'smoke': _metal('烟灰卷帘','808888','a4a5a0',.688,.017),
        'sand': _metal('沙色卷帘','9b8d75','b5aa93',.664,.037),
        'base': _metal('支座砂浆','757374','93908c',.73,.029),
        'tar': _metal('卷材附加层','383338','494746',.816,.0),
        'coat': _metal('磨砂风道外壳','767976','a0a098',.447,.327)}
    q = Joinery(materials)
    _corner(q)
    _tower_offices(q)
    wall = q.link(sc,'J07 · 南楼转角与窗台收边',origin,azimuth)
    plant = _vent(sc,materials)
    return dict(rails=rails, bike=_bicycle(sc,spec),
                metal_faces=len(wall.data.polygons)+len(plant.data.polygons))


def add(sc,cam,spec):
    key = spec.get('key')
    tasks = {'J06': _humanities, 'J07': lambda scene: _north(scene,spec)}
    if key not in tasks or sc.get('teaching_east146'):
        return
    report = tasks[key](sc)
    sc['teaching_east146'] = key
    print('TEACHING EAST146',key,report,flush=True)
