"""Opt-in finishes for the two classroom flights and Li Wenzheng Library.

Run after the ground interludes and before film_distance8. Only the named
buildings and fittings change. No scene settings, paths or actors are edited.
All dimensions are in metres except the per-tile and per-lite coordinates.
"""
from math import cos, sin, radians, pi
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from palette import Nodes, rgb
from surface import Surface

TILES = 'Edu • exposed tile'
LITES = 'Edu • glass light'
LIBRARY = '李文正馆 | 北立面'
PRIMARY = ('第一教学楼 | 外墙', '第二教学楼 | 外墙')
TILED = ('陶瓦 | 第一教学楼', '陶瓦 | 第二教学楼')
CLASSROOM = ('第三教学楼', '第四教学楼', '第五教学楼')
FLATS = CLASSROOM + ('文南楼 · 两翼楼板', '泥沙实验室 · ', '人文楼  双层地下',
                     '蒙民伟音乐厅 | 退台屋面')
SASHES = ('原型 | third 木窗与遮阳', '原型 | fourth 木窗与遮阳', '原型 | fifth 木窗与遮阳')


def world_vertices(obj):
    mesh = obj.data
    t = np.asarray(obj.matrix_world)
    coords = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', coords.ravel())
    return coords @ t[:3,:3].T + t[:3,3]


def corner_layer(mesh, name, values):
    """Keep Metric UV active so the original normal maps retain tangents."""
    layers = mesh.uv_layers
    index = layers.active_index
    layer = layers.get(name) or layers.new(name=name, do_init=False)
    layer.data.foreach_set('uv', np.ascontiguousarray(values, dtype=np.float32).ravel())
    if index >= 0:
        layers.active_index = index
    mesh.update()


def tile_exposure(obj):
    """Find the shadow of each actual upper overlap, including hip cut tiles.

    The existing fired-clay meshes contain thousands of individual tiles.
    Work in the coordinate frame of each face, not in a repeating roof image.
    Flat ridge cappings keep an unoccluded mid-curve value.
    """
    mesh = obj.data
    ids = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get('vertex_index', ids)
    points = world_vertices(obj)[ids]
    start = np.empty(len(mesh.polygons), np.int32)
    normals = np.empty((len(start), 3), np.float32)
    mesh.polygons.foreach_get('loop_start', start)
    mesh.polygons.foreach_get('normal', normals.ravel())
    repeat = np.diff(np.r_[start,len(ids)])
    normal = normals @ np.linalg.inv(np.asarray(obj.matrix_world)[:3,:3])
    tangent = np.repeat(np.column_stack((-normal[:,1], normal[:,0])), repeat, axis=0)
    s = np.sum(points[:,:2]*tangent, axis=1)
    data = np.column_stack((s, points[:,2]))
    lo = np.minimum.reduceat(data, start, axis=0)
    hi = np.maximum.reduceat(data, start, axis=0)
    span = hi-lo
    coord = (data - np.repeat(lo,repeat,axis=0))/np.repeat(np.maximum(span,1.e-5),repeat,axis=0)
    visible = (normal[:,2]>.71) & (span[:,1]>.052) & (span[:,1]<.28)
    coord[~np.repeat(visible,repeat)] = .5
    corner_layer(mesh, TILES, coord)
    return int(visible.sum())


def library_lites(obj):
    """Divide light and deposits at the existing horizontal mullions.

    The original quads span several panes, and each entrance opening must
    remain clear. The frame dimensions below match modern.curtainwall.
    """
    mesh = obj.data
    points = world_vertices(obj)
    local = (points - np.array(obj.location)) @ np.array(Matrix.Rotation(radians(183.75),3,'Z'))
    uv = np.full((len(mesh.loops),2),.5,np.float32)
    count = 0
    for face in mesh.polygons:
        mat = mesh.materials[face.material_index].name
        if mat not in ('darkglazing','glazing'):
            continue
        p = local[list(face.vertices)]
        span = np.ptp(p,axis=0)
        if span[2]<.42:
            continue
        a = int(np.argmax(span[:2]))
        if span[a]<.18:
            continue
        rows = min((1,2,3,6,8),key=lambda n:abs(span[2]-2.11*n))
        if abs(span[2]-5.22)<.04:
            rows = 3
        if abs(span[2]-14.318)<.04:
            rows = 8
        uv[list(face.loop_indices),0] = (p[:,a]-p[:,a].min())/span[a]
        uv[list(face.loop_indices),1] = (p[:,2]-p[:,2].min())*rows/span[2]
        count += rows
    corner_layer(mesh,LITES,uv)
    return count


class Skin(Surface):
    """A private copy of an existing shader. Preserve unmodified channels."""
    def __init__(self, src, key, finish):
        self.k = src.name
        self.mat = src.copy()
        self.mat.name = f'{key} • {finish} • {src.name}'
        self.n = n = Nodes.__new__(Nodes)
        n.mat = self.mat
        n.tree = self.mat.node_tree
        n.ns, n.links = n.tree.nodes, n.tree.links
        self.C, self.N = n.conn, n.node
        self.bs = next(k for k in n.ns if k.type=='BSDF_PRINCIPLED')
        self.out = next(k for k in n.ns if k.type=='OUTPUT_MATERIAL' and k.is_active_output)
        self.geo = next((k for k in n.ns if k.type=='NEW_GEOMETRY'),None)
        if self.geo is None:
            self.geo = self.N('NewGeometry',0,0)
        self.p = self.geo.outputs['Position']
        self.z = self.split(self.p)[2]
        self.island = self.geo.outputs['Random Per Island']
        self.tint = self.up(self.bs,'Base Color')
        self.rough = self.up(self.bs,'Roughness')
        self.nor = self.up(self.bs,'Normal')

    def up(self,node,key):
        port = node.inputs[key]
        if port.is_linked:
            return port.links[0].from_socket
        if key=='Normal':
            return None
        v = port.default_value
        return tuple(v) if hasattr(v,'__len__') else v

    def uv(self, label):
        src = self.N('UVMap',0,0,label)
        src.uv_map = label
        return self.split(src.outputs[0])[:2]

    def scalar(self,key,scale):
        # A single additional lookup, projected in world metres. Box sampling
        # is only used for the mineral texture on vertical facade surfaces.
        tex = self.n.image(key,'albedo',self.vec('SCALE',self.p,1./scale),0,0)
        if key=='rough_concrete':
            tex.node.projection='BOX'
            tex.node.projection_blend=.083
        mono = self.N('RGBToBW',0,0)
        self.C(mono,0,tex)
        return mono.outputs[0]

    def finish(self):
        self.C(self.bs,'Base Color',self.tint)
        self.C(self.bs,'Roughness',self.rough)
        if self.nor is not None:
            self.C(self.bs,'Normal',self.nor)
        self.arrange()
        return self.mat

    def clay(self, first):
        m,b=self.math,self.band
        u,v=self.uv(TILES)
        # Restrain the per-island contrast of the base shader, then restore
        # the directional relief at the head and thumb of each tile.
        trough=m('MINIMUM',u,m('SUBTRACT',1.,u))
        side=b(trough,.009,.125,.63,1.)
        lip=b(v,.012,.116,1.195,1.)
        overlap=b(v,.818,.99,1.,.568)
        run=self.noise(self.vec('MULTIPLY',self.p,(.154,1.035,.123)),1.,2.4,
                       'Water following the eastern slope',.134)
        old=self.noise(self.p,.117,2.4,'Maintenance and weathering',.218)
        stone=self.mix('78685d','9a8876',b(old,.25,.73)) if first else self.mix('71655c','8e7a6c',b(old,.25,.73))
        col=self.mix(self.tint,stone,.387)
        col=self.mult(col,(.798,.875,.968))
        col=self.mult(col,b(run,.277,.719,.796,1.094))
        col=self.mult(col,m('MULTIPLY',side,m('MULTIPLY',lip,overlap)))
        if first:
            col=self.mult(col,b(self.z,13.23,13.86,.67,1.))
        self.tint=col
        self.rough=self.mix(self.rough,b(run,.253,.715,.727,.491),.381)
        self.C(self.bs,'Specular IOR Level',b(v,.634,.94,.307,.122))

    def membrane(self,variant):
        # Keep the authored rolls, flashings, repairs and roof-ponding atlas.
        # Aerial scale emphasises differing contractor lots and sun exposure.
        m,b=self.math,self.band
        hue = {'wen':(.771,.83,.893), 'five':(.932,.901,.837),
               'four':(.819,.876,.913), 'three':(.969,.953,.923),
               'concert':(.81,.832,.837),'lab':(.779,.835,.896)}.get(variant,(.926,.927,.945))
        lot=self.noise(self.p,.093,2.26,'Aging between service visits',.194)
        stain=self.scalar('dirty_concrete',12.183)
        weather=m('MULTIPLY_ADD',lot,.623,m('MULTIPLY',stain,.779))
        self.tint=self.mult(self.tint,hue)
        self.tint=self.mult(self.tint,b(weather,.34,.665,.729,1.191))
        self.rough=self.mix(self.rough,b(weather,.293,.694,.569,.838),.369)
        if self.k=='rooflight':
            self.tint=self.mult(self.tint,(.81,.884,.892))
            self.rough=self.mix(self.rough,.369,.29)
        if self.k=='metalroof':
            self.rough=self.mix(self.rough,.316,.435)
            self.C(self.bs,'Specular IOR Level',.384)

    def render_coat(self,kind):
        m,b=self.math,self.band
        grain=self.scalar('rough_concrete',1.582 if kind=='library' else 2.389)
        runoff=self.noise(self.vec('MULTIPLY',self.p,(1.715,1.715,.208)),1.,2.68,
                          'Dust washed from ledges',.112)
        age=self.noise(self.p,.178,2.56,'Sheltered and exposed bays',.103)
        shade=self.mix((.781,.802,.863),(1.043,1.056,1.049),b(age,.277,.714))
        col=self.mult(self.tint,shade)
        col=self.mult(col,b(grain,.29,.65,.793,1.207),.716)
        col=self.mult(col,b(runoff,.317,.705,.815,1.078))
        if self.k=='cream' and kind=='one':
            col=self.mult(col,(.851,.897,.941))
            col=self.mult(col,b(self.z,12.53,13.099,1.,.577))
            lift=m('FLOORED_MODULO',m('SUBTRACT',1.533,self.z),4.167)
            col=self.mult(col,b(lift,.021,.514,.668,1.))
        if self.k=='plinth' and kind=='one':
            col=self.mix(col,'9d9d97',b(self.z,.69,.991,.438,0.))
            col=self.mult(col,b(self.z,.081,.426,.573,1.))
        if self.k=='terracotta':
            # Reduce the clipped orange under raking light on the concert hall.
            col=self.mult(col,(.713,.821,.915))
            col=self.mult(col,b(self.z,.47,2.65,.683,1.))
        if self.k in ('whitepanel','white','limestone','warmGranite'):
            col=self.mult(col,(.881,.895,.906))
        self.tint=col
        self.rough=self.mix(self.rough,b(grain,.335,.616,.784,.496),.341)
        self.bump(grain,.171,.0061,'Fine mineral finish')

    def brick(self,north=False):
        # Offset by integral stretchers and courses so lighting, roughness and
        # colour stay in register. Avoid periodic clusters on long piers.
        m,b=self.math,self.band
        field=self.noise(self.p,.547,2.15,'Fired lots',.241)
        fac=b(field,.436,.574)
        for node in list(self.n.ns) if north else ():
            if node.type!='TEX_IMAGE' or not node.image or not node.image.name.startswith('red_brick_03_'):
                continue
            source=node.outputs[0]
            ports=[link.to_socket for link in source.links]
            if not ports or not node.inputs['Vector'].is_linked:
                continue
            co=self.up(node,'Vector')
            alt=self.N('TexImage',0,0,'Bonded brick variation')
            alt.image=node.image
            self.C(alt,'Vector',self.vec('ADD',co,(2./5.,6./14.,0.)))
            mixed=self.mix(source,alt.outputs[0],fac)
            for port in ports:
                self.n.links.new(mixed,port)
        run=self.noise(self.vec('MULTIPLY',self.p,(3.449,3.449,.276)),1.,2.7,
                       'Water below coping',.103)
        self.tint=self.mult(self.tint,b(field,.272,.712,.853,1.117))
        self.tint=self.mult(self.tint,b(run,.31,.691,.819,1.061))
        if north:
            self.tint=self.mult(self.tint,(1.153,1.111,1.039))
            self.tint=self.mult(self.tint,b(self.z,12.316,12.841,1.,.546))
            self.tint=self.mult(self.tint,b(self.z,.51,1.5,.71,1.))
        self.rough=self.mix(self.rough,b(run,.315,.718,.531,.817),.256)

    def sash(self):
        # Retain the interior curtains, opening angles and the period-specific
        # coatings. Separate rooms on the repeated instanced classroom windows.
        m,b=self.math,self.band
        sh=next((n for n in self.n.ns if n.type=='MIX_SHADER'),None)
        if sh is None:
            return
        obj=self.N('ObjectInfo',0,0).outputs['Random']
        seed=m('MULTIPLY_ADD',obj,.637,m('MULTIPLY',self.island,.363))
        if self.k.startswith('sashcoat'):
            seed=self.island
        mask=self.up(sh,0)
        self.C(sh,0,m('MULTIPLY',mask,b(seed,.087,.917,.806,1.62),limit=True))
        self.tint=self.mult(self.tint,self.mix((.729,.911,.985),(.982,.981,.947),seed))
        self.rough=self.mix(self.rough,b(seed,.143,.896,.027,.091),.467)

    def curtainwall(self):
        # The broad north-facing lites originally mixed only 9-17 percent of
        # transmitted light into a dark metal surface. Show the built reading
        # rooms through tinted glass, retaining the existing unglazed doorway.
        m,b=self.math,self.band
        u,row=self.uv(LITES)
        pane=self.N('TexWhiteNoise',0,0,'Each panel has its own coating')
        pane.noise_dimensions='1D'
        self.C(pane,'W',m('MULTIPLY_ADD',self.island,175.81,m('FLOOR',row)))
        seed=pane.outputs[0]
        v=m('FRACT',row)
        edge=m('MINIMUM',m('MINIMUM',u,m('SUBTRACT',1.,u)),m('MINIMUM',v,m('SUBTRACT',1.,v)))
        dirt=self.noise(self.vec('MULTIPLY',self.p,(8.91,8.91,.854)),1.,2.5,'Faint cleaning marks')
        dust=m('MULTIPLY',b(edge,.003,.076,1.,.081),b(dirt,.324,.736,.11,.868))
        self.nor=None
        bow=self.noise(self.p,.778,2.1,'Polished glass deflection')
        self.bump(bow,.391,.0095)
        self.bump(dust,.155,.00157)
        dark=self.k=='darkglazing'
        tr=self.N('BsdfTransparent',0,0,'Solar control laminate')
        tint=self.mix((.477,.584,.628),(.793,.841,.835),seed) if dark else self.mix((.779,.862,.889),(.961,.971,.971),seed)
        self.C(tr,0,self.mult(tint,b(dust,0.,1.,1.,.731)))
        cosine=self.thin(1.515)
        reflection=m('MULTIPLY_ADD',cosine,1.451,
                     b(seed,.04,.98,.326,.143) if dark else b(seed,.04,.98,.106,.036),limit=True)
        paths=self.N('LightPath',0,0)
        reflection=m('MULTIPLY',reflection,m('SUBTRACT',1.,paths.outputs['Is Shadow Ray']))
        self.C(self.bs,'Metallic',.916 if dark else 1.)
        self.C(self.bs,'Coat Weight',.066 if dark else .0)
        # Remove inherited links overriding the material settings above.
        for port in ('Metallic','Coat Weight'):
            for link in list(self.bs.inputs[port].links):
                self.n.links.remove(link)
        self.tint=self.mix('7496ac','b9cbd7',seed) if dark else self.mix('a0c0d1','d3e0e3',seed)
        self.rough=m('MULTIPLY_ADD',dust,.156,b(seed,.085,.931,.042,.099))
        sh=self.N('MixShader',0,0,'Reflected neighbourhood and real reading rooms')
        self.C(sh,0,reflection)
        self.C(sh,1,tr.outputs[0])
        self.C(sh,2,self.bs.outputs[0])
        self.C(self.out,0,sh.outputs[0])

    def iron(self):
        patina=self.noise(self.p,2.24,2.1,'Dark anodised rails')
        self.tint=self.mult(self.tint,self.band(patina,.231,.68,.663,1.308))
        self.rough=self.mix(self.rough,self.band(patina,.231,.68,.261,.463),.589)

    def varnish(self):
        # Only the wooden outside frame, not the exhibition graphics.
        grain=self.n.image('wood_table_worn','albedo',self.vec('SCALE',self.p,.746),0,0)
        grain.node.projection='BOX'
        grain.node.projection_blend=.086
        mono=self.N('RGBToBW',0,0)
        self.C(mono,0,grain)
        patina=mono.outputs[0]
        self.tint=self.mult(self.tint,self.band(patina,.019,.067,.735,1.283))
        self.rough=self.mix(self.rough,self.band(patina,.025,.069,.548,.273),.625)
        self.bump(patina,.363,.0094)


def fitting(name,low,high,roughness,metallic):
    mat=bpy.data.materials.new('Edu • '+name)
    mat.use_nodes=True
    n=Nodes(mat)
    c=n.conn
    out=n.node('OutputMaterial',780,0)
    bs=n.node('BsdfPrincipled',457,0)
    p=n.node('NewGeometry',-896,0).outputs['Position']
    age=n.noise(p,2.03,-562,72,2.4).outputs['Fac']
    colour=n.mix('MIX',rgb(low),rgb(high),age,-131,47)
    c(bs,'Base Color',colour)
    c(bs,'Roughness',roughness)
    c(bs,'Metallic',metallic)
    c(out,0,bs.outputs[0])
    return mat


class Parts:
    """A single lightweight mesh per group of small static components."""
    def __init__(self,materials):
        self.mat=materials
        self.ids={k:i for i,k in enumerate(materials)}
        self.bm=bmesh.new()
        self.origin=np.zeros(3)
        self.axes=np.eye(3)

    def basis(self,origin,axis):
        self.origin=np.array(origin)
        x,y=axis
        self.axes=np.array([[x,y,0.],[-y,x,0.],[0.,0.,1.]])

    def vertex(self,p):
        return self.bm.verts.new(self.origin+p@self.axes)

    def face(self,tag,verts):
        self.bm.faces.new(verts).material_index=self.ids[tag]

    def box(self,tag,x,y,z,w,d,h):
        half=np.array([w,d,h])*.5
        v=[self.vertex(np.array([x,y,z])+half*(a,b,c))
           for c in (-1,1) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for f in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.face(tag,[v[i] for i in f])

    def sweep(self,tag,y,r,profile):
        prev=None
        n=12
        for x,z,t in profile:
            ring=[self.vertex(np.array([x-r*sin(t)*sin(a),y+r*cos(a),z+r*cos(t)*sin(a)]))
                  for a in [2*pi*i/n for i in range(n)]]
            if prev is None:
                self.face(tag,ring[::-1])
            else:
                for i in range(n):
                    self.face(tag,[prev[i-1],prev[i],ring[i],ring[i-1]])
            prev=ring
        self.face(tag,prev)

    def link(self,sc,name,origin=(0.,0.,0.),angle=0.):
        mesh=bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mat in self.mat.values():
            mesh.materials.append(mat)
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        sc.collection.objects.link(ob)
        ob.location=origin
        ob.rotation_euler.z=angle
        return ob


def north_screen(sc,obj):
    """A few partially lowered shades inside the masonry grid.

    Reuse the frame pitch and real floor heights. Both small blind housings
    and cap beads overlap the metal extrusions. The doorway and sign area
    are kept clear. No cards in front of the curtain wall and no new lights.
    """
    metal=fitting('窗套深铜','332f2e','59493d',.337,.608)
    shadow=fitting('防水收边','242327','37383a',.551,.26)
    ivory=fitting('柔光织物','a8a699','c4c0b3',.771,.03)
    grey=fitting('织物背衬','787e7a','a6a6a0',.829,.01)
    pieces=Parts({'frame':metal,'trim':shadow,'ivory':ivory,'grey':grey})
    # The 45 metre coping underside is at 12.662 in the local north frame.
    pieces.box('trim',7.703,-1.013,12.652,45.072,.064,.043)
    pieces.box('frame',7.703,-1.045,12.663,45.070,.021,.032)
    drops=0
    for x0,x1,n,shades in (
        (-14.52,-4.117,8,{0:{0:.46,1:.55},1:{2:1.12,3:1.16,7:.4},2:{5:.683,6:.371}}),
        (4.095,29.884,19,{0:{12:.467},1:{1:.64,4:.358,5:.841,14:.834},
                        2:{0:.394,3:.942,4:1.137,8:.32,9:.757,13:.525,14:.544}})):
        step=(x1-x0)/n
        for i in range(n+1):
            x=x0+i*step
            pieces.box('trim',x,.647,6.471,.047,.025,12.77)
            pieces.box('frame',x-.021,.637,6.471,.012,.017,12.77)
        for floor,screens in shades.items():
            transom=.053+(floor+1)*(12.889-.053)/3.
            for j,drop in screens.items():
                x=x0+(j+.5)*step
                z=transom-(.237 if floor<2 else .116)
                pieces.box('frame',x,.808,z,step-.023,.128,.099)
                pieces.box('ivory' if floor==2 or j%3 else 'grey',x,.854,
                           z-.039-.5*drop,step-.099,.016,drop)
                pieces.box('trim',x,.854,z-.035-drop,step-.094,.031,.024)
                drops+=1
    # Entrance tower lights are divided into five larger bays.
    for j in range(6):
        x=-4.16+1.664*j
        pieces.box('trim',x,.689,6.038,.056,.018,5.177)
        pieces.box('frame',x,.716,10.76,.048,.019,4.197)
    ob=pieces.link(sc,'J04 • 北幕墙压条与室内卷帘',obj.location,radians(183.75))
    # Original raised bronze letters. Restrict the dark patina to the wall
    # behind the globe lamp and left of the entrance, preserving other rails.
    loc=(world_vertices(obj)-np.array(obj.location)) @ np.array(Matrix.Rotation(radians(183.75),3,'Z'))
    me=obj.data
    old=me.materials.find('iron')
    patch=[]
    for face in me.polygons:
        if face.material_index!=old:
            continue
        x,y,z=loc[list(face.vertices)].mean(axis=0)
        if -10.503<x<-4.283 and -.565<y<-.321 and 1.717<z<3.619:
            patch.append(face.index)
    if patch:
        nameplate=fitting('馆名字牌','16181a','372d27',.381,.65)
        me.materials.append(nameplate)
        for index in patch:
            me.polygons[index].material_index=len(me.materials)-1
        me.update()
    return len(ob.data.polygons),drops,len(patch)


# Measured clear roof areas from the five teaching blocks. The sweep test
# below is repeated against the loaded stage, including its existing vents.
RUNS = (
    ('文南楼',15.326,(-91.,-40.),(-75.,-39.424),.099),
    ('第四教学楼',16.583,(-81.14,26.196),(-65.75,26.72),.112),
    ('第五教学楼',13.136,(-138.,24.),(-138.767,37.),.089),
    ('第三教学楼一、二段',12.943,(24.,38.),(23.36,54.),.094),
    ('第三教学楼三段',19.816,(-1.156,84.93),(16.334,85.681),.105),
)


def roof_rays(sc):
    """Build a BVH for the actual roofs, equipment and parapets, no Cycles."""
    verts=[];faces=[];hits=[]
    for obj in sc.objects:
        if obj.type!='MESH' or obj.hide_render:
            continue
        if not obj.name.startswith(CLASSROOM+('文南楼','屋面配管')):
            continue
        mesh=obj.data
        if not mesh.polygons:
            continue
        p=world_vertices(obj)
        if len(p)==0 or p[:,2].max()<12.921:
            continue
        offset=len(verts)
        verts.extend(p.tolist())
        height=p[:,2]
        for f in mesh.polygons:
            if max(height[i] for i in f.vertices)<12.921:
                continue
            faces.append([i+offset for i in f.vertices])
            hits.append((obj.name,mesh.materials[f.material_index].name))
    if not faces:
        return None,None
    return BVHTree.FromPolygons(verts,faces),hits


def checked_run(bvh,tags,run):
    owner,z,a,b,r=run
    a,b=np.array(a),np.array(b)
    length=np.linalg.norm(b-a)
    x,y=(b-a)/length
    # All sleeper corners and both pipe runs must fall on one continuous
    # flat section, with at least 10 cm clearance from neighbouring plant.
    for u in np.linspace(-.54,length+.54,int(length/.096)+4):
        for v in (-.56,-.372,-.198,0.,.198,.372,.56):
            x0,y0=a+(u*x-v*y,u*y+v*x)
            p,n,i,_=bvh.ray_cast((x0,y0,z+12.),(0.,0.,-1.),12.012)
            if p is None or abs(p.z-z)>.002 or n.z<.999:
                return None
            if tags[i][1]!='roof' or not tags[i][0].startswith(owner):
                return None
    return a,length,x,y


def roof_runs(sc):
    bvh,tags=roof_rays(sc)
    accepted=[]
    if bvh is None:
        return accepted
    materials={
        'jacketing':fitting('薄锌皮','797977','b5b5ae',.362,.641),
        'cap':fitting('管套接缝','4a5359','646b6d',.428,.701),
        'flashing':fitting('卷材加铺层','424145','605d59',.827,.025),
        'foot':fitting('预制支墩','89857a','a69f8e',.773,.047)}
    pieces=Parts(materials)
    for run in RUNS:
        owner,z,a,b,r=run
        clear=checked_run(bvh,tags,run)
        if clear is None:
            continue
        a,L,x,y=clear
        pieces.basis((*a,z),(x,y))
        accepted.append(owner)
        # Membrane patches at both penetrations. The pipe jacket bends down
        # into its sleeve on each end. Nothing terminates in empty space.
        for u in (0.,L):
            pieces.box('flashing',u,0.,.009,.813,.911,.023)
            pieces.box('cap',u,0.,.045,.387,.727,.061)
        spans=round(L/(1.91+4.5*(r-.085)))
        for j in range(1,spans):
            u=L*j/spans
            pieces.box('flashing',u,0.,.01,.424,.814,.025)
            pieces.box('foot',u,0.,.106,.217,.718,.181)
            pieces.box('cap',u,0.,.211,.16,.743,.039)
        for s,rad in ((-.163,r),(.163,r*.74)):
            height=.23+rad
            bend=.222
            profile=[(0.,.041,pi/2.)]
            for t in np.linspace(pi/2.,0.,6):
                profile.append((bend-bend*sin(t),height-bend+bend*cos(t),t))
            for t in np.linspace(0.,-pi/2.,6):
                profile.append((L-bend-bend*sin(t),height-bend+bend*cos(t),t))
            profile.append((L,.041,-pi/2.))
            pieces.sweep('jacketing',s,rad,profile)
            for u in np.arange(.947 if s<0 else 1.374,L-.36,2.763):
                pieces.sweep('cap',s,rad+.011,[(u-.033,height,0.),(u+.033,height,0.)])
    if accepted:
        pieces.link(sc,'J02 • 屋面保温管与支墩')
    else:
        pieces.bm.free()
    return accepted


def scope(key, name):
    if key=='J01':
        if name.startswith(TILED):
            return 'clay1' if name.startswith(TILED[0]) else 'clay2'
        if name.startswith(PRIMARY):
            return 'one' if name.startswith(PRIMARY[0]) else 'two'
    if key=='J02':
        if name.startswith(SASHES):
            return 'sash'
        if name.startswith(FLATS) or name.startswith('蒙民伟音乐厅 | 十五折面'):
            if name.startswith('第三教学楼'): return 'three'
            if name.startswith('第四教学楼'): return 'four'
            if name.startswith('第五教学楼'): return 'five'
            if name.startswith('文南楼'): return 'wen'
            if name.startswith('蒙民伟音乐厅'): return 'concert'
            if name.startswith('泥沙实验室'): return 'lab'
            return 'other'
    if key=='J04':
        if name.startswith(LIBRARY):
            return 'library'
        if name.startswith('李文正馆 | 双层外围护'):
            return 'return'
        if name.startswith('校园展栏 • 清华园讲堂'):
            return 'frame'
    return None


def channel(key,group,k):
    if group.startswith('clay'):
        return 'clay' if k.startswith('fired_buff') else None
    if group=='frame':
        return 'varnish' if k=='paint_563629' else None
    if group=='library' and k in ('glazing','darkglazing'):
        return 'curtainwall'
    if group=='library' and k=='iron':
        return 'iron'
    if k=='glazing' or k.startswith('sashcoat'):
        return 'sash'
    if group=='sash':
        return None
    if key=='J02' and k in ('roof','rooflight','metalroof'):
        return 'membrane'
    if k in ('rosebrick','redbrick','oldbrick','oxblood','honeybrick'):
        return 'brick'
    if k in ('whitepanel','warmGranite','cream','limestone','sandpanel','plinth','granite','terracotta'):
        return 'render_coat'
    if group=='return' and k=='white':
        return 'render_coat'
    return None


def add(sc,cam,spec):
    key=spec.get('key')
    if key not in ('J01','J02','J04') or sc.get('edu_finish'):
        return
    surfaces={}
    changed=[]
    note={}
    if key=='J02':
        note['runs']=roof_runs(sc)
    # Include linked sash prototypes which are intentionally hidden from the
    # camera but referenced by the geometry node instance clouds.
    for ob in list(bpy.data.objects):
        if ob.type!='MESH':
            continue
        group=scope(key,ob.name)
        prototype=group in ('sash','frame')
        if not group or (ob.hide_render and not prototype):
            continue
        if prototype and ob.data.users>1:
            ob.data=ob.data.copy()
        if group.startswith('clay') or group=='library':
            if ob.data.users>1:
                ob.data=ob.data.copy()
            if group=='library':
                note['lites']=library_lites(ob)
                note['screen_faces_blinds_letters']=north_screen(sc,ob)
            else:
                note[group]=tile_exposure(ob)
        touched=False
        for slot in ob.material_slots:
            src=slot.material
            if src is None or src.node_tree is None:
                continue
            op=channel(key,group,src.name)
            if not op or not any(n.type=='BSDF_PRINCIPLED' for n in src.node_tree.nodes):
                continue
            context=group if op in ('membrane','render_coat','clay','brick') else op
            stamp=(src,context)
            if stamp not in surfaces:
                layer=Skin(src,key,context)
                if op=='clay':
                    layer.clay(group=='clay1')
                elif op=='brick':
                    layer.brick(group=='library')
                elif op in ('membrane','render_coat'):
                    getattr(layer,op)(group)
                else:
                    getattr(layer,op)()
                surfaces[stamp]=layer.finish()
            # Mesh slots survive Object Info in the linked geometry-node
            # prototypes. Building slots are isolated at the object level.
            slot.link='DATA' if prototype else 'OBJECT'
            slot.material=surfaces[stamp]
            touched=True
        if touched:
            changed.append(ob.name)
    sc['edu_finish']=key
    print('EDU FINISH',key,'meshes',len(changed),'shaders',len(surfaces),note,flush=True)
