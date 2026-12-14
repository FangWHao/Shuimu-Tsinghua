"""In-memory surface and joinery pass for the approach to the Sixth Building.

Call last from tour.prepare. The new metric maps live only on this take's
facades, linked sash prototypes, skybridge and two paving meshes. Original
materials, camera, footfall elevation, grass and lighting are left intact.

Reference for colour, recessed courses, louvres and the box drain at the
bridge junction: Tsinghua's campus gallery photograph of the A wing,
https://www.tsinghua.edu.cn/__local/F/95/58/C5BEF6F156647FDA67D23E093CA_F1B1226E_1940E1.jpg
All texture sources are local under assets/pbr.
"""
from math import sin, cos, radians, pi
import bpy
import bmesh
import numpy as np
from palette import Nodes, rgb
from surface import Surface


UV = 'J03 • metres'
BAY = 'J03 • bays'
ROT = radians(48.187)
CORNER = np.array([144., 61., 0.])
AXES = np.array([[cos(ROT), -sin(ROT), 0.],
                 [sin(ROT),  cos(ROT), 0.],
                 [0., 0., 1.]])


def metric_map(obj, wing=''):
    """One UV unit per metre. Keep the tangent frame continuous over cutouts.

    Use the same world origin for every panel, regardless of the original
    triangulation. A second interpolant stores bay number and clear height
    under the sill so the mineral wash runs off the actual jambs.
    """
    mesh = obj.data
    t = np.array(obj.matrix_world, dtype=float)
    local = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', local.ravel())
    world = (local @ t[:3,:3].T + t[:3,3] - CORNER) @ AXES
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get('vertex_index', corners)
    x, y, z = world[corners].T
    counts = np.empty(len(mesh.polygons), np.int32)
    normals = np.empty((len(mesh.polygons), 3), np.float32)
    mesh.polygons.foreach_get('loop_total', counts)
    mesh.polygons.foreach_get('normal', normals.ravel())
    norm = np.repeat(normals @ np.linalg.inv(t[:3,:3]) @ AXES, counts, axis=0)
    axis = np.argmax(np.abs(norm), axis=1)
    sign = np.sign(norm[np.arange(len(axis)),axis])
    u = np.where(axis==0, sign*y, np.where(axis==1,-sign*x,x))
    v = np.where(axis==2, sign*y, z)

    def layer(name,a,b):
        chan = mesh.uv_layers.get(name) or mesh.uv_layers.new(name=name,do_init=False)
        chan.data.foreach_set('uv', np.column_stack((a,b)).astype(np.float32).ravel())
    layer(UV,u,v)
    # The widths are measured from the instanced sixth sash columns. The
    # local x axis on the A wing is not quite parallel to the C wing.
    if wing:
        if wing=='A':
            bay = np.where(x < -14.824, (x+30.759)/3.5411, (x+12.995)/3.6565)
        elif wing=='C':
            bay = np.where(axis==0, (y-5.784)/3.159, (x+30.645)/3.608)
        else:
            bay = (x-7.066)/3.601
        layer(BAY,bay,z)
    mesh.update()


class Finish(Surface):
    """Small take-specific shader graphs, sharing loaded texture datablocks."""
    def __init__(self, name, mapped=True):
        self.k = name
        self.mat = bpy.data.materials.new('J03 • '+name)
        self.mat.use_nodes = True
        self.n = Nodes(self.mat)
        self.C, self.N = self.n.conn, self.n.node
        self.out = self.N('OutputMaterial', 1250,0)
        self.bs = self.N('BsdfPrincipled', 940,0,name)
        self.C(self.out,0,self.bs.outputs[0])
        self.geo = self.N('NewGeometry', -750,0)
        self.p = self.geo.outputs['Position']
        self.z = self.split(self.p)[2]
        self.nor = None
        if mapped:
            self.uv = self.read_uv(UV)
            self.u,self.v,_ = self.split(self.uv)

    def read_uv(self, key):
        tex = self.N('UVMap',0,0,key)
        tex.uv_map = key
        return tex.outputs[0]

    def coords(self,sx,sy=None,ox=0.,oy=0.):
        v = self.vec('MULTIPLY',self.uv,(1/sx,1/(sy or sx),1.))
        return self.vec('ADD',v,(ox,oy,0.)) if ox or oy else v

    def image(self,tile,kind,co):
        return self.n.image(tile,kind,co,0,0)

    def mono(self,source):
        g=self.N('RGBToBW',0,0)
        self.C(g,0,source)
        return g.outputs[0]

    def maps(self,tile,co,relief):
        albedo = self.mono(self.image(tile,'albedo',co))
        rough = self.mono(self.image(tile,'rgh',co))
        n = self.N('NormalMap',0,0,'Tangent relief • '+tile)
        n.space='TANGENT'
        n.uv_map=UV
        self.C(n,'Strength',relief)
        self.C(n,'Color',self.image(tile,'gl',co))
        self.nor=n.outputs[0]
        return albedo,rough

    def dist(self,val,interval,start):
        """Shortest distance in metres from one of a sequence of joints."""
        m=self.math
        x=m('MULTIPLY_ADD',val,1/interval,.5-start/interval)
        return m('MULTIPLY',m('ABSOLUTE',m('SUBTRACT',m('FRACT',x),.5)),interval)

    def joint(self,col,d,cut=.005,fade=.011,shadow=.21,depth=.006):
        b=self.band
        groove=b(d,cut*.36,cut+fade,0.,1.,'Recessed joint shoulders')
        self.bump(groove,.78,depth,'Joint depth')
        return self.mult(col,b(d,cut*.45,cut+fade,shadow,1.))

    def done(self,col,rough,metal=0.,spec=.43):
        self.C(self.bs,'Base Color',rgb(col) if isinstance(col,str) else col)
        self.C(self.bs,'Metallic',metal)
        self.C(self.bs,'Roughness',rough)
        self.C(self.bs,'Specular IOR Level',spec)
        if self.nor is not None:
            self.C(self.bs,'Normal',self.nor)
        self.arrange()
        return self.mat

    def plaster(self,part):
        # Red mineral finish, not brickwork. On this facade the grooves follow
        # the lifts of render, not individual masonry courses. Only the actual
        # overhangs and parapets have the pronounced vertical run-off.
        m,b,n=self.math,self.band,self.noise
        wing=part=='wing'
        front=part=='bridge'
        exposed=wing or front
        grit,rg=self.maps('rough_concrete',self.coords(.527,.501),.467)
        wash=self.mono(self.image('worn_plaster_wall','albedo',self.coords(4.68,5.37,.217,.164)))
        stripe=n(self.coords(.156,2.94),1.,2.68,'Vertical run-off',.089)
        age=n(self.p,.638,3.,'Exposure variation')
        base=('8f4038','a65948') if wing else ('9d493b','b3624f') if front else ('753834','8f493f')
        col=self.mix(*base,b(age,.243,.742,.0,1.))
        col=self.mult(col,b(grit,.296,.655,.736,1.256))
        col=self.mult(col,b(wash,.078,.234,.865,1.135),.557)
        stain=b(stripe,.279,.733,.859,1.094)
        if wing:
            # Narrow runnels below each sill end and shaded bands under lintels.
            bay=self.split(self.read_uv(BAY))[0]
            offset=m('ABSOLUTE',m('SUBTRACT',self.dist(bay,1.,0.),.395))
            lip=b(offset,.006,.062,1.,0.)
            below=m('FLOORED_MODULO',m('SUBTRACT',1.512,self.z),4.148)
            drip=m('MULTIPLY',lip,b(below,.014,.888,.96,0.))
            edge=m('MULTIPLY',drip,b(stripe,.25,.69,.613,.043))
            col=self.mult(col,m('SUBTRACT',1.,edge))
            col=self.mult(col,b(below,.015,.142,.78,1.))
            col=self.mult(col,b(self.z,.79,1.13,.74,1.))
        if front:
            below=m('FLOORED_MODULO',m('SUBTRACT',5.715,self.z),4.148)
            aprons=b(below,.012,.899,1.,0.)
            mineral=m('MULTIPLY',b(stripe,.568,.716,0.,.254),aprons)
            col=self.mix(col,'ce9d80',mineral,label='Mineral deposits below sill')
            col=self.mult(col,b(below,0.,.145,.649,1.))
            col=self.mult(col,b(self.z,.438,.872,.613,1.))
        col=self.mult(col,stain,1. if front else .625)
        if exposed:
            # 5 courses per storey, referenced to the first-floor slab.
            d=self.dist(self.z,4.148/5,.68)
            if front:
                # Preserve the uninterrupted bridge aprons and pier bases.
                # On narrow piers the courses resume above the stone shoes.
                d=m('MAXIMUM',d,b(self.z,4.435,4.48,0.,1.))
            col=self.joint(col,d,.0072,.0104,.114,.008)
        rough=m('MULTIPLY_ADD',rg,.71,b(wash,.1,.22,.209,.074))
        return self.done(col,rough,spec=.279)

    def shoe(self,pier=False,cap=False):
        m,b=self.math,self.band
        stone,r=self.maps('rough_concrete',self.coords(.446,.409,.19,.534),.535)
        blot=self.mono(self.image('dirty_concrete','albedo',self.coords(2.77,1.87,.334,.616)))
        streak=self.noise(self.coords(.064,.773),1.,3,'Water at the drip edge',.18)
        col=self.mix('76716c' if not cap else '948c81','86837e' if not cap else 'b2a99a',b(blot,.135,.339))
        col=self.mult(col,b(stone,.289,.678,.736,1.232))
        col=self.mult(col,b(blot,.075,.29,.831,1.044))
        ground=b(self.z,.04,.33,1.,0.)
        tide=m('MULTIPLY',ground,b(streak,.24,.74,.696,.271))
        col=self.mult(col,m('SUBTRACT',1.,tide))
        col=self.mult(col,b(self.z,.049,.135,.523,1.))
        if not cap:
            lip=m('SUBTRACT',.428 if pier else .68,self.z)
            col=self.mult(col,b(lip,0.,.131,.578,1.))
            if not pier:
                d=self.dist(self.u,1.032,.275)
                col=self.joint(col,d,.005,.0095,.176,.006)
        return self.done(col,m('MULTIPLY_ADD',r,.55,b(blot,.088,.368,.303,.076)),spec=.372)

    def soffit(self):
        m,b=self.math,self.band
        grain,rg=self.maps('rough_concrete',self.coords(.949),.259)
        leak=self.mono(self.image('dirty_concrete','albedo',self.coords(6.73,5.84,.17,.63)))
        patch=self.noise(self.coords(2.46,1.62),1.,3.,'Patches under canopy')
        col=self.mix('aea9a3','cdc8bf',b(patch,.234,.74,.09,.92))
        col=self.mult(col,b(leak,.079,.351,.719,1.086),.662)
        col=self.mult(col,b(grain,.266,.67,.786,1.17))
        # Painted fibre-cement lining. Seams and drip stains weaken away
        # from exposed edges. The underside UV faces down, so V is -Y.
        dx=self.dist(self.u,9.726/6,-24.946)
        dy=self.dist(self.v,11.487/8,1.2535)
        col=self.joint(col,m('MINIMUM',dx,dy),.002,.008,.417,.0037)
        apron=m('MINIMUM',m('ABSOLUTE',m('ADD',self.u,24.946)),m('ABSOLUTE',m('ADD',self.u,15.22)))
        col=self.mult(col,b(apron,.02,.393,.632,1.))
        return self.done(col,m('MULTIPLY_ADD',rg,.7,.14),spec=.34)

    def paving(self):
        m,b=self.math,self.band
        slab,rg=self.maps('granite_tile_04',self.coords(2.975,2.366,.1,.0),1.18)
        grit=self.mono(self.image('rough_concrete','albedo',self.coords(.667,.617)))
        dust=self.mono(self.image('dirty_concrete','albedo',self.coords(7.39,7.061,.01,.445)))
        col=self.mix('85817b','beb7a7',b(slab,.071,.204))
        col=self.mult(col,b(grit,.286,.684,.705,1.286))
        col=self.mult(col,b(dust,.102,.327,.612,1.133))
        # Darkening where wash water collects at actual bases, modelled in
        # the same local metric coordinates as the walls and four piers.
        # No ambient-occlusion rays or camera-space masks.
        def rect(cx,cy,w,h,stepx=0.,stepy=0.):
            def side(coord,c,s,half):
                delta=m('ABSOLUTE',m('SUBTRACT',coord,c))
                if s:
                    delta=m('ABSOLUTE',m('SUBTRACT',delta,s))
                return m('SUBTRACT',delta,half)
            return m('MAXIMUM',side(self.u,cx,stepx,w),side(self.v,cy,stepy,h))
        piers=rect(-20.083,-1.253,.3255,.321,4.371,4.782)
        lamp=rect(-32.973,2.338,.167,.167)
        a=m('ABSOLUTE',m('SUBTRACT',self.v,m('MULTIPLY_ADD',self.u,.01597,-6.343)))
        c=m('MAXIMUM',m('SUBTRACT',-32.449,self.u),
            m('SUBTRACT',m('MULTIPLY_ADD',self.u,-.00908,3.868),self.v))
        c=m('MAXIMUM',c,m('ADD',self.u,9.768))
        base=m('MINIMUM',m('MINIMUM',piers,lamp),m('MINIMUM',a,c))
        col=self.mult(col,b(base,0.,.082,.563,1.))
        col=self.mult(col,b(base,.032,.487,.774,1.),b(dust,.146,.307,1.,.283))
        # Lightly ground joints on the rectangular granite apron.
        dg=m('MINIMUM',self.dist(self.u,.595,0.),self.dist(self.v,.4732,0.))
        col=self.joint(col,dg,.0028,.007,.427,.0032)
        return self.done(col,m('MULTIPLY_ADD',rg,.59,b(dust,.105,.32,.314,.114)),spec=.398)

    def road(self):
        m,b=self.math,self.band
        coarse,r=self.maps('asphalt_02',self.coords(4.28,3.67,.54,.08),.931)
        aggregate=self.mono(self.image('worn_asphalt','albedo',self.coords(.841,.771)))
        old=self.mono(self.image('asphalt_02','albedo',self.coords(5.683,-6.91,.136,.568)))
        patch=self.noise(self.p,.392,2.5,'Aggregate batches',.213)
        chips=self.mix(coarse,old,b(patch,.373,.611,.0,.82))
        col=self.mix('2e3135','636367',b(chips,.048,.151))
        col=self.mult(col,b(aggregate,.019,.079,.681,1.43))
        col=self.mult(col,b(patch,.211,.758,.712,1.253))
        # Worn bands along the two wheel tracks; preserve the existing
        # cast iron covers, overlays and the plane used by the walk cycles.
        lane=m('MULTIPLY_ADD',self.u,.0146,m('ADD',self.v,.357))
        tracks=m('ABSOLUTE',m('SUBTRACT',m('ABSOLUTE',lane),.86))
        rubbed=b(tracks,.098,.53,.103,0.)
        col=self.mult(col,m('SUBTRACT',1.,rubbed))
        rough=m('SUBTRACT',m('MULTIPLY_ADD',r,.747,b(patch,.217,.756,.246,.074)),rubbed)
        return self.done(col,rough,spec=.266)

    def glass(self,bridge=False):
        m,b=self.math,self.band
        r=self.N('ObjectInfo',0,0).outputs['Random']
        seed=self.geo.outputs['Random Per Island']
        if not bridge:
            seed=m('MULTIPLY_ADD',r,.61,m('MULTIPLY',seed,.39))
        bow=self.noise(self.p,.818,2.,'Plate bow')
        dirt=self.noise(self.vec('MULTIPLY',self.p,(15.1,15.1,.836)),1.,2.4,'Runoff on glazing')
        level=self.dist(self.z,4.148,5.872 if bridge else 1.583)
        dirt=m('MULTIPLY',b(level,.008,.296,1.,.148),b(dirt,.35,.699,0.,1.))
        self.bump(bow,.48,.0109,'Pane deflection')
        self.bump(dirt,.141,.0012,'Residue at the seals')
        # Keep real reflections and sightlines through the gallery, avoiding
        # transmission noise on the very thin one-sided glazing geometry.
        trans=self.N('BsdfTransparent',0,0,'Tinted laminate')
        tint=self.mix((.645,.757,.811),(.933,.951,.973),seed)
        self.C(trans,0,self.mult(tint,b(dirt,0.,1.,1.,.719)))
        fres=self.thin(1.503)
        tints=(.157,.027) if bridge else (.128,.044)
        coat=m('MULTIPLY_ADD',fres,1.46,b(seed,0.,1.,*tints),limit=True)
        paths=self.N('LightPath',0,0)
        coat=m('MULTIPLY',coat,m('SUBTRACT',1.,paths.outputs['Is Shadow Ray']))
        layer=self.N('MixShader',0,0,'View-dependent coating')
        self.C(layer,0,coat)
        self.C(layer,1,trans.outputs[0])
        self.C(layer,2,self.bs.outputs[0])
        self.C(self.out,0,layer.outputs[0])
        rough=m('MULTIPLY_ADD',dirt,.198,b(seed,0.,1.,.019,.066))
        return self.done(self.mix('8fc5e0','c5dfe7',seed),rough,1.)

    def hardware(self,lo,hi,rough,metal,spec=.45):
        worn=self.noise(self.p,2.63,2.1,'Exposure on fittings')
        tooth=self.noise(self.p,93.1,1.8,'Finish grain')
        col=self.mix(lo,hi,self.band(worn,.224,.69,.035,.947))
        self.bump(tooth,.28,.0016)
        return self.done(col,self.band(tooth,.271,.693,rough-.075,rough+.092),metal,spec)


def box(bm,slot,x,y,z,dx,dy,dz,tilt=0.,turn=0.):
    """Add a closed chamfer-ready box to a shared bmesh in building space."""
    st,ct=sin(tilt),cos(tilt)
    sa,ca=sin(turn),cos(turn)
    corners=[]
    for side in (-1,1):
        for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)):
            a=sx*dx*.5
            b=(sy*dy*ct-side*dz*st)*.5
            c=(sy*dy*st+side*dz*ct)*.5
            corners.append(bm.verts.new((x+a*ca-b*sa,y+a*sa+b*ca,z+c)))
    for face in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        bm.faces.new([corners[j] for j in face]).material_index=slot


def replace_shades(obj):
    """Five linked window types. Reuse the tie rods, open up the solid sheet."""
    mesh=obj.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    nickel=mesh.materials.find('nickel')
    bronze=mesh.materials.find('bronze')
    backing=set()
    for f in bm.faces:
        if f.material_index==nickel:
            backing.update(v for v in f.verts if v.co.y < 0.)
    if len(backing)!=8:
        bm.free()
        return
    bmesh.ops.delete(bm,geom=list(backing),context='VERTS')
    # Dimensionless sash X and Z are scaled by each opening. Depth is in m.
    for j in range(4):
        y=-.577+.153*j
        z=.388+(y+.608)*.092/.56+.007
        box(bm,nickel,0.,y,z,1.004,.089,.009,tilt=.244)
        box(bm,nickel,0.,y-.042,z-.007,1.004,.008,.011)
    # Thinner rear glazing beads and the lower operable sash rail.
    box(bm,bronze,0.,.032,-.278,.996,.062,.017)
    for x in (-.474,.474):
        box(bm,bronze,x,.032,-.009,.009,.062,.975)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def trim_bridge(obj):
    """Retain drip caps and divide the large shared sheet at its mullions."""
    mesh=obj.data
    t=np.asarray(obj.matrix_world)
    fwd=t[:3,:3].T @ AXES
    offset=(t[:3,3]-CORNER) @ AXES
    inv=np.linalg.inv(fwd)
    steel=mesh.materials.find('steel')
    for v in {v for p in mesh.polygons if p.material_index==steel for v in p.vertices}:
        vec=mesh.vertices[v]
        p=np.array(vec.co) @ fwd+offset
        if p[0]<-24.7:
            p[0]=-24.956+(p[0]+24.83)*.179
        elif p[0]>-15.46:
            p[0]=-15.21+(p[0]+15.336)*.179
        else:
            continue
        p[2]+=.214
        vec.co=(p-offset) @ inv
    mesh.update()
    # A single reflecting plane spanning eleven metres gave one continuous
    # highlight. Split at the frame centrelines, with millimetres of fitting
    # tolerance under the real beads. Do not shift the visible frame itself.
    bm=bmesh.new()
    bm.from_mesh(mesh)
    gl=mesh.materials.find('glazing')
    rng=np.random.default_rng(92137)
    for face in list(bm.faces):
        if face.material_index!=gl:
            continue
        xyz=np.array([v.co[:] for v in face.verts]) @ fwd+offset
        lo,hi=xyz.min(0),xyz.max(0)
        if hi[0]>-24.7 or hi[1]-lo[1]<10.:
            continue
        up=face.normal.copy()
        old=list(face.verts)
        bm.faces.remove(face)
        for vert in old:
            if not vert.link_faces:
                bm.verts.remove(vert)
        ys=np.linspace(lo[1],hi[1],9)
        zs=[lo[2],lo[2]+1.2255,lo[2]+2.045,hi[2]]
        for a,b in zip(ys,ys[1:]):
            for z0,z1 in zip(zs,zs[1:]):
                delta,lean,twist=rng.uniform(-.0034,.0034,3)
                x=lo[0]+delta
                coords=[(x-lean-twist,a,z0),(x+lean-twist,b,z0),
                        (x+lean+twist,b,z1),(x-lean+twist,a,z1)]
                pane=bm.faces.new([bm.verts.new((q-offset) @ inv) for q in coords])
                pane.material_index=gl
                pane.normal_update()
                if pane.normal.dot(up)<0:
                    pane.normal_flip()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def details(sc,palette):
    """Real shadows from drip flashing, transoms, rain pipe and soffit trim."""
    bm=bmesh.new()
    mats=list(palette)

    def piece(key,*args,**kwargs):
        box(bm,mats.index(key),*args,**kwargs)

    # The bridge plate underside is at 4.484 m. The folded trim and flush
    # square fittings are unlit in daytime. No extra light sources.
    for x in (-24.901,-15.27):
        piece('gasket',x,-1.2535,4.469,.041,10.58,.039)
        piece('frame',x,-1.2535,4.481,.079,10.59,.034)
    for x in (-22.586,-17.589):
        for y in (-3.56,1.36):
            piece('gasket',x,y,4.475,.492,.492,.029)
            piece('alloy',x,y,4.456,.46,.46,.021)
            piece('lens',x,y,4.445,.394,.394,.009)
            for s in (-1.,1.):
                piece('drain',x+.213*s,y,4.442,.011,.355,.009)
    # Dark anodised frames with small glazing beads, partly-openable bays
    # and rails visible through the lower portion of the gallery.
    for i in range(3):
        z=i*4.148
        piece('frame',-25.015,-1.253,7.821+z,.093,10.88,.061)
        piece('gasket',-25.052,-1.253,7.784+z,.016,10.849,.015)
        piece('frame',-25.042,-1.253,5.937+z,.064,10.88,.052)
        piece('gasket',-25.041,-1.253,6.961+z,.025,10.85,.015)
        for j in range(8):
            y=-6.667+(j+.5)*(10.828/8)
            piece('alloy',-24.687,y,5.419+z,.027,.027,.94)
            if j in (0,2,5,7):
                piece('frame',-25.015,y,7.401+z,.093,.051,.782)
                piece('frame',-25.015,y,6.435+z,.093,.046,1.043)
            if j in (1,6):
                piece('frame',-25.015,y-.275,7.393+z,.092,.043,.832)
        piece('frame',-25.066,-1.253,4.805+z,.057,10.857,.021)
        piece('gasket',-25.061,-1.253,5.666+z,.051,10.867,.016)
    # Rainwater goods at the junction of the bridge with the A wing.
    x,y=-25.382,-6.486
    piece('drain',x,y,8.55,.099,.123,16.736)
    piece('drain',x+.112,y,16.929,.329,.142,.16)
    piece('drain',x,y+.092,.19,.102,.289,.108,tilt=-.658)
    piece('gasket',x,y+.18,.128,.112,.087,.117)
    piece('alloy',x,y+.188,.118,.12,.087,.097)
    piece('gasket',x,y+.293,.052,.357,.463,.012)
    for j in range(12):
        piece('frame',x,y+.087+j*.037,.06,.344,.016,.012)
    for s in (-1.,1.):
        piece('frame',x+.17*s,y+.293,.06,.016,.469,.013)
    for j in range(9):
        z=.49+1.924*j
        piece('frame',x,y-.149,z,.045,.328,.044)
        piece('alloy',x,y,z,.114,.138,.037)
        piece('frame',x,y-.264,z,.121,.039,.117)
    for side in (-1.,1.):
        piece('frame',x+.043*side,y+.061,8.55,.007,.007,16.698)
    # Granite capping at the four bearing shoes, clear of the cycle lane.
    for x in (-24.454,-15.712):
        for y in (-6.035,3.529):
            piece('ledge',x,y,.425,.674,.668,.049)
            piece('gasket',x,y,.397,.657,.65,.014)
    # A shallow dressed kerb on the paved side only. The green strip and
    # all walking surfaces retain their original limits and elevations.
    for a,b in (((-35.48,1.824),(-24.115,1.64)),((-24.115,1.64),(-14.298,1.915))):
        vec=np.subtract(b,a)
        L=np.linalg.norm(vec)
        angle=np.arctan2(vec[1],vec[0])
        count=round(L/.772)
        for j in range(count):
            xx,yy=a+(j+.5)*vec/count
            piece('ledge',xx,yy+.089,.056,L/count-.008,.166,.044,turn=angle)
            piece('gasket',xx,yy+.005,.053,L/count-.003,.009,.044,turn=angle)
    mesh=bpy.data.meshes.new('J03 • 闪缝与檐口')
    for key in mats:
        mesh.materials.append(palette[key])
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    ob=bpy.data.objects.new(mesh.name,mesh)
    sc.collection.objects.link(ob)
    ob.location=CORNER
    ob.rotation_euler.z=ROT
    bevel=ob.modifiers.new('Folded edges','BEVEL')
    bevel.width=.0026
    bevel.segments=1
    bevel.limit_method='ANGLE'
    return len(mesh.polygons)


def assign(obj,table):
    mats=obj.data.materials
    for i,src in enumerate(mats):
        if src.name in table:
            mats[i]=table[src.name]


def add(sc,cam,spec):
    if spec.get('key')!='J03' or sc.get('J03 finish'):
        return
    def metal(name,*arg):
        return Finish(name,False).hardware(*arg)

    hardware={
        'frame':metal('烤漆窗梃','49272b','6d413b',.297,.706),
        'alloy':metal('阳极氧化铝','8c979f','bac0c2',.288,.638),
        'drain':metal('排水立管','a99f96','d4d0c9',.411,.252),
        'gasket':metal('收口胶条','252427','403631',.58,.017),
        'ledge':metal('花岗石压顶','77746f','aaa597',.622,.017),
        'lens':metal('磨砂灯罩','b8b5ab','d7d5cc',.39,.031)}
    glass=Finish('教室窗玻璃',False).glass()
    band=Finish('层间滴水线').plaster('course')
    wings={'terracotta':Finish('外墙砂壁涂料').plaster('wing'),
           'roseDark':band,'glazing':glass,'bronze':hardware['frame'],
           'mortar':Finish('墙脚挑檐').shoe(cap=True),
           'plinth':Finish('花岗石勒脚').shoe()}
    bridge={'terracotta':Finish('连廊面层').plaster('bridge'),
            'roseDark':band,'glazing':Finish('过廊玻璃',False).glass(True),
            'whitepanel':Finish('底面挂板').soffit(),
            'granite':Finish('柱脚').shoe(pier=True),
            'bronze':hardware['frame'],'steel':hardware['frame']}
    sashes={'glazing':glass,'bronze':hardware['frame'],'nickel':hardware['alloy'],
            'cool':metal('调光百叶','787f80','afb1ae',.611,.164),
            'whitepanel':hardware['ledge']}
    scopes=[]
    for obj in list(bpy.data.objects):
        name=obj.name
        if obj.type!='MESH':
            continue
        if name.startswith('第六教学楼') and ' | 外墙 |' in name:
            metric_map(obj,name.split('区')[0][-1])
            assign(obj,wings)
        elif name.startswith('六教 | 空中连廊'):
            if name.endswith('w83689881'):
                trim_bridge(obj)
            metric_map(obj)
            assign(obj,bridge)
        elif name.startswith('原型 | sixth 木窗与遮阳'):
            replace_shades(obj)
            assign(obj,sashes)
        elif name=='建筑散水与场前硬地':
            metric_map(obj)
            assign(obj,{'concrete':Finish('廊下花岗石').paving()})
        elif name=='骑行路':
            metric_map(obj)
            assign(obj,{'road':Finish('沥青面层').road()})
        else:
            continue
        scopes.append(name)
    count=details(sc,hardware)
    sc['J03 finish']=1
    print('J03 finish',len(scopes),'meshes,',count,'detail faces',flush=True)
