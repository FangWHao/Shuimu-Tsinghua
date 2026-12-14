"""The Mechanical Engineering Building, south door, M01 only.

This runs between the ground interludes and film_distance8. Dimensions are
relative to the projecting wall, z=0 at the threshold. The front and autumn
photographs supplied with this shot inform the joinery, not the lighting.
The two principal inscriptions are actual raised geometry. Only the tiny
etchings on the secondary metal plates use measured photographic luminance.
"""
from math import cos, sin, radians, pi
from pathlib import Path
from random import Random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from film_edu_finish import Parts, Skin, fitting, world_vertices
from palette import rgb


ANGLE = radians(3.397)
AXIS = Matrix.Rotation(ANGLE, 3, 'Z')
PIVOT = Vector((-231.02, -107.617, 1.118)) + AXIS @ Vector((-8.265, -26.732, 0.))
PHOTO = Path(__file__).resolve().parents[1] / 'refs' / 'energy149' / 'front.png'
DECK = .071 - 1.118
RISE = -DECK / 9.
LOWER = -3.*RISE
BLACK_X = -2.652


class Work(Parts):
    """Mouldings, extruded profiles, unbroken rails and shaped stone treads."""
    def loft(self, tag, loops):
        prev = None
        for row in loops:
            ring = [self.vertex(np.array(p)) for p in row]
            if prev is not None:
                for j in range(len(ring)):
                    self.face(tag, [prev[j-1], prev[j], ring[j], ring[j-1]])
            else:
                self.face(tag, ring[::-1])
            prev = ring
        self.face(tag, prev)

    def rod(self, tag, a, b, r, n=10):
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        u = axis.orthogonal().normalized()*r
        v = axis.cross(u)
        ends = [u*cos(i*2*pi/n) + v*sin(i*2*pi/n) for i in range(n)]
        self.loft(tag, [[p+t for t in ends] for p in (a,b)])

    def beam(self, tag, a, b, w, d):
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        u = Vector((0.,1.,0.))
        v = axis.cross(u).normalized()
        self.loft(tag, [[p+u*(d*i)+v*(w*j) for i,j in
                         ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))] for p in (a,b)])

    def pane(self, tag, x, y, z, w, h):
        self.face(tag,[self.vertex(np.array((x+i*w,y,z+j*h))) for i,j in
                       ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))])

    def build(self, sc, label):
        obj = self.link(sc, 'M01 · '+label, PIVOT, ANGLE)
        # Use the same metre-based UV origin as the old brick triangles.
        me = obj.data
        p = np.empty((len(me.vertices),3),np.float32)
        me.vertices.foreach_get('co',p.ravel())
        idx = np.empty(len(me.loops),np.int32)
        me.loops.foreach_get('vertex_index',idx)
        count = np.empty(len(me.polygons),np.int32)
        normals = np.empty((len(count),3),np.float32)
        me.polygons.foreach_get('normal', normals.ravel())
        me.polygons.foreach_get('loop_total', count)
        x,y,z = (p[idx]+(-8.265,-26.732,1.118)).T
        normals = np.repeat(normals, count, axis=0)
        side = np.argmax(np.abs(normals),axis=1)
        sign = np.sign(normals[np.arange(len(idx)),side])
        u = np.where(side==0,sign*y,np.where(side==1,-sign*x,x))
        v = np.where(side==2,sign*y,z)
        uv = me.uv_layers.new(name='Metric UV',do_init=False)
        uv.data.foreach_set('uv',np.column_stack((u,v)).astype('f4').ravel())
        me.update()
        return obj


def _local(obj):
    return (world_vertices(obj)-np.asarray(PIVOT)) @ np.asarray(AXIS)


def _patina(tag, lo, hi, r, metal=0.):
    return fitting('机工馆 · '+tag,lo,hi,r,metal)


def _mineral(key, role):
    """Extend the existing PBR. Never use the facade photograph as masonry."""
    s = Skin(bpy.data.materials[key], 'M01', role)
    v, b = s.vec, s.band
    flow = s.noise(v('MULTIPLY',s.p,(4.83,4.83,.581)),1.,2.45,'Rinsed edges',.173)
    if key == 'qingbrick':
        # Integral displacement of all three maps keeps the running bond
        # and the scanned recessed joints aligned across the old outer wall.
        field = s.noise(s.p,.403,2.4,'Repointing campaigns',.37)
        factor = b(field,.415,.583)
        for old in list(s.n.ns):
            if old.type!='TEX_IMAGE' or not old.image or not old.image.name.startswith('red_brick_03'):
                continue
            tex = old.outputs[0]
            ports = [link.to_socket for link in tex.links]
            alt = s.N('TexImage',0,0,'Fired grey brick · second patch')
            alt.image = old.image
            s.C(alt,'Vector',v('ADD',s.up(old,'Vector'),(.4,6./14.,0.)))
            mixed = s.mix(tex,alt.outputs[0],factor)
            for port in ports:
                s.n.links.new(mixed,port)
        col = s.mult(s.tint,(1.263,1.224,1.303))
        col = s.mix(col,'757471',.096)
        col = s.mult(col,b(flow,.296,.727,.802,1.073))
        s.tint = s.mult(col,b(s.z,1.2,2.09,.728,1.))
        s.rough = s.mix(s.rough,b(flow,.311,.683,.781,.569),.283)
    else:
        rough = s.scalar('rough_concrete',1.594)
        col = s.mult(s.tint,b(rough,.297,.653,.748,1.287),.724)
        col = s.mult(col,b(flow,.24,.701,.824,1.073))
        col = s.mult(col,b(s.z,.089,.584,.693,1.))
        if role == '踏步':
            # The central stones and their nosings have been polished by feet.
            x,y,_ = s.split(v('SUBTRACT',s.p,tuple(PIVOT)))
            lateral = s.math('ABSOLUTE',s.math('MULTIPLY_ADD',x,cos(ANGLE),
                                              s.math('MULTIPLY',y,sin(ANGLE))))
            passers = b(lateral,.438,1.845,1.,0.)
            up = b(s.split(s.geo.outputs['Normal'])[2],.57,.991)
            polish = s.math('MULTIPLY',passers,up)
            col = s.mult(col,b(polish,0.,1.,.91,1.062))
            s.rough = s.mix(s.rough,b(rough,.26,.692,.329,.583),polish)
        if role == '柱础':
            col = s.mix(col,'d5cab5',.321)
        s.tint = col
        s.bump(rough,.225,.0041,'Stone grain')
    return s.finish()


def _enamel():
    s = Skin(_patina('旧蓝漆','52717d','839c9c',.372,.119),'M01','门扇')
    grain = s.noise(s.p,53.,2.3,'Oxidised brushed finish')
    patina = s.noise(s.vec('MULTIPLY',s.p,(17.2,17.2,2.06)),1.,3.1,'Paint runs')
    s.tint = s.mult(s.tint,s.band(patina,.283,.692,.719,1.157))
    s.rough = s.band(grain,.293,.705,.277,.568)
    s.bump(grain,.187,.0018)
    s.C(s.bs,'Coat Weight',.107)
    return s.finish()


def _glass():
    s = Skin(bpy.data.materials['glazing'],'M01','旧窗')
    dust = s.noise(s.vec('MULTIPLY',s.p,(9.15,9.15,.884)),1.,2.15,'Glazing wash')
    uneven = s.noise(s.p,2.409,2.16,'Rolled sheet glass')
    s.bump(uneven,.213,.006)
    s.tint = s.mult(s.tint,s.mix((.722,.799,.819),(.979,.957,.863),s.island))
    s.rough = s.mix(s.rough,s.band(dust,.327,.72,.041,.158),.427)
    sh = next(n for n in s.n.ns if n.type=='MIX_SHADER')
    seed = s.math('MULTIPLY_ADD',s.island,.63,
                  s.math('MULTIPLY',s.N('ObjectInfo',0,0).outputs['Random'],.37))
    s.C(sh,0,s.math('MULTIPLY',s.up(sh,0),s.band(seed,.126,.88,1.042,1.817),limit=True))
    return s.finish()


def _upright():
    # These are individual upright units. The wall's stretcher texture
    # would draw horizontal mortar courses across each narrow brick.
    s = Skin(_patina('窗头丁砖','555457','777675',.696),'M01','立砌')
    grain = s.noise(s.p,54.,2.72,'Rough fired surface')
    s.tint = s.mult(s.tint,s.band(s.island,0.,1.,.674,1.121))
    s.tint = s.mult(s.tint,s.band(grain,.298,.719,.737,1.183))
    s.bump(grain,.174,.006)
    return s.finish()


def _materials():
    mats = {
        'wall': _mineral('qingbrick','青砖'),
        'upright': _upright(),
        'dress': _mineral('warmGranite','柱础'),
        'stair': _mineral('warmGranite','踏步'),
        'cream': _mineral('limestone','檐口'),
        'door': _enamel(),
        'glass': _glass(),
        'lining': _patina('门套阴线','1f3035','415762',.461,.18),
        'bead': _patina('门扇压条','778995','97afa9',.315,.33),
        'black': _patina('黑漆牌','0d0e0f','19191a',.31,.108),
        'gold': _patina('锻铜字','c5af80','eee0b7',.327,.41),
        'etch': _patina('门额墨','211e1c','2f2a27',.708),
        'copper': _patina('铜框','5a4025','967342',.277,.72),
        'brass': _patina('旧黄铜','7e5829','ad8b50',.344,.696),
        'silver': _patina('不锈钢','848484','b4b0a9',.372,.678),
        'zinc': _patina('滴水包边','887d6c','aba596',.371,.521),
        'trim': _patina('墙砖边','696564','878685',.684),
        'rust': _patina('陶饰','713126','a94834',.644),
        'seal': _patina('风化胶条','1c1b19','393631',.674),
        'joint': _patina('阶石缝','57504a','7a7061',.864),
        'nickel': bpy.data.materials['nickel'], 'walnut': bpy.data.materials['agedoak'],
        'hand': bpy.data.materials['wood'], 'room': bpy.data.materials['plaster'],
        'iron': bpy.data.materials['iron'], 'stone': bpy.data.materials['warmGranite'],
        'shade': _patina('内帘','908471','bea789',.772),
        'cord': _patina('帘绳','655d52','918774',.781),
        'sash': _patina('红棕窗梃','56372a','855445',.422,.118),
    }
    return mats


def _adapt(fac, mats):
    """Surgery on the measured ReedRoad mesh, leaving its old text intact.

    The source groups are consecutive and disconnected (engineering.front
    and engineering.casing). Check both their bounds and material labels
    before removing the generic steps, doors and floating sign blanks.
    """
    mesh = fac.data.copy()
    p = _local(fac)
    if (len(p)!=17746 or abs(p[852,2])>.002 or
            abs(p[2772:5900,1].min()+1.521)>.003 or
            abs(p[6054:8678,0].min()+3.3355)>.003):
        raise RuntimeError('Unexpected Machine facade. Check ReedRoad before recutting the entrance.')
    labels = np.empty(len(p),object)
    for f in mesh.polygons:
        labels[list(f.vertices)] = mesh.materials[f.material_index].name
    if not (np.all(labels[2772:5900]=='ink') and np.all(labels[6054:8678]=='brasswood')):
        raise RuntimeError('Machine lettering does not match the recorded outlines')
    discard = np.zeros(len(p),bool)
    discard[:460] = True
    discard[468:588] = True
    discard[6046:8902] = True
    # Retain the original eight Chinese department glyphs, and replace the
    # abbreviated English legend below them with the full department name.
    word = np.arange(6054,8678)[p[6054:8678,2]>1.857]
    discard[word] = False
    p[word,0] = BLACK_X + (p[word,0]+2.769)*.872
    p[word,1] = -.274 + (p[word,1]+.371)*.883
    p[word,2] = 1.783 + (p[word,2]-1.946)*1.018
    # Restore the three upper stair rises between the columns. The original
    # block plinth was too high and the shafts too short. Keep all turned
    # mouldings and their corner normals.
    for base,side in ((852,-1.), (1628,1.)):
        end = base+776
        p[base:end,0] += side*.087
        p[base:base+16,2] = np.interp(p[base:base+16,2],(0.,1.2995,1.4205),
                                    (LOWER-.004,.487,.608))
        z = p[base+16:end-16,2]
        z[:] = np.interp(z,(1.392,1.54,3.69,3.935),(.58,.728,3.52,3.765))
        p[end-16:end,2] -= .17
        p[end-8:end,2] = np.where(p[end-8:end,2]<0.,LOWER-.005,p[end-8:end,2])
    p[2404:6046,2] -= .17
    # Name in the original artwork is 機械工程館, laid out right to left.
    # Place the cut characters onto the new flush stone insert.
    p[2772:5900,1] -= .019
    p[2772:5900,2] = 4.272 + (p[2772:5900,2]-4.272)*1.047
    inv = fac.matrix_world.inverted()
    dest = p @ np.asarray(AXIS).T + np.asarray(PIVOT)
    coords = dest @ np.asarray(inv.to_3x3()).T + np.asarray(inv.translation)
    mesh.vertices.foreach_set('co',coords.astype('f4').ravel())
    keys = {key:mesh.materials.find(key) for key in ('qingbrick','limestone','ink','brasswood')}
    for key, target in (('qingbrick','wall'),('limestone','cream'),('ink','etch'),('brasswood','gold')):
        mesh.materials[keys[key]] = mats[target]
    idx = len(mesh.materials)
    mesh.materials.append(mats['dress'])
    for face in mesh.polygons:
        if 852 <= face.vertices[0] < 2772 and mesh.materials[face.material_index].name=='warmGranite':
            face.material_index = idx
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[int(i)] for i in np.flatnonzero(discard)],context='VERTS')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    fac.data = mesh
    return len(word)


def _steps(q):
    """Broad fan of six exterior risers and the three between column bases."""
    rng = Random(77131)
    for j in range(9):
        if j<6:
            d = 3.84 - .356*j
            w = 7.196 - .598*j
        else:
            d = 1.508 - .345*(j-6)
            w = 2.394 - .008*(j-6)
        z = DECK + (j+1)*RISE
        # Each stone has its own nosing. Continuous bedding behind the
        # vertical joints stops light leaking between the slabs.
        q.box('joint',0.,-d*.5+.026,z-.063,w-.056,d-.052,.108)
        if j==0:
            q.box('joint',0.,-d*.5+.018,DECK-.013,w-.056,d-.036,.036)
        cuts = [-w/2.]
        if j<6:
            n = round(w/1.137)
            cuts.extend(-w/2.+i*w/n+rng.uniform(-.152,.152) for i in range(1,n))
        elif j==6:
            cuts.append(.206)
        cuts.append(w/2.)
        for left,right in zip(cuts,cuts[1:]):
            x0, x1 = left+.003, right-.003
            y = -d+rng.uniform(-.0024,.0024)
            h = z + (rng.uniform(-.0013,.0012) if j<5 else 0.)
            # The front edge of the stone has a small eased arris and a
            # recessed drip. The last millimetres die into the bedding.
            end = -.029 if j==8 else -.014
            cross = [(y+.021,h-RISE-(.013 if j==0 else .003)),(y+.021,h-.049),
                     (y+.004,h-.042),(y,h-.036),(y,h-.009),
                     (y+.011,h),(end,h),(end,h-RISE-.003)]
            q.loft('stair',[[(x,b,c) for b,c in reversed(cross)] for x in (x0,x1)])
    # Inner casing returns are visible below the original sill.
    for s in (-1.,1.):
        q.box('dress',s*1.51,-.515,LOWER+.251,.598,.708,.508)
        q.box('dress',s*1.51,-1.189,LOWER+.042,.717,.709,.091)
        q.box('joint',s*1.51,-1.19,.483,.672,.674,.017)
        q.box('cream',s*1.51,-1.19,.615,.613,.604,.038)
        # Cap the slight gap between each pilaster and the column head.
        q.box('cream',s*1.51,-1.189,3.726,.527,.524,.103)
    q.box('joint',0.,-.01,-.023,2.312,.073,.042)
    q.box('silver',0.,.025,.005,2.166,.127,.013)
    q.box('seal',0.,.022,.012,2.08,.029,.003)


def _entrance(q):
    # Steel-framed painted doors. Keep the centre open, with a slight
    # difference between the two stop angles as in the front photograph.
    for side, angle in ((-1.,88.4),(1.,91.3)):
        x = side*1.084
        q.box('lining',x,.095,1.638,.126,.234,3.277)
        q.box('door',x,-.013,1.632,.123,.043,3.266)
        q.box('bead',x+side*.043,-.036,1.61,.023,.014,3.173)
        q.box('seal',x-side*.061,.016,1.205,.019,.026,2.403)
        for z in (.279,1.172,2.141):
            q.rod('nickel',(side*1.021,-.045,z-.047),(side*1.021,-.045,z+.047),.016)
        t = radians(side*angle)
        q.basis((side*1.021,-.043,0.),(cos(t),sin(t)))
        centre = -side*.503
        for sign in (-1.,1.):
            u=centre+sign*.456
            q.box('door',u,0.,1.204,.101,.083,2.361)
            q.box('bead',u+sign*.031,-.041,1.207,.019,.017,2.329)
        for z,h in ((.109,.168),(.571,.117),(1.439,.093),(2.245,.276)):
            q.box('door',centre,0.,z,.848,.082,h)
        q.box('lining',centre,0.,.353,.847,.057,.346)
        for v in (-1.,1.):
            q.box('door',centre,v*.033,.353,.729,.018,.261)
            q.box('silver',centre,v*.046,.097,.846,.009,.092)
        for bottom,top in ((.619,1.395),(1.483,2.116)):
            q.pane('glass',centre,.003,(bottom+top)/2,.837,top-bottom)
            for s in (-1.,1.):
                q.box('lining',centre+s*.408,-.024,(bottom+top)/2,.027,.043,top-bottom)
            for z in (bottom,top):
                q.box('bead',centre,-.032,z,.824,.029,.027)
        for v in (-1.,1.):
            x = -side*.837
            for z in (.861,1.533):
                q.rod('lining',(x,v*.04,z),(x,v*.061,z),.036)
                q.rod('nickel',(x,v*.041,z),(x,v*.107,z),.014)
            q.rod('nickel',(x,v*.106,.829),(x,v*.106,1.561),.016,12)
        q.box('lining',-side*.195,.059,2.288,.286,.064,.057)
        # Hydraulic return arm pivoted back onto the fixed head.
        end = Vector((side*1.021,-.043,0.)) + Matrix.Rotation(t,3,'Z') @ Vector((-side*.222,.064,2.314))
        q.basis((0.,0.,0.),(1.,0.))
        knee=(side*.789,-.191,2.368)
        q.rod('silver',end,knee,.011)
        q.rod('lining',knee,(side*.728,.036,2.423),.012)
    # Two grilles with crossing diagonals and central horizontal/vertical
    # tracery, clearly visible through the last second of the push-in.
    q.box('door',0.,.058,2.462,2.263,.188,.133)
    q.box('lining',0.,-.044,2.419,2.18,.027,.024)
    q.box('door',0.,.073,3.197,2.274,.197,.108)
    q.box('door',0.,.062,2.829,.107,.172,.657)
    for s in (-1.,1.):
        x = s*.538
        q.pane('glass',x,.093,2.834,.979,.626)
        for i in (-1.,1.):
            q.beam('bead',(x-i*.491,.021,2.515),(x+i*.491,.021,3.15),.028,.029)
        q.box('door',x,.015,2.834,.029,.054,.632)
        q.box('door',x,.015,2.834,.983,.054,.028)
        q.rod('bead',(x,-.029,2.834),(x,.021,2.834),.025)
    q.box('trim',0.,.145,3.439,2.282,.309,.397)
    for i in range(27):
        q.box('upright',(i-13)*.0844,-.009,3.441,.078,.032,.381)
    # The inscription is cut from the source's right-to-left calligraphy.
    # Its front face sits just above a separate stone tablet with two joints.
    q.box('dress',0.,-1.507,4.272,2.031,.031,.367)
    for side in (-1.,1.):
        q.box('trim',side*1.017,-1.507,4.272,.009,.017,.367)
    q.box('cream',0.,-1.584,4.043,3.522,.163,.074)
    q.box('cream',0.,-1.631,4.506,3.409,.307,.071)
    q.box('zinc',0.,-1.765,4.706,3.797,.059,.027)
    q.box('cream',0.,-.783,4.712,3.712,1.571,.038)
    for j in range(23):
        q.box('dress',(j-11)*.143,-1.615,4.553,.064,.139,.058)


def _stair_hall(q):
    """Reinstate only the visible portion of the original central timber stair.

    The street stage omits the interior group but has the real stairwell
    void. These dimensions follow engineering.central, including the 267 mm
    setback of the main slab from the door.
    """
    y0 = 3.104+.267
    h, d, w = 4.701/28, 8.294/28, 2.971
    for j in range(28):
        y,z = y0+j*d,(j+1)*h
        q.box('walnut',0.,y+.5*d,z-.022,w,d+.039,.044)
        q.box('hand',0.,y+.014,z-.5*h,w-.015,.032,h)
        q.box('copper',0.,y+.013,z+.001,w-.219,.039,.004)
        if j%2==0:
            for s in (-1.,1.):
                q.rod('walnut',(s*1.42,y+.097,z-.011),(s*1.42,y+.097,z+.939),.028)
    for side in (-1.,1.):
        x = side*1.417
        q.rod('hand',(x,y0+.028,.982),(x,y0+8.306,5.684),.054,12)
        q.box('walnut',x,y0+.119,.675,.137,.138,1.035)
        q.rod('copper',(x,y0+.119,1.151),(x,y0+.119,1.195),.089)
        q.box('room',side*1.575,y0+4.114,2.25,.175,8.305,4.501)
        q.box('room',side*3.524,6.213,2.253,.216,11.845,4.506)
        q.box('walnut',side*3.406,5.9,.508,.031,11.199,1.016)
    q.box('room',0.,12.19,4.179,8.015,.161,8.36)
    q.box('seal',0.,1.225,.008,2.35,1.431,.018)
    for i in range(31):
        q.box('lining',0.,.634+i*.039,.017,2.319,.012,.005)
    q.box('walnut',0.,2.908,5.592,3.168,.112,.106)
    for j in range(17):
        q.box('hand',(j-8)*.185,2.908,5.131,.037,.044,.866)


def _caption(sc, mats):
    # The English text is real type at cap height, not upsampled lettering.
    font = Path('C:/Windows/Fonts/timesbd.ttf')
    curve = bpy.data.curves.new('M01 · 院系英文名','FONT')
    if font.is_file():
        curve.font = bpy.data.fonts.load(str(font),check_existing=True)
    curve.body = 'Department of Energy and Power Engineering'
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.resolution_u = 3
    curve.extrude = .027
    curve.materials.append(mats['gold'])
    text = bpy.data.objects.new('M01 · 能源与动力工程系英文',curve)
    sc.collection.objects.link(text)
    text.location = PIVOT + AXIS @ Vector((BLACK_X,-.263,1.625))
    text.rotation_euler = (AXIS @ Matrix.Rotation(pi*.5,3,'X')).to_euler()
    bpy.context.view_layer.update()
    local = np.asarray(text.bound_box)
    width = np.ptp(local[:,0])
    text.scale = (.986/width,.061/np.ptp(local[:,1]),.085)
    return text


def _etching(photo, key, tone):
    """Drive metal engraving only with luminance inside the plaque margins.

    No invented awards or dates. The plate edges, wall, relief and primary
    signs are modelled. Speculars continue to respond to the moving sun.
    """
    style = {
        'gold': ('553e21','c7a064',.022,.182,.574),
        'dark': ('2f251f','a48a59',.012,.134,.532),
        'silver': ('404449','a1a39f',.027,.145,.651),
        'green': ('182c29','ae9e73',.058,.233,.361),
    }
    a,b,lo,hi,met = style[tone]
    s = Skin(_patina(key,a,b,.367,met),'M01','蚀刻')
    uv = s.N('UVMap',0,0,'Etched inset')
    uv.uv_map = 'M01 engraving'
    tex = s.N('TexImage',0,0,'Reference marks only')
    tex.image = photo
    tex.extension = 'CLIP'
    s.C(tex,'Vector',uv.outputs[0])
    mono = s.N('RGBToBW',0,0,'Luminance of original engraving')
    s.C(mono,'Color',tex.outputs[0])
    mask = s.band(mono.outputs[0],lo,hi)
    s.tint = s.mix(a,b,mask)
    s.rough = s.band(mask,0.,1.,.327,.486)
    s.bump(mask,.24,.0016)
    return s.finish()


def _plates(sc,q,mats):
    # Thin secondary plaques are much too small to transcribe reliably.
    # Coordinates measured in the supplied 1920 x 650 image. Tuple order:
    # bottom left, bottom right, top right, top left.
    first = (
        ('dark', ((1106,530),(1149,530),(1147,512),(1104,512))),
        ('dark', ((1103,506),(1145,506),(1143,488),(1102,488))),
        ('gold', ((1101,480),(1142,480),(1140,463),(1099,463))),
        ('gold', ((1099,454),(1139,454),(1137,438),(1098,438))),
    )
    second = (
        ('silver',((1244,531),(1279,531),(1276,512),(1241,512))),
        ('silver',((1238,504),(1272,504),(1270,488),(1236,488))),
        ('silver',((1233,480),(1267,480),(1265,462),(1231,462))),
        ('gold',((1229,454),(1263,454),(1260,438),(1227,438))),
        ('green',((1228,428),(1255,428),(1253,415),(1226,415))),
    )
    photo = bpy.data.images.load(str(PHOTO),check_existing=True)
    if tuple(photo.size)!=(1920,650):
        raise ValueError('Expected the supplied full-width front reference')
    styles = ('gold','dark','silver','green')
    inks = [_etching(photo,'小牌 · '+style,style) for style in styles]
    verts,loops,coords,slots = [],[],[],[]

    def panel(x,y,z,w,h,source):
        tone,quad = source
        rim = 'brass' if tone=='gold' else 'silver' if tone=='silver' else 'copper'
        q.box('seal',x,y-.014,z,w-.026,.042,h-.031)
        q.box(rim,x,y-.042,z,w,.035,h)
        for a in (-1.,1.):
            for b in (-1.,1.):
                u,v = x+a*(w/2-.021),z+b*(h/2-.023)
                q.rod(rim,(u,y-.057,v),(u,y-.067,v),.007,8)
        loops.append(tuple(range(len(verts),len(verts)+4)))
        verts.extend((x+i*(w-.028),y-.0607,z+j*(h-.026)) for i,j in
                     ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)))
        coords.extend((u/1920.,1.-v/650.) for u,v in quad)
        slots.append(styles.index(tone))

    for j,source in enumerate(first):
        panel(2.652,-.193,.438+j*.466,.866,.396,source)
    # The generic second column stood across the actual window. Move it
    # past the return and the rainwater pipe, onto the narrower brick pier.
    for j,source in enumerate(second):
        panel(5.841,.267,.444+j*.479,.657 if j!=4 else .56,.389 if j!=4 else .316,source)
    panel(-5.832,.267,.804,.682,.364,('gold',((660,501),(695,501),(694,486),(661,486))))
    mesh=bpy.data.meshes.new('M01 · 侧挂牌刻面')
    mesh.from_pydata(verts,[],loops)
    for mat in inks:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.asarray(slots,dtype=np.int32))
    mesh.uv_layers.new(name='M01 engraving').data.foreach_set('uv',np.asarray(coords,dtype='f4').ravel())
    mesh.update()
    obj=bpy.data.objects.new(mesh.name,mesh)
    sc.collection.objects.link(obj)
    obj.location = PIVOT
    obj.rotation_euler.z = ANGLE

    # Enamel board, brass pins and the original raised Chinese glyphs.
    q.box('seal',BLACK_X,-.202,1.714,1.09,.046,.457)
    q.box('black',BLACK_X,-.238,1.714,1.162,.047,.509)
    for side in (-1.,1.):
        for end in (-1.,1.):
            x,z=BLACK_X+side*.544,1.714+end*.22
            q.rod('brass',(x,-.261,z),(x,-.268,z),.009,10)
    _caption(sc,mats)


def _window_bank(sc, q, mats):
    """Replace materials on measured front window instances, never on the kit."""
    panes = 0
    variants = {}
    for ob in list(sc.objects):
        asset = ob.get('asset','')
        if (ob.type!='MESH' or ob.hide_render or ob.data.edges or
                'size' not in ob.data.attributes or 'rot' not in ob.data.attributes):
            continue
        if asset == 'studylantern':
            p = _local(ob)
            ix = np.flatnonzero((np.abs(np.abs(p[:,0])-2.574)<.005)&(np.abs(p[:,1]+.289)<.005))
            if not len(ix):
                continue
            mesh = ob.data.copy()
            for i in ix:
                sign = 1. if p[i,0]>0 else -1.
                xyz = PIVOT+AXIS @ Vector((sign*2.652,-.191,2.277))
                mesh.vertices[int(i)].co = ob.matrix_world.inverted() @ xyz
            mesh.update()
            ob.data = mesh
            continue
        if not asset.startswith('sash1930_'):
            continue
        proto = next((o for o in sc.objects if o.type=='MESH' and o.get('asset')==asset
                      and o.data.polygons),None)
        if proto is None:
            continue
        local = _local(ob)
        chosen = []
        for i, (x,y,z) in enumerate(local):
            if abs(x)>16.95 or abs(y)>.279 or y<-.005:
                continue
            chosen.append(i)
            if asset not in variants:
                data = proto.data.copy()
                for k,mat in enumerate(data.materials):
                    if mat.name == 'glazing':
                        data.materials[k] = mats['glass']
                    elif mat.name in ('agedoak','paint_50473c'):
                        data.materials[k] = mats['sash']
                variants[asset] = data
            win = bpy.data.objects.new('M01 · 铜搭扣窗',variants[asset])
            sc.collection.objects.link(win)
            win.location = ob.matrix_world @ ob.data.vertices[i].co
            win.rotation_euler = ob.data.attributes['rot'].data[i].vector[:]
            win.scale = ob.data.attributes['size'].data[i].vector[:]
            w,_,h = win.scale
            head = z + h*.5
            # Soldier course and weather-beaten lower drip. The top pair
            # of openings has only 314 mm clear between rows.
            row = .167 if abs(x)<1.5 else .198
            n = round((w+.136)/.085)
            for j in range(n):
                q.box('upright',x+(j-(n-1)*.5)*.085,y-.007,head+row*.5+.013,
                      .079,.032,row)
            q.box('trim',x,y-.061,z-.5*h-.035,w+.119,.24,.045)
            if abs(x)<8.:
                for s in (-1.,1.):
                    q.box('lining',x+s*(w*.5-.028),y-.014,z,.023,.034,h-.032)
                    q.box('copper',x+s*.021,y-.027,z-.071,
                          .034,.038,.126)
                q.box('sash',x,y-.015,z+.273*h,w,.051,.051)
                # A hinged inner vent at the same divisions as the sash.
                if 4.<abs(x)<4.3 and z<2.:
                    for dx in (-.209,.209):
                        q.box('sash',x+dx,y-.041,z+.168*h,.023,.032,.191*h)
                    q.box('sash',x,y-.044,z+.073*h,.438,.035,.03)
                    q.box('sash',x,y-.044,z+.26*h,.438,.035,.03)
                    q.box('copper',x,y-.068,z+.079*h,.081,.025,.028)
            panes += 1
        if chosen:
            cloud = ob.data.copy()
            bm = bmesh.new()
            bm.from_mesh(cloud)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm,geom=[bm.verts[i] for i in chosen],context='VERTS')
            bm.to_mesh(cloud)
            bm.free()
            cloud.update()
            ob.data = cloud
            if not cloud.vertices:
                ob.hide_render = True
    # Shadows and a few different pulls behind the south windows. Keep the
    # original embroidered curtains at the right first-floor bay.
    for x, y, top, w, count in ((-4.149,.414,3.32,.832,21),
                                (-6.748,.69,3.288,1.074,14),
                                (.713,.431,9.666,.88,23),
                                (-.713,.431,9.666,.88,20)):
        q.box('trim',x,y,top,w+.151,.181,.096)
        for s in (-1.,1.):
            q.box('lining',x+s*(w*.5+.034),y-.1,top,.044,.142,.066)
            q.box('cord',x+s*w*.366,y-.019,top-count*.022-.018,.007,.005,count*.044+.042)
        for j in range(count):
            z = top-.065-j*.044
            q.loft('shade',[[(u,y+a,z+b) for a,b in
                    ((-.024,.014),(.024,-.019),(.024,-.015),(-.024,.018))]
                    for u in (x-.5*w,x+.5*w)])
        q.box('trim',x,y,top-.044*count-.036,w,.06,.022)
    q.box('shade',4.069,.0885,2.765,.169,.002,.138)
    return panes


def _piers(q):
    for side in (-1.,1.):
        # Grey-brick pilasters carry the wall lamps and the two banks of
        # plates. The old board fixings otherwise stop in front of the wall.
        x = side*2.652
        q.box('wall',x,-.083,4.901,1.062,.22,9.607)
        q.box('wall',side*3.13,-.112,4.917,.128,.188,9.601)
        q.box('stone',x,-.118,-.481,1.081,.317,1.269)
        for z in (-.307,-.702):
            q.box('joint',x,-.277,z,1.079,.006,.012)
        q.box('stone',x,-.123,.127,1.13,.377,.074)
        q.box('iron',x,-.199,2.277,.151,.028,.171)

        # Three narrow terracotta flutes with a stepped cream stop. The
        # red relief at the parapet uses the existing fired-clay panels.
        u=side*3.104
        q.box('dress',u,-.25,9.601,.458,.141,.094)
        for i in (-1,0,1):
            q.box('rust',u+i*.096,-.276,8.875,.058,.061,1.366)
        q.box('rust',u,-.277,8.186,.265,.042,.052)
        q.box('rust',u,-.28,9.936,.713,.043,.189)
        # The corner return runs from the pilaster down to the stone base.
        q.box('zinc',side*3.182,-.197,4.784,.019,.042,9.231)
    for x,w,n in ((-4.083,.481,2),(0.,1.556,6),(4.083,.481,2)):
        q.box('rust',x,-.201,10.876,w,.023,.184)
        for j in range(n):
            u=x+(j+.5-n*.5)*w/n
            cx=w/n*.432
            a=(u-cx,-.224,10.876)
            for k in range(1,13):
                t=k/12.
                b=(u+cx*(2.*t-1.),-.224,10.876+.051*sin(2.*pi*t))
                q.rod('rust',a,b,.021,6)
                a=b


def add(sc, cam, spec):
    if spec.get('key')!='M01' or sc.get('energy_facade149'):
        return
    fac = next(o for o in sc.objects if o.name.startswith('机械工程馆 | 外墙'))
    mats = _materials()
    word = _adapt(fac,mats)
    q = Work(mats)
    _steps(q)
    _piers(q)
    _entrance(q)
    _plates(sc,q,mats)
    panes = _window_bank(sc,q,mats)
    front = q.build(sc,'青砖门廊、侧牌与九级石阶')
    inside = Work({k:mats[k] for k in ('walnut','hand','room','copper','seal','lining')})
    _stair_hall(inside)
    hall = inside.build(sc,'从门内可见的木梯')
    sc['energy_facade149'] = True
    print('M01 FACADE',word,'department outline vertices;',panes,'sashes;',
          len(front.data.polygons),'exterior;',len(hall.data.polygons),'timber hall',flush=True)
