"""Final, in-memory dressing for L03 (Zijing halls) and L04 (Zijingyuan).

Refs under refs/research/examinations: aptZ6, aptZY1, aptZY4 and zidorm7.
The paired dormers are visible in the night view. Exact placement is
inferred on the two adjacent raised end bays with clear roof surfaces.
Dining-hall references under refs/foodcourt: 00_00, 07_01, 20_01, 143_01.
All generated parts use metric coordinates on the actual building axes.
"""
from math import acos, atan2, cos, pi, sin
from random import Random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

from palette import Nodes, rgb
from surface import Surface


_Z = Vector((0.,0.,1.))
_SHEET = 'Zijing sheet courses'
_PANE = 'Zijing glazing units'
_RAILS = 'Zijing rail positions'


def _drop(mesh, remove):
    """Retire just the superseded patches on this shot's working mesh."""
    if remove:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in remove], context='FACES')
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()


def _slot(mesh, table):
    for i,mat in enumerate(mesh.materials):
        if mat.name in table:
            mesh.materials[i] = table[mat.name]


class _Skin(Surface):
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.n = Nodes(self.mat)
        self.C,self.N = self.n.conn,self.n.node
        self.out = self.N('OutputMaterial',0,0)
        self.bs = self.N('BsdfPrincipled',0,0,name)
        self.C(self.out,0,self.bs.outputs[0])
        self.geo = self.N('NewGeometry',0,0,'Metric surface')
        self.p = self.geo.outputs['Position']
        self.nor = None

    def attr(self, key):
        node = self.N('Attribute',0,0,key)
        node.attribute_name = key
        return self.split(node.outputs['Vector'])

    def unit(self, x, y, z):
        xyz = self.N('CombineXYZ',0,0)
        for i,val in enumerate((x,y,z)):
            self.C(xyz,i,val)
        return xyz.outputs[0]

    def variation(self, x, y, seed):
        n = self.N('TexWhiteNoise',0,0,'Individual units')
        self.C(n,0,self.unit(self.math('FLOOR',x),self.math('FLOOR',y),self.math('ROUND',seed)))
        return n.outputs[0]

    def finish(self, colour, rough, metal=0., level=.39):
        self.C(self.bs,'Base Color',rgb(colour) if isinstance(colour,str) else colour)
        self.C(self.bs,'Metallic',metal)
        self.C(self.bs,'Roughness',rough)
        self.C(self.bs,'Specular IOR Level',level)
        if self.nor is not None:
            self.C(self.bs,'Normal',self.nor)
        self.arrange()
        return self.mat

    def fold(self):
        """One colour per real folded sheet, mineral wash down the slope."""
        m,n,b = self.math,self.noise,self.band
        u,v,key = self.attr(_SHEET)
        panel = self.variation(u,0.,key)
        # u is measured in sheets. v is zero at the eave, one at the ridge.
        lane = self.unit(m('MULTIPLY',u,2.72),m('MULTIPLY',v,1.85),key)
        oxide = n(self.p,.183,4,'Oxide colour drift',.16)
        wash = n(lane,1.,3.2,'Rain on inclined sheets',.214)
        speckle = n(self.p,3.87,2,'Dulled enamel')
        col = self.mix('6a3031','964841',b(oxide,.277,.712))
        col = self.mult(col,b(panel,.03,.97,.908,1.106))
        col = self.mult(col,b(wash,.269,.744,.936,1.045))
        col = self.mult(col,b(speckle,.217,.789,.959,1.054))
        wet = m('MULTIPLY',b(v,.014,.158,.22,0.),b(wash,.29,.694,.28,1.))
        col = self.mult(col,m('SUBTRACT',1.,wet))
        # Just enough oil-canning to catch daylight between the folded edges.
        self.bump(n(lane,.394,2,'Shallow waviness'),.18,.0057)
        return self.finish(col,b(speckle,.247,.763,.447,.657),.156,.33)

    def rendercoat(self, a, b, contrast=.105):
        v,n,r = self.vec,self.noise,self.band
        mineral = n(self.p,.34,3.5,'Facade repairs',.27)
        runoff = n(v('MULTIPLY',self.p,(1.8,1.8,.179)),.955,3,'Rain tracks',.14)
        grit = n(self.p,14.8,2.43,'Surface grain')
        shade = self.mix(a,b,r(mineral,.245,.74))
        shade = self.mult(shade,r(runoff,.38,.717,1.012,1.-contrast))
        shade = self.mult(shade,r(grit,.226,.794,.947,1.049))
        self.bump(grit,.19,.00133)
        return self.finish(shade,r(grit,.19,.71,.576,.81),level=.27)

    def ceramic(self, angle):
        """Tie tile colour and sill wash to the modelled 102 x 107 mm grid."""
        m,b,n = self.math,self.band,self.noise
        x,y,z = self.split(self.N('TexCoord',0,0).outputs['Object'])
        x0 = m('MULTIPLY_ADD',x,cos(angle),m('MULTIPLY',y,sin(angle)))
        x1 = m('SUBTRACT',x0,1.38)
        side = m('SIGN',x1)
        u = m('MULTIPLY_ADD',side,-6.502,x1)
        col = m('MULTIPLY_ADD',u,1/.102,.0045/.102)
        row = m('MULTIPLY_ADD',z,1/.107,-.1055/.107)
        lot = self.variation(col,row,side)
        tile = self.mix('909695','9fa4a1',lot)
        patch = n(self.p,.49,3,'Ceramic batches',.143)
        tile = self.mult(tile,b(patch,.24,.76,.946,1.056))
        # Corner deposits only below the actual projecting window sills.
        w = m('ABSOLUTE',m('MULTIPLY_ADD',side,-.891936,u))
        runoff = b(m('ABSOLUTE',m('SUBTRACT',w,.931)),.015,.123,1.,0.)
        down = m('FLOORED_MODULO',m('SUBTRACT',.984,z),2.449)
        drip = m('MULTIPLY',runoff,b(down,.016,.652,.156,0.))
        tile = self.mult(tile,m('SUBTRACT',1.,drip))
        grain = n(self.p,12.,2,'Glaze')
        self.bump(grain,.16,.00073)
        return self.finish(tile,b(grain,.23,.73,.398,.657),.011,.338)

    def curtain(self):
        """Fold shadows and vertical wear on the flexible entry strips."""
        v,n,b = self.vec,self.noise,self.band
        stripe = n(v('MULTIPLY',self.p,(8.7,8.7,.312)),1.,2.2,'Soft folds')
        colour = self.mix('88242c','ae3940',b(stripe,.24,.734))
        colour = self.mult(colour,b(self.split(self.p)[2],.85,1.46,.785,1.))
        self.bump(stripe,.27,.021)
        self.C(self.bs,'Sheen Weight',.094)
        return self.finish(colour,.722,.021,.287)

    def glass(self, tower=False, apartment=False):
        """Two-sided optical sheet. Retain the modelled rooms and blinds."""
        m,n,b = self.math,self.noise,self.band
        seed = self.geo.outputs['Random Per Island']
        if apartment:
            instance = self.N('ObjectInfo',0,0).outputs['Random']
            seed = m('FRACT',m('MULTIPLY_ADD',instance,5.137,seed))
        else:
            u,local,key = self.attr(_PANE)
            a,mid,end = self.attr(_RAILS)
            v = m('ADD',b(local,0.,a),m('ADD',b(local,a,mid),b(local,mid,end)))
            seed = self.variation(u,v,key)
            # Bow each independent sheet slightly at the sealed perimeter.
            def bow(x):
                k = m('FRACT',x)
                return m('MULTIPLY',k,m('SUBTRACT',1.,k))
            self.bump(m('MULTIPLY',bow(u),bow(v)),.74,.016)
        self.bump(n(self.p,.761,2.32,'Reflected ripples',.19),.38,.0051)
        grime = n(self.vec('MULTIPLY',self.p,(6.,6.,.95)),.97,2,'Washed glass')
        fres = self.thin(1.515)
        weight = b(seed,0.,1.,.087,.143) if tower else b(seed,0.,1.,.019,.067)
        reflection = m('MULTIPLY_ADD',fres,1.835,weight,limit=True)
        shadow = self.N('LightPath',0,0).outputs['Is Shadow Ray']
        reflection = m('MULTIPLY',reflection,m('SUBTRACT',1.,shadow))
        tr = self.N('BsdfTransparent',0,0,'Behind the windows')
        self.C(tr,0,self.mix((.692,.813,.871),(.861,.93,.974),seed))
        mix = self.N('MixShader',0,0)
        self.C(mix,0,reflection)
        self.C(mix,1,tr.outputs[0])
        self.C(mix,2,self.bs.outputs[0])
        self.C(self.out,0,mix.outputs[0])
        return self.finish(self.mix('ccdce2','edf3fa',seed),b(grime,.24,.811,.035,.082),1.)


class _Detail:
    """Batched, local-space trim and built-up sheet-metal assemblies."""
    def __init__(self, table):
        self.verts,self.faces,self.labels = [],[],[]
        self.table = table
        self.slots = {k:i for i,k in enumerate(table)}

    def prism(self, key, pts, extrusion):
        # The given loop runs counterclockwise as seen from its exposed side.
        i = len(self.verts)
        n = len(pts)
        self.verts.extend(pts)
        self.verts.extend(p+extrusion for p in pts)
        self.faces.extend([tuple(range(i,i+n)),tuple(reversed(range(i+n,i+2*n)))])
        for j in range(n):
            p,r = i+j,i+(j+1)%n
            self.faces.append((p,p+n,r+n,r))
        self.labels.extend([self.slots[key]]*(n+2))

    def beam(self, key, p, q, width, height):
        d = (q-p).normalized()
        left = _Z.cross(d)
        if left.length<.0001:
            left = Vector((1.,0.,0.))
        left.normalize()
        up = d.cross(left)*(.5*height)
        left *= .5*width
        self.prism(key,[p-left-up,p-left+up,p+left+up,p+left-up],q-p)

    def box(self, key, x,y,z, w,d,h):
        p = Vector((x-w/2,y,z))
        self.beam(key,p,p+Vector((w,0.,0.)),d,h)

    def pane(self, key, corners):
        i = len(self.verts)
        self.verts.extend(corners)
        self.faces.append(tuple(range(i,len(self.verts))))
        self.labels.append(self.slots[key])

    def link(self, sc, name, frame=None, bevel=0.):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        for mat in self.table.values():
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',np.asarray(self.labels,np.int32))
        mesh.update()
        ob = bpy.data.objects.new(name,mesh)
        sc.collection.objects.link(ob)
        if frame is not None:
            ob.matrix_world = frame
        if bevel:
            mod = ob.modifiers.new('Folded edges','BEVEL')
            mod.width = bevel
            mod.limit_method = 'ANGLE'
            mod.segments = 1
        return ob


def _dormer(q, points):
    """Small paired roof lights with valleys intersecting the measured pitch."""
    a,b,c,d = points
    xaxis = (b-a).normalized()
    inward = _Z.cross(xaxis)
    slope = (c.z-a.z)/(((d+c)-(a+b))*.5).dot(inward)
    centre = (a+b)*.5 + 1.323*(inward+slope*_Z)
    def at(x,y,z):
        return centre+x*xaxis+y*inward+z*_Z
    def across(key, u, v, y, z, depth, height):
        q.beam(key,at(u,y,z),at(v,y,z),depth,height)
    # Solid, flashed apron. The double sash sits slightly behind its cheeks.
    across('lead',-.98,.98,-.093,.092,.374,.133)
    across('render',-.888,.888,.084,.178,.211,.272)
    across('window',-.537,.537,.074,.735,.092,.914)
    for x in (-.511,0.,.511):
        q.beam('frame',at(x,-.006,.27),at(x,-.006,1.207),.059,.079)
    for z in (.287,1.185):
        across('frame',-.538,.538,-.011,z,.105,.078)
    across('lip',-.613,.613,-.058,.249,.208,.07)
    across('render',-.89,.89,.08,1.246,.225,.154)
    q.prism('render',[at(-.88,-.024,1.302),at(.88,-.024,1.302),
                      at(0.,-.024,1.694)],inward*.179)
    for s in (-1.,1.):
        across('render',s*.701-.181,s*.701+.181,.084,.762,.228,1.062)
        # The rear edge of each cheek follows the slope of the main roof.
        eave = 1.31
        ridge = 1.74
        edge,peak = eave/slope,ridge/slope
        side = [at(s*.882,.164,.011),at(s*.882,edge+.15,eave),at(s*.882,.164,eave)]
        q.prism('render',side if s>0 else side[::-1],-s*xaxis*.111)
        skin = [at(0.,-.25,ridge),at(s*1.019,-.25,eave),
                at(s*1.019,edge+.18,eave),at(0.,peak+.18,ridge)]
        q.prism('head',skin if s>0 else skin[::-1],-.078*_Z)
        q.beam('lip',skin[0]-.05*_Z,skin[1]-.05*_Z,.122,.128)
        q.beam('lead',at(s*1.013,-.257,eave),at(s*1.013,edge,eave),.094,.081)
        q.beam('lead',at(s*1.026,edge,eave+.061),at(0.,peak,ridge+.061),.169,.062)
        q.beam('lead',at(s*.919,-.138,.06),at(s*.919,edge,eave+.057),.152,.071)
    q.beam('head',at(0.,-.284,1.762),at(0.,ridge/slope,1.762),.158,.085)


def _roof_facets(ob, mats, dormers, no):
    mesh = ob.data
    # The packed stage carries two competing seam sets (.398 m and .58 m).
    # The latter includes the rolled caps and real ridge intersections.
    names = [m.name for m in mesh.materials]
    duplicate = [p.index for p in mesh.polygons if names[p.material_index]=='紫荆 | 卷边']
    _drop(mesh,duplicate)
    active = [p for p in mesh.polygons if names[p.material_index].startswith('紫荆 | 氧化铁红')]
    assert active and len(active)%5==0
    values = np.zeros((len(mesh.loops),3),np.float32)
    seed = Random(991*no)
    for i,face in enumerate(active):
        points = [ob.matrix_world @ mesh.vertices[j].co for j in face.vertices]
        a,b,c,d = points
        assert min(c.z,d.z)>max(a.z,b.z)
        count = max(1,round((c-d).length/.58))
        k = seed.uniform(.5,63.)
        values[list(face.loop_indices)] = [(0.,0.,k),(count,0.,k),(count,1.,k),(0.,1.,k)]
        if no in (5,6) and i in (2,7) and c.z>25.9:
            _dormer(dormers,points)
    attr = mesh.attributes.new(_SHEET,'FLOAT_VECTOR','CORNER')
    attr.data.foreach_set('vector',values.ravel())
    _slot(mesh,{name:mats['red'] for name in names if name.startswith('紫荆 | 氧化铁红')})
    _slot(mesh,{'paint_d6d6cc':mats['render'],'whitepanel':mats['porcelain'],
                '紫荆 | 阴缝':mats['seam'],'window':mats['window'],'window3':mats['window']})
    mesh.update()
    return len(active),len(duplicate)


def _apartments(sc):
    def skin(title):
        return _Skin('L03 · '+title)
    mats = {
        'red':skin('氧化铁红折板').fold(),
        'head':skin('小窗坡顶').finish('833a39',.471,.208),
        'seam':skin('直立锁边嵌缝').finish('613434',.564,.24),
        'roll':skin('折板卷边').finish('85453f',.399,.39),
        'lead':skin('压边与泛水').finish('79706a',.492,.515),
        'lip':skin('滴水槽').finish('a7a49b',.451,.477),
        'frame':skin('深色窗框').finish('333a3d',.351,.423),
        'window':skin('山墙窗玻璃').finish('33424e',.118,.624),
        'render':skin('浅灰山墙').rendercoat('c3c4be','d7d6cc',.132),
        'porcelain':skin('外挑边带').rendercoat('c5c2b9','d6d4cc'),
        'balcony':skin('开间外墙').rendercoat('c1c1b8','d1d3cd',.091),
        'sash':skin('斜窗与阳台玻璃').glass(apartment=True),
    }
    dormers = _Detail(mats)
    counts = np.zeros(4,dtype=int)
    for ob in list(bpy.data.objects):
        if ob.type!='MESH' or not ob.data.polygons:
            continue
        if ob.name.startswith('紫荆 ') and ob.name[3:5].isdigit() and int(ob.name[3:5])<=7:
            if '架空层、外窗与错进式坡屋面' in ob.name:
                counts[:2] += _roof_facets(ob,mats,dormers,int(ob.name[3:5]))
            elif '立边咬合与屋脊排气' in ob.name:
                # The old random sheet overlays are superseded by a colour per
                # plate on the actual roof, with no extra surface for rays to hit.
                mesh = ob.data
                names = [m.name for m in mesh.materials]
                sheets = [p.index for p in mesh.polygons
                          if names[p.material_index].startswith('紫荆 | 氧化铁红')]
                counts[2] += len(sheets)
                _drop(mesh,sheets)
                _slot(mesh,{'紫荆 | 阴缝':mats['seam'],'紫荆 | 卷边':mats['roll']})
        elif ob.get('asset','').startswith('zjU_'):
            _slot(ob.data,{'glazing':mats['sash'], 'paint_cccec6':mats['balcony'],
                           'paint_32393b':mats['frame']})
            counts[3] += 1
    dormers.link(sc,'L03 · 双坡老虎窗与泛水',bevel=.005)
    print('L03 roof facets, retired rib faces, overlays, bay prototypes',
          counts.tolist(),len(dormers.faces),'new faces',flush=True)


def _map_windows(mesh, curved):
    """Follow each real transparent sheet across its true dividers."""
    attrs = np.zeros((len(mesh.loops),3),np.float32)
    rails = np.zeros_like(attrs)
    names = [m.name for m in mesh.materials]
    rng = Random(33819 if curved else 6123)
    count = 0
    for face in mesh.polygons:
        if names[face.material_index]!='vehglass':
            continue
        corners = [mesh.vertices[i].co for i in face.vertices]
        along = _Z.cross(face.normal).normalized()
        xx,zz = [p.dot(along) for p in corners],[p.z for p in corners]
        width,height = max(xx)-min(xx),max(zz)-min(zz)
        if min(width,height)<.08:
            continue
        if curved:
            nx = 2 if min(zz)<4. else 3
            breaks = (.618,) if min(zz)<4. else (.5,)
        elif width>6:
            nx = 6
            breaks = (.268,.738) if height>3. else ()
        else:
            nx = 2
            breaks = (.471,) if width<2. else ()
        # The pane corner attributes are linearly interpolated. Keep the
        # vertical coordinate in fractions of clear height and rescale each
        # unequal row in the shader through the original frame boundaries.
        key = rng.randrange(1,9000)
        for idx,x,z in zip(face.loop_indices,xx,zz):
            attrs[idx] = ((x-min(xx))*nx/width,(z-min(zz))/height,key)
            rails[idx] = (breaks+(1.,2.,3.))[:3]
        count += 1
    channel = mesh.attributes.new(_PANE,'FLOAT_VECTOR','CORNER')
    channel.data.foreach_set('vector',attrs.ravel())
    channel = mesh.attributes.new(_RAILS,'FLOAT_VECTOR','CORNER')
    channel.data.foreach_set('vector',rails.ravel())
    mesh.update()
    return count


def _corner_curve(a, b, c):
    return [tuple((1-t)**2*x+2*t*(1-t)*y+t*t*z for x,y,z in zip(a,b,c))
            for t in (.2,.4,.6,.8,1.)]


def _letters(q):
    """Cut-out lettering, traced on the 3x local grid of 20_01.jpg.

    Origin in the reference is (263,266). The tabs on 紫, the hooked left
    stroke in 荆 and the single round corner of 园 identify this sign.
    """
    curve = _corner_curve
    def cut(pts):
        vertices = [Vector(((x-799)*.00296,-.313,6.013+(235-y)*.00296))
                    for x,y in pts]
        if sum(a.x*b.z-a.z*b.x for a,b in zip(vertices,vertices[1:]+vertices[:1]))<0:
            vertices.reverse()
        q.prism('gold',vertices,Vector((0.,.137,0.)))
    def bar(x0,x1,y0,y1):
        cut([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
    # 紫
    cut([(59,56),(98,56),(98,140),(134,140),(134,52),(172,52),
         (172,75),(227,75),(227,111),(172,111),(172,140),(227,140),
         (227,177),(193,202),(272,202),*curve((272,202),(200,246),(59,243)),
         (59,203),*curve((59,203),(121,197),(150,177)),(59,177)])
    bar(312,430,76,113)
    cut([(251,56),(289,56),(289,140),(430,140),(430,178),
         *curve((430,178),(358,234),(289,261)),(390,261),(390,244),
         (430,244),(430,299),(363,299),
         *curve((363,299),(382,344),(430,367)),(430,410),
         *curve((430,410),(346,379),(321,299)),(266,299),(266,411),
         (211,411),(211,378),(228,378),(228,299),(165,299),
         *curve((165,299),(145,381),(57,410)),(57,367),
         *curve((57,367),(106,347),(123,299)),(57,299),(57,262),
         *curve((57,262),(216,261),(351,178)),(251,178)])
    # 荆
    cut([(617,79),(655,79),(655,55),(693,55),(693,79),(760,79),
         (760,55),(798,55),(798,79),(838,79),(838,116),(798,116),
         (798,130),(760,130),(760,116),(693,116),(693,130),(655,130),
         (655,116),(617,116)])
    bar(617,838,147,184)
    bar(655,694,184,262)
    bar(759,798,184,262)
    cut([(617,262),(838,262),(838,299),(798,299),(798,419),(759,419),
         (759,299),(693,299),*curve((693,299),(683,367),(617,417)),
         (617,357),*curve((617,357),(645,334),(653,299)),(617,299)])
    bar(875,913,81,308)
    cut([(948,57),(985,57),(985,343),*curve((985,343),(985,416),(917,416)),
         (875,416),(875,379),(917,379),*curve((917,379),(948,379),(948,343))])
    # 园
    bar(1170,1542,54,92)
    bar(1170,1208,92,378)
    cut([(1504,92),(1542,92),(1542,341),*curve((1542,341),(1542,416),(1468,416)),
         (1170,416),(1170,378),(1468,378),*curve((1468,378),(1504,378),(1504,341))])
    bar(1265,1449,128,165)
    cut([(1233,195),(1482,195),(1482,233),(1403,233),(1403,305),
         (1438,305),(1443,294),(1482,294),*curve((1482,294),(1478,345),(1441,345)),
         (1365,345),(1365,233),(1344,233),*curve((1344,233),(1329,319),(1233,348)),
         (1233,307),*curve((1233,307),(1296,287),(1304,233)),(1233,233)])


def _sashes(q):
    """Tower reveals, glazing stops and the threshold to the dining hall."""
    b = q.box
    for sign in (-1.,1.):
        x = sign*(6.502+.891936)
        for i in range(9):
            z = 1.002+i*2.449
            # Metal shoulders are set behind the mosaic jamb and ahead of
            # the old structural sash. Leave both pairs of lights clear.
            for d in (-1.,1.):
                b('frame',x+d*.885,.067,z+.95,.043,.063,1.898)
                b('gasket',x+d*.852,.095,z+.95,.021,.022,1.852)
            b('lip',x,-.029,z-.015,1.922,.101,.039)
            b('gasket',x,.068,z+1.857,1.758,.033,.022)
            b('frame',x,.077,z+.895,1.764,.029,.032)
            b('frame',x,.063,z+.948,.041,.032,1.866)
            for d in (-1.,1.):
                b('gasket',x+d*.61,-.081,z-.014,.046,.009,.012)
    # The lettering stands off two black rails. The original upper glazing
    # and real reflected structures are visible through this slender support.
    rails = (5.863,6.196)
    for z in rails:
        b('bracket',0.,-.072,z,7.762,.07,.041)
    # One hidden stud within each of the fifteen individual cutouts.
    for px,py in ((143,159),(371,95),(290,233),
                  (721,98),(742,166),(675,223),(779,223),(656,342),(894,195),(967,200),
                  (1487,73),(1189,235),(1523,217),(1357,147),(1305,278)):
        x,z = (px-799)*.00296,6.013+(235-py)*.00296
        rail = min(rails,key=lambda h:abs(h-z))
        b('bracket',x,-.132,z,.038,.106,.035)
        b('bracket',x,-.076,(z+rail)/2,.026,.036,abs(z-rail)+.015)
    for x in (-3.779,-2.232,-.811,.811,2.232,3.779):
        b('bracket',x,-.064,5.981,.041,.061,1.307)
    b('frame',0.,-.011,5.322,7.814,.212,.096)
    b('lip',0.,-.123,5.374,7.772,.061,.021)
    b('frame',0.,-.023,3.385,8.075,.163,.107)
    # Flexible windbreak panels are already punched for the small windows.
    # Bind their long edges, and add the weights above the bottom hem.
    for d in (-1.,1.):
        for j in range(6):
            a = sin(7*j)*3.81*pi/180
            w = (3.894-.84)/6
            x = d*(.84+(j+.5)*w)
            y = .07-.027*cos(5.157*j)
            u,v = Vector((cos(a),sin(a),0)), Vector((-sin(a),cos(a),0))
            centre = Vector((x,y,.76))
            along = centre+d*(w*.5-.014)*u-.018*v
            q.beam('hem',along+.053*_Z,along+2.503*_Z,.021,.025)
            cross = centre+.128*_Z-.025*v
            q.beam('hem',cross-.246*u,cross+.246*u,.016,.021)
    # Fine stone joints across the existing treads. No change of elevation.
    for i in range(5):
        y = -1.512-(4.5-i)*.319
        z = .072+(i+1)*.1348
        for j in range(-4,5):
            b('tread',j*.917,y+.041,z+.001,.009,.225,.002)
        b('tread',0.,y-.103,z+.001,8.763,.011,.002)
        b('tread',0.,y-.078,z+.001,8.763,.009,.002)


class _Vents:
    """Open only the selected lights in the original curtain-wall glass."""
    def __init__(self, mesh, rotation):
        self.mesh,self.rot = mesh,rotation
        self.glass = mesh.materials.find('vehglass')
        self.trim = mesh.materials.find('paint_222b31')
        self.retire,self.keep = set(),{}
        self.tree = KDTree(len(mesh.polygons))
        for f in mesh.polygons:
            if f.material_index in (self.glass,self.trim):
                self.tree.insert(f.center,f.index)
        self.tree.balance()

    def open(self, at, length, bottom, middle, top, lower, right):
        # Gather the three old projecting bars, kept distinct from the fixed
        # transom. The ground-floor originals straddled the central mullion.
        orig = self.rot @ at(0.,0.,0.)
        u = (self.rot @ at(1.,0.,0.)-orig).normalized()
        v = _Z.cross(u)
        left,half = (0.,.21) if lower else (-.325,.1465)
        left,half = left*length,half*length
        centre = self.rot @ at(0.,.171,(bottom+top)*.5)
        bars = []
        panel = None
        for p,i,dist in self.tree.find_range(centre,2.36):
            face = self.mesh.polygons[i]
            if face.material_index==self.glass:
                if dist<.003:
                    panel = i
                continue
            def inside(delta):
                return (abs(delta.dot(u)-left) < half+.024 and
                        -.026<delta.dot(v)<.158 and middle+.023<delta.z<top-.066)
            if all(inside(self.mesh.vertices[j].co-orig) for j in face.vertices):
                bars.append(i)
        assert panel is not None and panel not in self.keep and len(bars)==18
        self.retire.update(bars)
        self.retire.add(panel)
        # The L-shaped remainder spans the original pane's full bounds, so
        # its corner mapping still follows the actual mullions and transom.
        width = length+.014
        bay = width/(2 if lower else 3)
        a,b = -width/2,width/2
        profile = [(a,bottom),(b,bottom)]
        if right:
            profile += [(b,middle),(b-bay,middle),(b-bay,top),(a,top)]
            x = b-bay/2
        else:
            profile += [(b,top),(a+bay,top),(a+bay,middle),(a,middle)]
            x = a+bay/2
        self.keep[panel] = [self.rot @ at(x0,.171,h) for x0,h in profile]
        return x,bay

    def commit(self):
        bm = bmesh.new()
        bm.from_mesh(self.mesh)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.faces[i] for i in self.retire],context='FACES')
        for points in self.keep.values():
            f = bm.faces.new([bm.verts.new(p) for p in points])
            f.material_index = self.glass
        bm.to_mesh(self.mesh)
        bm.free()
        self.mesh.update()
        print('L04 operable lights',len(self.keep),'new cutouts',flush=True)


def _arc(q, mesh, angle):
    """Follow the existing 16 actual facets on either side of the tower."""
    vents = _Vents(mesh,Matrix.Rotation(angle,3,'Z'))
    outside = 29.991
    cy = 10.18
    for level in range(4):
        radius = outside if level else outside-1.354
        step = 4.735
        bottom = .746+step*level
        sill = (.668,.831,.831,.434)[level]
        head = (.714,.828,.828,.632)[level]
        for side,(start,end) in enumerate(((pi,2*pi-acos((1.38-9.11)/radius)),
                                           (2*pi-acos((1.38+9.11)/radius),2*pi))):
            for k in range(16):
                a = start+(end-start)*k/16
                b = start+(end-start)*(k+1)/16
                p = Vector((radius*cos(a),cy+radius*sin(a),bottom))
                r = Vector((radius*cos(b),cy+radius*sin(b),bottom))
                u = (r-p).normalized()
                v = _Z.cross(u)
                length = (r-p).length
                def at(x,y,z):
                    return (p+r)*.5+x*u+y*v+z*_Z
                if level==3:
                    # Attachment cleats tie the existing six blades back to
                    # their vertical supports, with a short folded end.
                    x = -.341*length if k%2==0 else 0.
                    for z in np.linspace(sill+.303,step-head-.266,6).tolist():
                        q.beam('clip',at(x,-.334,z-.031),at(x,-.132,z-.031),.075,.066)
                # Small returns at the real transom intersections.
                zmid = sill+(step-sill-head)*(.618 if not level else .5)
                for z in (sill+.049,zmid,step-head-.043):
                    q.beam('frame',at(-length*.5,.096,z),at(length*.5,.096,z),.024,.041)
                if (k+2*side+3*level)%7==3:
                    # Clear the projecting pilasters and blade supports.
                    right = k%3==0 or k==15 or (level==3 and k%2==0)
                    x,bay = vents.open(at,length,sill,zmid,step-head,level==0,right)
                    width = bay-.127
                    top = step-head-.096
                    low = zmid+.057
                    l,rgt = x-width/2,x+width/2
                    q.pane('vent',[at(l,.011,low),at(rgt,.011,low),
                                   at(rgt,.132,top),at(l,.132,top)])
                    q.beam('frame',at(l,.13,top),at(rgt,.13,top),.043,.038)
                    q.beam('frame',at(l,.008,low),at(rgt,.008,low),.061,.044)
                    for xx,d in ((l,-1.),(rgt,1.)):
                        q.beam('frame',at(xx,.011,low),at(xx,.132,top),.042,.042)
                        q.beam('clip',at(xx,.026,low+.134),at(xx+d*.041,.161,low+.301),.023,.027)
                        q.beam('clip',at(xx,.132,top-.014),at(xx,.132,top+.047),.062,.055)
    vents.commit()


def _restaurant(sc):
    tower = sc.objects['紫荆园 · 南入口 · 瓷砖双塔和校名构图']
    wall = sc.objects['紫荆园 · 弧形玻璃与外挑遮阳百叶']
    mesh = tower.data
    slots = [mat.name for mat in mesh.materials]
    normal = next(p.normal for p in mesh.polygons if slots[p.material_index]=='vehglass')
    angle = atan2(normal.x,-normal.y)
    frame = tower.matrix_world @ Matrix.Rotation(angle,4,'Z')
    origin = frame @ Matrix.Translation(Vector((1.38,-25.124,0.)))
    def skin(title):
        return _Skin('L04 · '+title)
    mats = {
        'glass':skin('门厅与塔窗').glass(tower=True),
        'arc':skin('弧面玻璃').glass(),
        'vent':skin('上悬窗玻璃').glass(apartment=True),
        'tile':skin('塔楼外墙小面砖').ceramic(angle),
        'grout':skin('面砖嵌缝').finish('797e7e',.73),
        'head':skin('浅色露明梁').rendercoat('c9c7be','dddcd3',.115),
        'shades':skin('百叶搪瓷面').rendercoat('babcb9','d5d5cf',.09),
        'curtain':skin('软门帘').curtain(),
        'hem':skin('门帘压边').finish('711d25',.654),
        'gold':skin('香槟金立体字').finish('dcad57',.335,.689,.47),
        'frame':skin('烤漆金属窗框').finish('353b40',.36,.39),
        'bracket':skin('字牌托架').finish('222429',.48,.43),
        'gasket':skin('门窗压条').finish('27282a',.631),
        'clip':skin('内撑与夹座').finish('747777',.387,.535),
        'lip':skin('窗台滴水板').finish('858783',.357,.51),
        'tread':skin('石材踏步防滑槽').finish('72695e',.693),
    }
    # Replace the rectangular backer and the raised type only. The small
    # bronze plaques either side of the entrance remain completely intact.
    old = [p.index for p in mesh.polygons if slots[p.material_index] in ('gold','charcoal')
           and 5.24<p.center.z<6.79]
    _drop(mesh,old)
    arc = _Detail(mats)
    _arc(arc,wall.data,angle)
    units = _map_windows(mesh,False)+_map_windows(wall.data,True)
    _slot(mesh,{'vehglass':mats['glass'],'paint_8f9492':mats['tile'],
                'paint_a7ada7':mats['grout'],'paint_b2b8b1':mats['grout'],
                'paint_222b31':mats['frame'],'white':mats['head'],
                'fabric_ab202e':mats['curtain'],'fabric_b71b29':mats['curtain'],
                'fabric_97212a':mats['curtain']})
    _slot(wall.data,{'vehglass':mats['arc'],'paint_222b31':mats['frame'],
                     'white':mats['head'],'whitepanel':mats['shades']})
    letters = _Detail(mats)
    _letters(letters)
    letters.link(sc,'L04 · 紫荆园悬装字',origin)
    front = _Detail(mats)
    _sashes(front)
    front.link(sc,'L04 · 门厅双塔收口',origin)
    arc.link(sc,'L04 · 弧形百叶与外开窗',frame)
    print('L04',units,'glazing units,',len(old),'former sign faces,',
          len(letters.faces),len(front.faces),len(arc.faces),'new faces',flush=True)


def add(sc,cam,spec):
    key = spec.get('key')
    if key not in ('L03','L04') or sc.get(key+' finish'):
        return
    if key=='L03':
        _apartments(sc)
    else:
        _restaurant(sc)
    sc[key+' finish']=1
