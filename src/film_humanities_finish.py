"""J06. Cut stone and glazing for the camera-facing corner of the Humanities building.

Run last in tour.prepare on the in-memory ReedEduHumanities scene. The seven
openings and the terminal pier use the west_origin axes from newfaculty.py.
The widths of the alternating strips, staggered beds, stepped reveals and
paired transoms are traced against refs/newfaculty_photos/Humanities_01,
_02, _03 and _04. All dimensions here are metres in the building frame.
"""
from math import atan2, cos, hypot, radians, sin
from random import Random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from palette import Nodes, ROOT, rgb
from surface import Surface


_START, _CORNER, _END = (-46.14, 12.08), (-42.23, -17.05), (-23.697, -15.748)
_ROT = radians(2.998)
_LEN = hypot(_CORNER[0]-_START[0], _CORNER[1]-_START[1])
_PITCH = (_LEN - 1.727 - 4.193) / 7
_HALF = _PITCH * .557 / 2
_BAYS = [-_LEN/2 + 1.727 + _PITCH*(i+.5) for i in range(7)]
_BASE, _SILL, _HEAD, _TOP = 6.251, 7.287, 17.795, 18.924
_UV = 'J06 panel coordinates'


def _axis(ob, a, b, midpoint=False):
    """Axes are right, inward, up. The original packed mesh includes site rotation."""
    x,y = ((a[0]+b[0])/2, (a[1]+b[1])/2) if midpoint else a
    origin = Vector((x*cos(_ROT)-y*sin(_ROT), x*sin(_ROT)+y*cos(_ROT), 0))
    turn = Matrix.Rotation(_ROT+atan2(b[1]-a[1], b[0]-a[0]), 4, 'Z')
    return ob.matrix_world @ Matrix.Translation(origin) @ turn


class _Finish(Surface):
    def __init__(self, name):
        self.mat = bpy.data.materials.new('J06 · '+name)
        self.mat.use_nodes = True
        self.n = Nodes(self.mat)
        self.C, self.N = self.n.conn, self.n.node
        self.out = self.N('OutputMaterial',0,0)
        self.bs = self.N('BsdfPrincipled',0,0,name)
        self.C(self.out,0,self.bs.outputs[0])
        self.p = self.N('NewGeometry',0,0).outputs['Position']
        self.nor = None

    def finish(self, colour, roughness, metal=0., level=.38):
        c = self.C
        c(self.bs,'Base Color',rgb(colour) if isinstance(colour,str) else colour)
        c(self.bs,'Metallic',metal)
        c(self.bs,'Roughness',roughness)
        c(self.bs,'Specular IOR Level',level)
        if self.nor is not None:
            c(self.bs,'Normal',self.nor)
        self.arrange()
        return self.mat

    def stone(self):
        m,b,n,v = self.math,self.band,self.noise,self.vec
        panel = self.N('Attribute',0,0,'Width, fall from the top bed, quarry selection')
        panel.attribute_name = _UV
        u,fall,seed = self.split(panel.outputs['Vector'])
        # Randomise the scan origin per slab. Keep runoff in world space so
        # it can cross several stones below the coping.
        shift = v('SCALE',(.79,1.23,2.81),seed)
        uvw = v('ADD',v('SCALE',self.p,.41),shift)
        image = self.N('TexImage',0,0,'Mineral grain')
        image.image = bpy.data.images.get('rock_surface_albedo.jpg') or bpy.data.images.load(
            str(ROOT/'assets/pbr/rock_surface_albedo.jpg'),check_existing=True)
        image.projection = 'BOX'
        image.projection_blend = .12
        self.C(image,'Vector',uvw)
        grey = self.N('RGBToBW',0,0)
        self.C(grey,0,image.outputs['Color'])
        grain = b(grey.outputs[0],.076,.195)
        fleck = n(uvw,51.,2,'Feldspar and quartz',.13)
        base = self.mix('ad8b81','bd9c93',seed)
        base = self.mult(base,b(grain,0.,1.,.882,1.157))
        base = self.mult(base,b(fleck,.24,.76,.929,1.083))
        runoff = n(v('MULTIPLY',self.p,(6.51,6.51,.34)),1.,3,'Water under drip edges',.16)
        top = b(self.split(self.p)[2],16.51,19.06,.18,.94)
        marks = m('MULTIPLY',b(runoff,.566,.756,0.,.112),top)
        base = self.mult(base,m('SUBTRACT',1.,marks))
        # A little deposited dust just under the joint, concentrated at
        # each end. Only the true chamfers and gaps supply edge highlights.
        d = m('MINIMUM',u,m('SUBTRACT',1.,u))
        shoulder = b(d,.012,.083,1.,.18)
        dirt = m('MULTIPLY',shoulder,b(fall,.004,.163,.092,0.))
        base = self.mult(base,m('SUBTRACT',1.,dirt))
        self.bump(grain,.22,.00072,'Honed surface')
        return self.finish(base,b(fleck,.21,.74,.57,.794),level=.292)

    def glass(self, backing=False):
        """Thin coated glass. Preserve the real room and sky ray directions."""
        m,b,n = self.math,self.band,self.noise
        # Coherent variation by pane rather than independent pixels.
        sheet = self.N('Attribute',0,0,'Glazing unit')
        sheet.attribute_name = _UV
        u,_,seed = self.split(sheet.outputs['Vector'])
        ripple = n(self.p,.75,2,'Reflected waviness',.32)
        self.bump(ripple,.42,.0033)
        dirt = n(self.vec('MULTIPLY',self.p,(8.,8.,.59)),1.,2,'Settled dust')
        rough = b(dirt,.27,.77,.035,.069)
        edge = m('MINIMUM',u,m('SUBTRACT',1.,u))
        shadow = b(edge,.025,.103,.82,1.)
        colour = self.mix('4d697b','56798f',seed) if backing else self.mix('3b546e','44637d',seed)
        colour = self.mult(colour,shadow)
        self.C(self.bs,'Coat Weight',.405 if backing else .492)
        self.C(self.bs,'Coat Roughness',.046)
        if not backing:
            trans = self.N('BsdfTransparent',0,0,'View into the offices')
            self.C(trans,0,(.645,.815,.904,1.))
            mix = self.N('MixShader',0,0)
            self.C(mix,0,b(seed,.0,1.,.14,.22))
            self.C(mix,1,self.bs.outputs[0])
            self.C(mix,2,trans.outputs[0])
            self.C(self.out,0,mix.outputs[0])
        return self.finish(colour,rough,.68 if backing else .81,.486)


class _Parts:
    """Closed units with a narrow chamfer around the exposed face only."""
    def __init__(self, mats, seed):
        self.rng = Random(seed)
        self.mats = mats
        self.slots = {k:i for i,k in enumerate(mats)}
        self.verts, self.faces, self.labels, self.coords = [], [], [], []

    def box(self, slot, l, r, front, back, bottom, top, bevel=0.):
        assert min(r-l,back-front,top-bottom)>2*bevel
        start = len(self.verts)
        key = self.rng.random()
        sections = [(front,bevel), (back,0.)]
        if bevel:
            sections.insert(1,(front+bevel,0.))
        self.faces.append(tuple(start+j for j in range(4)))
        for k,(y,d) in enumerate(sections):
            for x,z in ((l+d,bottom+d),(r-d,bottom+d),(r-d,top-d),(l+d,top-d)):
                self.verts.append((x,y,z))
                self.coords.append(((x-l)/(r-l),top-z,key))
            if k:
                a = start+4*(k-1)
                for j in range(4):
                    p, q = a+j, a+(j+1)%4
                    self.faces.append((p,p+4,q+4,q))
        self.faces.append(tuple(len(self.verts)-1-j for j in range(4)))
        self.labels.extend([self.slots[slot]]*(2+4*(len(sections)-1)))

    def panels(self, l,r, bottom,top, widths, face, phase=0):
        """A continuous seal bed behind slightly staggered, fully cut slabs."""
        self.box('seal',l,r,face+.007,face+.012,bottom,top)
        x = l
        for j,w in enumerate(widths):
            end = x+(r-l)*w/sum(widths)
            # Narrow courses bridge their neighbour's horizontal bed.
            pitch = 1.095 if w>1 else 1.039
            offset = (.241,.706,.437,.918,.564,.193,.826)[(j+phase)%7]
            cuts = [top]
            z = top-offset*pitch
            while z>bottom+.17:
                cuts.append(z)
                z -= pitch
            cuts.append(bottom)
            for hi,lo in zip(cuts,cuts[1:]):
                f = face+self.rng.uniform(-.0008,.0008)
                self.box('stone',x+.0047,end-.0047,f,face+.009,lo+.0044,hi-.0044,.0021)
            x = end

    def link(self, sc, name, frame):
        mesh = bpy.data.meshes.new('J06 · '+name)
        mesh.from_pydata(self.verts,[],self.faces)
        for mat in self.mats.values():
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', np.array(self.labels,np.int32))
        channel = mesh.attributes.new(_UV,'FLOAT_VECTOR','POINT')
        channel.data.foreach_set('vector', np.array(self.coords,np.float32).ravel())
        mesh.update()
        obj = bpy.data.objects.new(mesh.name,mesh)
        sc.collection.objects.link(obj)
        obj.matrix_world = frame
        return len(self.faces)


def _west(q):
    plane = -.017
    left = -_LEN/2
    for i,c in enumerate(_BAYS):
        l,r = c-_HALF,c+_HALF
        q.panels(left,l,_BASE,_TOP,(2,1,2) if i else (2,1,2,2,1),plane,i*2)
        q.panels(l,r,_HEAD,_TOP,(2,2,1,1),plane,i)
        q.panels(l,r,_BASE,_SILL,(2,2,1,1),plane,i+3)
        left = r
        _window(q,c)
    # Keep the six existing characters on a complete wide course. Their
    # extrusion, relief, metal and positioning all belong to the source mesh.
    inscription = _LEN/2-2.191
    right = _LEN/2+.087
    q.panels(left,inscription-.376,_BASE,_TOP,(2,1,1,2,2),plane,4)
    q.panels(inscription-.376,inscription+.376,_BASE,_TOP,(2,),plane,1)
    q.panels(inscription+.376,right,_BASE,_TOP,(1,1,2,1,2),plane,6)
    q.box('cap',-_LEN/2,right,-.033,.042,_TOP-.014,_TOP+.053,.004)


def _window(q,c):
    b = q.box
    lo,hi = _SILL,_HEAD
    # Dress all three steps of the original splayed reveal. Small returns
    # close the daylight slits between the first and second stone fins.
    for sign in (-1,1):
        for j,(offset,wide,front,back) in enumerate((
                (.048,.131,.013,.941),(.164,.128,.172,.516),(.291,.123,.484,.829))):
            center = c+sign*(_HALF-offset)
            l,r = center-wide/2,center+wide/2
            cuts = [hi]
            z = hi-(.761,.358,.602)[j]
            while z>lo+.19:
                cuts.append(z)
                z -= 1.062
            cuts.append(lo)
            for z1,z0 in zip(cuts,cuts[1:]):
                b('stone',l,r,front,back,z0+.005,z1-.005,.0031)
            for z in cuts[1:-1]:
                b('seal',l+.001,r-.001,front+.0015,back-.001,z-.006,z+.006)
        # Inner stop, insulated-glass spacer and rubber glazing bead.
        s = c+sign*.591
        b('frame',s-.031,s+.031,.814,.949,lo,hi,.004)
        s = c+sign*.553
        b('rubber',s-.009,s+.009,.895,.954,lo,hi,.002)
    b('stone',c-_HALF,c+_HALF,-.005,.941,hi-.014,hi+.067,.003)
    b('stone',c-_HALF,c+_HALF,-.038,.934,lo-.048,lo+.018,.004)
    b('cap',c-_HALF,c+_HALF,-.031,.021,lo-.061,lo-.047,.002)
    rails = (lo+.045,8.361,9.297,10.291,11.025,12.045,14.331,15.065,hi-.049)
    for j,z in enumerate(rails):
        depth = .026 if j in (1,2,5) else .035
        b('rubber',c-.570,c+.570,.884,.952,z-depth-.009,z+depth+.009,.002)
        b('frame',c-.570,c+.570,.852,.909,z-depth,z+depth,.003)
        b('cap',c-.569,c+.569,.848,.859,z+depth-.011,z+depth-.002,.0009)
    for z in (10.291,14.331):
        b('spandrel',c-.566,c+.566,.935,.937,z+.015,z+.719)


def _coat_panes(front, frame, glass):
    """Keep one optical surface at the original window plane, never a stack."""
    mesh = front.data
    inv = frame.inverted() @ front.matrix_world
    channel = mesh.attributes.new(_UV,'FLOAT_VECTOR','CORNER')
    attrs = np.zeros((len(mesh.loops),3),np.float32)
    material = len(mesh.materials)
    mesh.materials.append(glass)
    rng = Random(327)
    count = 0
    for face in mesh.polygons:
        if mesh.materials[face.material_index].name!='darkglazing':
            continue
        pos = inv @ face.center
        if pos.z < _SILL or abs(pos.y-.954)>.001:
            continue
        c = min(_BAYS,key=lambda x:abs(x-pos.x))
        key = rng.random()
        for i in face.loop_indices:
            v = inv @ mesh.vertices[mesh.loops[i].vertex_index].co
            attrs[i] = (.5+(v.x-c)/1.121, v.z, key)
        face.material_index = material
        count += 1
    channel.data.foreach_set('vector',attrs.ravel())
    mesh.update()
    print('J06 glazed units',count,flush=True)


def _return(q, side, frame):
    """Maintain the side openings while wrapping the solid return."""
    length = hypot(_END[0]-_CORNER[0],_END[1]-_CORNER[1])
    count = max(5,round(length/3.327))
    bay = length/count
    # The first cladding board extends 89 mm past its wall's outer corner
    # in the source. Terminate just this board and its trim behind the mitre.
    inv = frame.inverted() @ side.matrix_world
    local = inv.inverted()
    ids = set()
    for face in side.data.polygons:
        if side.data.materials[face.material_index].name in ('agedoak','wood'):
            ids.update(face.vertices)
    for i in ids:
        v = side.data.vertices[i]
        p = inv @ v.co
        if -.115<p.x<-.07 and -.09<p.y<.345 and _BASE-.01<p.z<18.39:
            p.x = .004
            v.co = local @ p
    side.data.update()
    for i in range(count):
        mid = (i+.5-.553*.543)*bay
        width = bay*.457
        start = mid-width/2 if i else -.014
        end = mid+width/2
        q.panels(start,end,_BASE,_TOP,(2,1,2),-.092,i+4)
        # End cheeks follow the depth of the retained timber backing.
        for x in (start,end):
            if x>0:
                q.box('stone',x-.009,x+.009,-.086,.336,_BASE,18.374,.002)
        nxt = mid+bay-width/2 if i<count-1 else length
        q.panels(end,nxt,18.088,_TOP,(2,1,2,2),-.092,i+5)
    q.box('cap',-.015,length,-.11,.042,_TOP-.014,_TOP+.053,.004)


def add(sc,cam,spec):
    if spec.get('key')!='J06' or sc.get('J06 finish'):
        return
    front = sc.objects['蒙民伟人文楼 · 西门 七道深窗']
    side = sc.objects['深檐、竖翼与北面架空门厅']
    for ob in (front,side):
        if ob.data.users>1:
            ob.data = ob.data.copy()
    west = _axis(front,_START,_CORNER,True)
    south = _axis(side,_CORNER,_END)
    mats = {'stone':_Finish('粉色花岗石').stone(),
            'seal':_Finish('板间嵌缝').finish('72584e',.78),
            'frame':_Finish('阳极氧化窗框').finish('787977',.297,.64),
            'rubber':_Finish('密封条').finish('252629',.57),
            'cap':_Finish('折边铝盖').finish('95928b',.336,.61),
            'glass':_Finish('中空玻璃').glass(),
            'spandrel':_Finish('层间釉面玻璃').glass(True)}
    a,b = _Parts(mats,13079), _Parts(mats,8338)
    _west(a)
    _coat_panes(front,west,mats['glass'])
    _return(b,side,south)
    count = a.link(sc,'西门错缝石板与深窗',west)+b.link(sc,'转角收边',south)
    sc['J06 finish']=1
    print('J06 finish, dressed faces',count,flush=True)
