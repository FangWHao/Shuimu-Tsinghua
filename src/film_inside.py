"""Build the two interior units from the project's detailed, already shaded local sets."""
from pathlib import Path
import json, sys, math
import bpy
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
sys.dont_write_bytecode = True
UNITS = dict(Hall='chime01', Reading='librariesfinal')


def hall_pos(x,y,z):
    a=math.radians(3.03)
    return Vector((-318.56+math.cos(a)*x-math.sin(a)*y,160.17+math.sin(a)*x+math.cos(a)*y,z+.105))


def practical(sc, title, point, aim, color, power, size, height=None, spread=145):
    d=bpy.data.lights.new(title,'AREA')
    d.energy=power
    d.color=color
    d.size=size
    d.shape='RECTANGLE' if height else 'DISK'
    if height: d.size_y=height
    d.spread=math.radians(spread)
    ob=bpy.data.objects.new(title,d)
    sc.collection.objects.link(ob)
    ob.location=point
    ob.rotation_euler=(Vector(aim)-Vector(point)).to_track_quat('-Z','Y').to_euler()
    return ob


def tint(mat,rgb):
    tree=bpy.data.materials[mat].node_tree
    bs=tree.nodes[mat]
    base=bs.inputs['Base Color']
    source=base.links[0].from_socket
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.name=mix.label='Interior dye'
    mix.blend_type='MULTIPLY'
    mix.location=bs.location+Vector((-235,260))
    mix.inputs[0].default_value=1.
    mix.inputs[2].default_value=(*rgb,1.)
    tree.links.new(source,mix.inputs[1])
    tree.links.new(mix.outputs[0],base)
    return bs


class Detail:
    """Small solid joinery and turned brass in local, metre-scale coordinates."""
    def __init__(self, name, origin, angle=0):
        self.name=name
        self.origin=Vector(origin)
        self.angle=angle
        self.vertices=[]
        self.faces=[]
        self.appearance=[]

    def face(self, mat, vertices, smooth=False):
        self.faces.append(vertices)
        self.appearance.append((mat,smooth))

    def box(self, mat, xyz, dims, rot=None):
        start=len(self.vertices)
        for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                      (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
            p=Vector((i*dims[0]*.5,j*dims[1]*.5,k*dims[2]*.5))
            if rot is not None:p=rot@p
            self.vertices.append(Vector(xyz)+p)
        for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.face(mat,[start+v for v in f])

    def spindle(self,mat,origin,axis,profile,segments=24):
        direction=Vector(axis).normalized()
        q=direction.to_track_quat('Z','Y').to_matrix()
        start=len(self.vertices)
        for z,radius in profile:
            for i in range(segments):
                t=math.tau*i/segments
                self.vertices.append(Vector(origin)+q@Vector((math.cos(t)*radius,math.sin(t)*radius,z)))
        last=start+(len(profile)-1)*segments
        self.face(mat,list(reversed(range(start,start+segments))))
        for i in range(start,last,segments):
            for j in range(segments):
                a=i+j
                b=i+(j+1)%segments
                self.face(mat,[a,b,b+segments,a+segments],True)
        self.face(mat,list(range(last,last+segments)))

    def rod(self,mat,p,q,r):
        vec=Vector(q)-Vector(p)
        self.spindle(mat,p,vec,[(0,r),(vec.length,r)],14)

    def finish(self,sc,bevel=0):
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.vertices,[],self.faces)
        names=list(dict.fromkeys(m for m,s in self.appearance))
        for name in names:mesh.materials.append(bpy.data.materials[name])
        for p,(m,s) in zip(mesh.polygons,self.appearance):
            p.material_index=names.index(m)
            p.use_smooth=s
        mesh.update()
        ob=bpy.data.objects.new(self.name,mesh)
        ob.location=self.origin
        ob.rotation_euler.z=self.angle
        sc.collection.objects.link(ob)
        if bevel:
            mod=ob.modifiers.new('Softened edges','BEVEL')
            mod.width=bevel
            mod.segments=3
            mod.harden_normals=True
        return ob


def foyer(sc):
    # The central exit opens to a temporary grass plane in the isolated donor.
    # Close the inner leaves for the auditorium screening. Keep the outer doors,
    # side glazing, borrowed lights and high window unchanged.
    t=Detail('礼堂 · 内门与铜质推手',hall_pos(0,-16.129,1.125),math.radians(3.03))
    for side in (-1,1):
        x=side*.492
        t.box('wood',(x,0,1.219),(.973,.079,2.437))
        for z,h in ((.498,.728),(1.672,1.15)):
            t.box('bronze',(x,.045,z),(.763,.017,h))
            t.box('agedoak',(x,.057,z),(.719,.025,h-.043))
            t.box('wood',(x,.072,z),(.662,.021,h-.109))
        t.box('bronze',(side*.115,.05,1.047),(.116,.061,.424))
        t.rod('gold',(side*.115,.113,.886),(side*.115,.113,1.222),.017)
        for z in (.898,1.21):
            t.rod('gold',(side*.115,.066,z),(side*.115,.118,z),.014)
        t.box('agedbronze',(x,.045,.044),(.947,.018,.073))
    t.box('agedoak',(.002,.056,1.218),(.04,.038,2.44))
    t.finish(sc,.004)


def upholstery():
    # The profile is shared by 882 instances. Round the flat upholstered end
    # panels and ease the top corners into the timber backboard.
    ob=bpy.data.objects['原型 | 大礼堂木扶手翻板座']
    mesh=ob.data
    panels={v for p in mesh.polygons if mesh.materials[p.material_index].name=='seat'
            and p.center.z>.53 for v in p.vertices}
    for i in panels:
        p=mesh.vertices[i].co
        x=abs(p.x)/.2025
        f=max(0.,min(1.,(p.z-.54)/.388))
        y=p.y+.146-.046*x*x+.155*(p.z-.479)
        t=max(0,min(1,y/.085))
        p.x*=1.-.026*f**5
        p.z-=.018*x**6*f**5
        p.y+=t*(.011*math.sin(f*math.pi)-.017*x**13+.0022*math.cos(52*p.x)*f**12)
    for p in mesh.polygons:
        if mesh.materials[p.material_index].name=='seat' and p.center.z>.6:
            p.use_smooth=True
    # The welt is its own strip. Seat silhouettes should never show the
    # narrow strip projecting past either shoulder, even during the dolly.
    welt=sorted({v for p in mesh.polygons if mesh.materials[p.material_index].name=='velour'
                 for v in p.vertices})
    assert len(welt)==65
    for j in range(13):
        ring=welt[j*5:j*5+5]
        prev=sum((mesh.vertices[v].co for v in ring),Vector())/5
        x=.179*(j/6.-1.)
        f=abs(x)/.2025
        z=.918-.018*f**4-.022*f**6
        y=-.146+.082+.046*f*f-.155*(z-.479)-.015*f**13
        for v in ring:
            p=mesh.vertices[v].co
            mesh.vertices[v].co=Vector((x,y,z))+.76*(p-prev)
    mesh.update()


def hall(sc,meta):
    seats=next(ob for ob in sc.objects if ob.name.startswith('大礼堂木扶手翻板座 ×'))
    assert len(seats.data.vertices)==882
    sc['Seats']=882
    for ob in sc.objects:
        if '薄尘与窗光' in ob.name:
            # tour explicitly switches off the optional long-exposure volume.
            ob.driver_remove('hide_render')
            ob.hide_render=True
        if ob.type=='LIGHT':
            if '门廊灯' in ob.name:
                ob.data.energy*=.34
                ob.data.color=(1.,.674,.417)
            elif '侧高窗' in ob.name:
                # The morning sun enters the eastern clerestory. Cool sky opposite.
                east=ob.location.x>-318
                ob.data.energy=100 if east else 49
                ob.data.color=(1.,.82,.634) if east else (.625,.787,1.)
    # Preserve the original pile, piping and instance dye differences.
    for name,rgb in [('seat',(.817,.356,.229)),('velour',(.92,.342,.287))]:
        bs=tint(name,rgb)
        bs.inputs['Sheen Tint'].default_value=(.672,.229,.162,1.)
        bs.inputs['Sheen Roughness'].default_value=.477
    tint('chair',(.777,.693,.639))
    foyer(sc)
    upholstery()
    # Broad return from the oak stage, a cooler wash above the raked seats
    # and a small shielded picture light framing the balcony inscription.
    practical(sc,'礼堂 · 舞台反光',hall_pos(0,8.22,2.168),hall_pos(0,-4.2,6.68),
              (1.,.698,.441),154,8.,1.35)
    practical(sc,'礼堂 · 楼座天光',hall_pos(-.33,-9.67,7.19),hall_pos(-.21,-12.92,14.4),
              (.743,.862,1.),68,7.56,.827,110)
    practical(sc,'礼堂 · 匾额照明',hall_pos(.36,-13.23,10.536),hall_pos(0,-15.96,8.935),
              (1.,.779,.565),6.8,2.53,.347,47)


def easel(sc,meta):
    # A single instanced copy of 雷雨. Retain its cover lettering, put a brass
    # cradle underneath the spine and lean the book gently back against the rest.
    x,y,z,a,k,*_=next(g['items'][0] for g in meta['instances'] if g['asset']=='libcover5' and '东翼' in g['group'])
    base=Vector((x,y,z-.001))
    turn=Matrix.Rotation(a,3,'Z')
    tilt=Matrix.Rotation(math.radians(-7.75),3,'X')
    ob=bpy.data.objects['老馆 | 阅读随身物 · 书与帆布包']
    mesh=ob.data
    old={v for p in mesh.polygons if mesh.materials[p.material_index].name=='bronze'
         for v in p.vertices if (ob.matrix_world@mesh.vertices[v].co-base).length < .23}
    assert len(old)==8
    mid=sum((ob.matrix_world@mesh.vertices[v].co for v in old),Vector())/8.
    inv=ob.matrix_world.inverted()
    for v in old:
        raw=ob.matrix_world@mesh.vertices[v].co-mid
        p=Matrix.Rotation(math.radians(86.25),3,'Z')@raw
        p.x*=1.28
        p.y=p.y*.77+.028
        p.z+=.0055
        mesh.vertices[v].co=inv@(base+turn@p)
    # Move the bottle down the same long study table away from the hero lamp.
    # Its original position by the seam overlapped the neighbouring chair.
    bottle={v for p in mesh.polygons if mesh.materials[p.material_index].name in ('iron','nickel','teal')
            for v in p.vertices if (ob.matrix_world@mesh.vertices[v].co-base).length < 1.71}
    for v in bottle:
        mesh.vertices[v].co+=Vector((-.903,-.0592,-.0025))
    mesh.update()
    holder=Detail('老馆 · 铜书托',base,a)
    for side in (-1,1):
        u=.078*side
        holder.box('agedbronze',(u,.035,.014),(.014,.145,.007))
        holder.rod('agedbronze',(u,.02,.013),(u,.05,.191),.003)
        holder.rod('agedbronze',(u,.086,.012),(u,.05,.172),.003)
        holder.rod('gold',(u,-.036,.014),(u,-.036,.038),.003)
        holder.spindle('gold',(u,-.036,.038),(0,0,1),[(0,.004),(.005,.003),(.006,.0008)])
    holder.rod('agedbronze',(-.078,.05,.188),(.078,.05,.188),.003)
    holder.finish(sc,.00062)
    book=bpy.data.objects['新书 | 雷雨'].data
    for v in book.vertices:
        v.co=tilt@v.co+Vector((0,0,.0195))
    book.update()
    stamp=Detail('老馆 · 封面烫印与书口',base+Vector((0,0,k*.0195)),a)
    # Recessed cloth hinge, horizontal foil rules, and an etched summer shower.
    stamp.box('tan',(-.083,-.02081,.14),(.0017,.00054,.278))
    for h in (.044,.047,.265):
        stamp.box('gold',(.003,-.02136,h),(.166,.00069,.00085))
    for j in range(20):
        x0=-.076+.00473*j
        h=.127+.008*math.sin(j*1.51)+.014*math.sin(.676*j)
        stamp.rod('oat',(x0,-.02136,.257),(x0-.01,-.02136,h+.073),.00031)
    # The page block has a different finish to the harder boards.
    for j in range(13):
        stamp.box('oat',(0,-.016+.00264*j,.27819),(.183,.000244,.00028))
    foil=stamp.finish(sc)
    foil.rotation_mode='QUATERNION'
    foil.rotation_quaternion=(turn@tilt).to_quaternion()
    foil.scale=(k,k,k)


def notebook(sc):
    # A bound pocket notebook. Signatures settle into the gutter, springing
    # just clear of the cover at the fore-edge. A capped pen rests on the page.
    b=Detail('老馆 · 读书笔记',(-242.13,228.978,4.1838),math.pi-.071)
    b.box('bookred',(0,0,.0017),(.325,.214,.0034))
    b.box('agedbronze',(0,0,.0042),(.021,.206,.0025))
    for sign in (-1,1):
        def point(u,z,y):
            return (sign*(.001+.155*u),y,.0033+z+.0071*math.sin(u*math.pi)**.8+.005*(1-u))
        for j in range(5):
            depth=.00113*j
            start=len(b.vertices)
            for i in range(33):
                for y in (-.103,.103):
                    b.vertices.append(point(i/32,depth,y+.00017*j))
                if i:
                    a=start+2*i
                    b.face('paper',[a-2,a,a+1,a-1][::sign],True)
        for y in (-.102,.103):
            for i in range(32):
                start=len(b.vertices)
                b.vertices.extend([point(i/32,.0001,y),point((i+1)/32,.0001,y),
                                   point((i+1)/32,.00448,y),point(i/32,.00448,y)])
                b.face('paper',list(range(start,start+4)))
        for j in range(20):
            y=-.089+j*.00931
            for i in range(3,29):
                v=len(b.vertices)
                b.vertices.extend([point(i/32,.00468,y),point((i+1)/32,.00468,y),
                                   point((i+1)/32,.00468,y+.00034),point(i/32,.00468,y+.00034)])
                b.face('joint',list(range(v,v+4)))
    origin=(-.122,-.074,.0217)
    axis=(.43,.903,.023)
    b.spindle('ink',origin,axis,[(0,.003),(.0013,.0041),(.005,.0048),(.024,.0056),
                                 (.087,.0057),(.090,.0066),(.134,.0064),(.14,.0058),(.143,.003)])
    for j in (.002,.083,.090,.094,.133):
        b.spindle('gold',origin,axis,[(j,.00669 if j>.082 else .0047),(j+.00155,.00671 if j>.082 else .0047)])
    b.rod('gold',(-.082,-.009,.030),(-.059,.042,.030),.00142)
    b.finish(sc)


def reading(sc,meta):
    easel(sc,meta)
    notebook(sc)
    tint('oak',(.673,.747,.769))
    tint('agedoak',(.743,.779,.797))
    for mat,rgb in [('paint_4c9636',(.113,.296,.492)),('paint_7eb447',(.122,.465,.457))]:
        bs=tint(mat,rgb)
        bs.inputs['Coat Weight'].default_value=.62
        bs.inputs['Coat Roughness'].default_value=.157
        bs.inputs['Emission Color'].default_value=(.004,.093,.045,1.)
        bs.inputs['Emission Strength'].default_value=.094
    # Shielded sources, directly beneath the real shades in the east reading room.
    lamps=next(g for g in meta['instances'] if g['asset']=='liblamp' and '东翼' in g['group'])
    for x,y,z,ang,*_ in lamps['items']:
        if (x+241.73)**2+(y-229.)**2>62:continue
        practical(sc,'老馆 · 绿灯下的桌面',(x,y,z+.293),(x,y,z),
                  (1.,.669,.354),.552,.198,.095,123)
    practical(sc,'老馆 · 西侧窗光',(-246.187,228.18,6.812),(-241.51,228.33,4.367),
              (.781,.874,1.),133.,3.25,3.9,99)


def build(sc,unit):
    src=UNITS[unit]
    dest=ROOT/'stage'/('ReedIn'+unit)
    dest.mkdir(exist_ok=True)
    meta=json.loads((ROOT/'stage'/src/'assembly.json').read_text(encoding='utf8'))
    (hall if unit=='Hall' else reading)(sc,meta)
    sc.cycles.device='CPU'
    sc.render.fps=24
    sc.render.fps_base=1.
    sc.render.threads_mode='FIXED'
    sc.render.threads=4
    bpy.context.preferences.filepaths.save_version=0
    sc['Interior donor']=src
    sc.camera=next(o for o in sc.objects if o.name.startswith(('SunSeats' if unit=='Hall' else 'OldLight')+' | '))
    assert all(not i.filepath or i.packed_file or Path(bpy.path.abspath(i.filepath)).is_file() for i in bpy.data.images)
    # filmlab re-creates anchors in a camera-only scene. The donor stage still owns
    # the source meshes; all altered lighting and shading are in the blend itself.
    index=dict(source_stage=src, props=meta['props'], role='filmlab interior camera metadata')
    (dest/'assembly.json').write_text(json.dumps(index,ensure_ascii=False),encoding='utf8')
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.with_suffix('.blend')),compress=True,copy=True)


def probe(sc, unit):
    report = ROOT / 'film/checks/intfilm-logs' / f'{unit}.txt'
    with report.open('w', encoding='utf8') as file:
        def log(*args):
            print(*args, file=file)
        log('Base', sc.view_settings.exposure, sc.view_settings.look, sc.get('Optics'))
        log('Sky', [n.name for n in sc.world.node_tree.nodes])
        for im in bpy.data.images:
            if im.filepath and not Path(bpy.path.abspath(im.filepath)).exists():
                log('Missing', im.name, im.filepath)
        for ob in bpy.data.objects:
            if ob.type == 'CAMERA' and ob.name.split(' | ')[0] not in ('Stage','SunSeats','OldLight','OldReader'): continue
            if ob.type == 'LIGHT' and not any(k in ob.name for k in ('老馆','礼堂','北京')): continue
            log('Object', ob.name, ob.type, tuple(round(x, 3) for x in ob.location), ob.hide_render,
                ob.data.energy if ob.type == 'LIGHT' else '',
                [m.name for m in ob.data.materials] if ob.type == 'MESH' else '')
        for m in bpy.data.materials:
            log('Shader', m.name, list(m.keys()))
            if not m.node_tree: continue
            for node in m.node_tree.nodes:
                log(' ', node.name, [(a.name, [x.from_node.name for x in a.links]) for a in node.inputs if a.links])


def verify():
    """Check every camera transform and the two-pass lab's reconstruction.

    Matrix-only test. No high-resolution pixels, temporary negatives, image
    outputs or render processes are generated by this function.
    """
    from types import SimpleNamespace
    import tour,filmlab
    checks={}
    for key in ('I01','I02','I03'):
        opt=SimpleNamespace(key=key,device='CPU',width=1920,settings={})
        spec=tour.spec_for(opt)
        assert spec['lab'] and spec['count']==144
        spec.update(lab=False,lab_threads=4,threads=4,spp=4,minimum=3)
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/spec['blend']),load_ui=False)
        sc=bpy.context.scene
        track=tour.prepare(sc,spec,opt)
        assert len(track)==144 and sc.render.fps==24
        assert (sc.render.resolution_x,sc.render.resolution_y)==(1920,1080)
        assert all(not i.filepath or i.packed_file or Path(bpy.path.abspath(i.filepath)).is_file() for i in bpy.data.images)
        seats=sc.get('Seats',0)
        if key!='I03':assert seats==882
        prev=None
        speeds=[]
        for row in track:
            assert all(math.isfinite(v) for v in row)
            f,x,y,z,tx,ty,tz,mm,focus,ev=row
            pos=Vector((x,y,z))
            if prev is not None:speeds.append((pos-prev).length*24)
            prev=pos
            sc.frame_set(f)
            assert (sc.camera.location-pos).length<.0002
            assert abs(sc.camera.data.dof.focus_distance-focus)<1e-5
            assert abs(sc.camera.data.lens-mm)<1e-5
            assert (sc.camera.matrix_world.to_quaternion()@Vector((0,0,-1))).dot((Vector((tx,ty,tz))-pos).normalized())>.99999
        # filmlab.darkroom cross-checks every frame with rebuilt donor anchors.
        info=dict(key=key,spec=spec,width=2560,height=1440,track=track,
                  sensor=sc.view_settings.view_transform,look=sc.view_settings.look)
        lab=filmlab.darkroom(opt,info)
        assert (lab.render.resolution_x,lab.render.resolution_y)==(2560,1440)
        assert lab.cycles.device=='CPU' and lab.render.threads==4
        checks[key]=dict(count=len(track),fps=24,stage=spec['blend'],seats=seats,
                         lens_mm=[track[0][7],track[-1][7]],focus_m=[track[0][8],track[-1][8]],
                         exposure=track[0][9],travel_m=sum(speeds)/24,
                         speed_mps=[min(speeds),max(speeds)],camera_reconstruction='pass')
    output=ROOT/'film/units/inside_checks.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf8')
    print('Camera checks:',checks)


if __name__ == '__main__':
    params=sys.argv[sys.argv.index('--')+1:]
    if params[0]=='verify':
        verify()
    else:
        for unit in params[1:] or UNITS:
            source=UNITS[unit]
            bpy.ops.wm.open_mainfile(filepath=str(ROOT/'stage'/f'{source}.blend'), load_ui=False)
            sc=bpy.context.scene
            if params[0]=='probe':probe(sc,unit)
            elif params[0]=='build':build(sc,unit)
