"""Permanent ceiling correction for the I04 museum entrance.

Run after film_arts_in9 or unify_rooms149. The survey's structural Y=0
and the spindle's centre Y=1.839 are separate datums. Only the secondary
soffits, crossing reveal lines and old luminaire casings are replaced.
The structural slabs and the exterior roof at z=24.104 remain intact.

Reference: refs/modern_photos/A_09.jpg. The joinery, paired reveals and
fixture positions are visual estimates fitted to the existing stair.
"""
from collections import Counter
from math import pi, sin

import bmesh
import bpy

from film_inside import Detail


_CENTRE = 1.839
_CROWN = 'I04 · 中庭 · 折面灯槽'
_SLAB = '展厅与挑空 | 可步行层板'
_JOINT = '钢柱与包石列柱 | 南向水庭'
_MAPLE = 'I04 · 浅枫木'
_RIM = 'I04 · 木作收口'
_AXES = (-31.37,-23.30,-15.23,-7.16,.91,8.98,17.05)
_TOP = 19.978
_UNDER = 14.5955
_START, _END = -33.668,23.087
_W = 4.305


def _void(x):
    # The original 130 sections along the stair edge in modern.museum_spine.
    u = min(1.,max(0.,(x+33.519)/56.498))
    return 2.641+3.414*sin(pi*u)**.825


def _clear(x):
    # The entry cheek finishes just below the canopy at x=15.94. Tuck
    # the ceiling edge over the veneer and under the existing oak deck.
    return min(_void(x)-.097,3.597+.079*(16.-x))


def _strip_old(bm,slots,to_room):
    """Identify each complete component, not arbitrary roof-height faces."""
    stats = Counter()
    selected,seen = [],set()
    for seed in bm.verts:
        if seed in seen:
            continue
        x,y,z = to_room @ seed.co
        if not (-34.<x<32. and abs(y)<16.31 and z>14.49):
            continue
        part = [seed]
        seen.add(seed)
        for v in part:
            for edge in v.link_edges:
                other = edge.other_vert(v)
                if other not in seen:
                    seen.add(other)
                    part.append(other)
        if len(part) not in (4,8,20):
            continue
        tags = {slots[f.material_index].name.partition('.')[0] for v in part for f in v.link_faces}
        if len(tags)!=1:
            continue
        mat, = tags
        xs,ys,zs = zip(*(to_room @ v.co for v in part))
        a,b = min(zs),max(zs)
        if a>19.94 and b<22.02 and max(map(abs,ys))<10.39 and -33.71<min(xs)<max(xs)<29.16:
            tag = 'upper '+mat
        elif (mat=='charcoal' and len(part)==8 and
              abs(a-15.9975)<.002 and abs(b-21.7105)<.002):
            tag = 'upper post'
        elif (mat=='oat' and len(part)==8 and abs(a-_UNDER)<.002 and
              abs(b-14.9325)<.002 and abs(min(xs)-6.0665)<.002):
            tag = 'lower strips'
        elif mat in ('joint','light') and len(part)==20 and 14.52<a<b<14.59 and min(xs)>7.:
            tag = 'lower '+mat
        else:
            continue
        stats[tag] += len(part)
        selected.extend(part)
    expected = {
        'upper iron':448,'upper plinth':112,'upper charcoal':784,
        'upper joint':280,'upper light':840,'upper floorstone':16,
        'upper post':112,'lower strips':1136,'lower joint':1440,'lower light':1440}
    if stats!=expected:
        raise RuntimeError(f'I04 ceiling: unexpected original parts {dict(stats)}')
    bmesh.ops.delete(bm,geom=selected,context='VERTS')
    return len(selected)


def _terminate_joints(bm,slots,to_room):
    # Three exterior soffit grooves on each side continued inside the
    # glazing to |y|=4.028. They slashed across the entry in silhouette.
    inv = to_room.inverted()
    count = 0
    for v in bm.verts:
        p = to_room @ v.co
        if (14.91<p.z<14.95 and abs(abs(p.y)-4.028)<.001 and
                min(abs(p.x-t) for t in (7.978,16.078,24.178))<.015 and
                all(slots[f.material_index].name=='joint' for f in v.link_faces)):
            p.y = 16.205 if p.y>0 else -16.205
            v.co = inv @ p
            count += 1
    if count!=24:
        raise RuntimeError(f'I04: unexpected number of soffit joint ends {count}')


def _satin(label,rgb,roughness,metal=0.):
    mat = bpy.data.materials.new('I04 · '+label)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb,1.)
    shader = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (*rgb,1.)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metal
    return mat.name


class _Ceiling(Detail):
    """Closed components in metres; y below is the signed offset from the axis."""
    def __init__(self):
        super().__init__(_CROWN,(0.,0.,0.),0.)
        self.grey = 'I04 · 中庭铝板'
        self.ash = _satin('钛灰色横梁',(.156,.151,.147),.51,.132)
        self.bronze = _satin('细砂阳极铝',(.081,.074,.067),.468,.372)
        self.deep = _satin('深色吸声衬板',(.058,.056,.055),.642)
        self.frost = _satin('采光格内层磨砂面',(.287,.345,.353),.376)
        self.returning = _satin('高窗侧边烟灰衬板',(.109,.098,.086),.566)
        self.mounts = []

    def slab(self,mat,points,h):
        """Extrude a planar inclined or level quadrilateral vertically."""
        points = list(points)
        area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))
        if abs(area)<1.e-7:
            raise RuntimeError('Degenerate ceiling part')
        if area<0:
            points.reverse()
        i = len(self.vertices)
        self.vertices.extend((x,_CENTRE+y,z+dz) for dz in (0.,h) for x,y,z in points)
        self.face(mat,[i+3,i+2,i+1,i])
        self.face(mat,[i+4,i+5,i+6,i+7])
        for j in range(4):
            k = (j+1)%4
            self.face(mat,[i+j,i+k,i+4+k,i+4+j])

    def rect(self,mat,x0,x1,y0,y1,z,h):
        self.box(mat,((x0+x1)*.5,_CENTRE+(y0+y1)*.5,z+h*.5),
                 (abs(x1-x0),abs(y1-y0),h))

    def run(self,mat,sign,x0,x1,y0,y1,u0,u1,z,h):
        self.slab(mat,((x0,sign*y0,z),(x1,sign*y1,z),
                       (x1,sign*u1,z),(x0,sign*u0,z)),h)

    def lens(self,x,y,z,r,tag):
        # A recessed, flush flange and an enclosed diffuser. Its mounting
        # sleeve passes through the timber or beam above the visible trim.
        centre = (x,_CENTRE+y,z)
        self.spindle(self.bronze,centre,(0,0,1),
                     [(-.024,r+.014),(-.017,r+.031),(.016,r+.031),(.054,r+.015)],16)
        self.spindle('iron',centre,(0,0,1),[(-.028,r+.007),(-.018,r+.015)],16)
        # An odd ring also keeps the optical axis off the tessellation
        # diagonal of the circular front face.
        self.spindle('light',centre,(0,0,1),[(-.033,r*.922),(-.031,r),(-.024,r)],17)
        self.mounts.append((tag,x,_CENTRE+y,z-.033))

    def mesh(self):
        mesh = bpy.data.meshes.new('艺博 · 横梁、成对采光格与木饰面')
        mesh.from_pydata(self.vertices,[],self.faces)
        names = list(dict.fromkeys(m for m,s in self.appearance))
        for name in names:
            mesh.materials.append(bpy.data.materials[name])
        uv = mesh.uv_layers.new(name='Metric UV').data
        for f,(mat,smooth) in zip(mesh.polygons,self.appearance):
            f.material_index = names.index(mat)
            f.use_smooth = smooth
            k = max(range(3),key=lambda i: abs(f.normal[i]))
            a,b = ((1,2),(0,2),(0,1))[k]
            for j in f.loop_indices:
                p = mesh.vertices[mesh.loops[j].vertex_index].co
                uv[j].uv = p[a],p[b]
        mesh.update()
        return mesh


def _lower(q):
    """A matching veneered soffit either side of the stair and reception."""
    from film_chamber8 import Skin
    wood = bpy.data.materials[_MAPLE].copy()
    wood.name = 'I04 · 白蜡木平顶'
    wood.diffuse_color = (.638,.437,.266,1.)
    veneer = Skin(wood)
    grain = veneer.upstream(veneer.bs,'Base Color')
    veneer.set('Base Color',veneer.mult(grain,(1.105,1.346,1.818)))
    veneer.set('Roughness',.546)
    veneer.arrange()
    a,b,c = 6.346,22.979,31.706
    # 168 transverse planks. Put a complete board exactly at the east
    # end of the opening. The backing closes the 6 mm expansion joints.
    sections = [a+(b-a)*i/110 for i in range(110)] + [b+(c-b)*i/58 for i in range(59)]
    for side in (-1,1):
        far = 16.267-side*_CENTRE
        for x0,x1 in zip(sections,sections[1:]):
            u0 = _clear(x0) if x0<b else 0.
            u1 = _clear(x1) if x0<b else 0.
            def panel(material,z,h,inset):
                dt = inset/(x1-x0)
                q.run(material,side,x0+inset,x1-inset,
                      u0+(u1-u0)*dt,u1+(u0-u1)*dt,far,far,z,h)
            panel(_RIM,_UNDER+.027,.378,0.)
            panel(wood.name,_UNDER,.032,.003)
            if x0<b:
                # Run the lip fully into the wall rather than stopping it
                # on the first visible board behind the leading edge.
                q.run(_MAPLE,side,x0,x1,u0-.035,u1-.035,u0+.045,u1+.045,
                      _UNDER-.012,.428)
                q.run(q.bronze,side,x0,x1,u0-.039,u1-.039,u0-.027,u1-.027,
                      _UNDER+.012,.018)
        # Four rows of lamp ferrules carried through into the canopy.
        # Offsets clear both column drums and the suspended banner rods.
        for x in (7.488,10.227,14.054,16.433,19.121,21.788,24.429,27.062,29.767):
            for r in (5.157,7.978,10.762,13.574):
                q.lens(x,side*r,_UNDER,.098,'soffit')
    q.rect(_MAPLE,b-.038,b+.019,-_clear(b)+.02,_clear(b)-.02,_UNDER-.012,.428)


def _pair(q,a,b,side):
    """One half of a coffer. Four folded planes lead to a lined light well."""
    x0,x1 = a+.475,b-.475
    depth = min(1.127,(x1-x0)*.264)
    u,v = x0+depth,x1-depth
    def p(x,y,z):
        return (x,side*y,z)
    base = _TOP+.112
    sill = base+.747
    edge = [p(x0,.154,base),p(x1,.154,base),p(x1,_W,base),p(x0,_W,base)]
    well = [p(u,1.797,sill),p(v,1.797,sill),p(v,3.816,sill),p(u,3.816,sill)]
    for j in range(4):
        k = (j+1)%4
        # Closed sheet returns keep normal directions correct on both hands.
        q.slab(q.ash if j==0 else q.grey,
               (edge[j],edge[k],well[k],well[j]),.051)
    # The actual roof is three metres above these coffers. Give each
    # recessed panel a four-sided reveal, perimeter gasket and diffuser,
    # plus a continuous second skin behind all of them in _upper().
    q.rect(q.deep,u-.035,u+.019,side*1.772,side*3.841,sill-.016,.613)
    q.rect(q.deep,v-.019,v+.035,side*1.772,side*3.841,sill-.016,.613)
    for y in (1.797,3.816):
        q.rect(q.deep,u,v,side*(y-.026),side*(y+.026),sill-.011,.61)
        q.rect(q.bronze,u-.017,v+.017,side*(y-.044),side*(y+.044),sill-.036,.036)
    q.rect(q.frost,u-.027,v+.027,side*1.784,side*3.83,sill+.542,.068)
    for j in range(1,4):
        y = 1.797+(3.816-1.797)*j/4
        q.rect(q.bronze,u,v,side*(y-.021),side*(y+.021),sill+.428,.127)
    if v-u>3.:
        m = (u+v)*.5
        q.rect('iron',m-.031,m+.031,side*1.805,side*3.814,sill+.397,.153)


def _upper(q):
    # Independent, closed inner liner. Neither the sculpted exterior nor
    # the original upper roof slab is an input to the mesh operation.
    q.rect(q.deep,_START-.033,_END+.033,-_W-.105,_W+.105,21.399,.222)
    for side in (-1,1):
        q.rect(q.returning,_START-.017,_END+.017,
               side*(_W-.018),side*(_W+.093),_TOP+.024,1.471)
        far = 10.3735-side*_CENTRE
        # Soffits bear on their original outer edges. Their INNER edges
        # are equally distant from Y=1.839, not from the building axis.
        q.rect(q.ash,_START-.018,29.149,side*(_W-.027),side*far,_TOP,.314)
        q.rect(q.bronze,_START,_END,side*(_W-.065),side*(_W+.042),_TOP-.016,.146)
        # From the gallery rail up to the cornice, follow the measured
        # curve. Leave the top landing and its walk-through clear.
        for a,b,z,n in ((-27.49,6.393,16.541,78),(6.393,22.979,14.956,39)):
            for j in range(n):
                x0 = a+(b-a)*j/n
                x1 = a+(b-a)*(j+1)/n
                w0,w1 = _void(x0),_void(x1)
                q.run(q.returning,side,x0,x1,w0-.031,w1-.031,w0+.045,w1+.045,
                      z,_TOP+.158-z)
                if j%6==0:
                    q.rect(q.bronze,x0-.022,x0+.022,side*(w0-.054),side*(w0+.006),z,_TOP-z)
    # A continuous ridge, with the brightest points attached to the
    # transverse beams, as seen from the entrance in A_09.
    q.rect(q.ash,_START,_END,-.165,.165,_TOP+.033,1.408)
    q.rect(q.bronze,_START,_END,-.051,.051,_TOP+.018,.057)
    limits = (_START,*_AXES,_END)
    for j,x in enumerate(limits):
        is_end = j in (0,len(limits)-1)
        left = x-(.031 if j==0 else .482)
        right = x+(.031 if j==len(limits)-1 else .482)
        # The deep beam is actually seated on the liner above each bay.
        q.rect(q.grey,left,right,-_W-.024,_W+.024,_TOP-.043,1.502)
        if not is_end:
            for u in (-.412,.412):
                q.rect(q.bronze,x+u-.007,x+u+.007,-_W,_W,_TOP-.051,.025)
            for side in (-1,1):
                for y in (.762,min(3.765,_void(x)-.816)):
                    q.lens(x,side*y,_TOP-.043,.092,'beam')
    for a,b in zip(limits,limits[1:]):
        for side in (-1,1):
            _pair(q,a,b,side)
        q.lens((a+b)*.5,0.,_TOP+.018,.078,'ridge')


def add(sc,cam,spec):
    if spec.get('key')!='I04' or sc.get('art_roof149'):
        return
    crown = sc.objects[_CROWN]
    if len(crown.data.vertices)!=1056 or crown.parent:
        raise RuntimeError('I04: apply the ceiling after film_arts_in9 or unify_rooms149')
    # The existing unparented trim supplies the building's own coordinate
    # frame. The film camera is not used to construct or position anything.
    local = crown.matrix_basis.inverted()
    slab,trim = sc.objects[_SLAB],sc.objects[_JOINT]
    top = bmesh.new()
    lines = bmesh.new()
    try:
        top.from_mesh(slab.data)
        lines.from_mesh(trim.data)
        n = _strip_old(top,slab.data.materials,local @ slab.matrix_world)
        _terminate_joints(lines,trim.data.materials,local @ trim.matrix_world)
        q = _Ceiling()
        _lower(q)
        _upper(q)
        mesh = q.mesh()
        for ob,bm in ((slab,top),(trim,lines)):
            if ob.data.users>1:
                ob.data = ob.data.copy()
            bm.to_mesh(ob.data)
            ob.data.update()
        crown.data = mesh
    finally:
        top.free()
        lines.free()
    counts = Counter(tag for tag,*_ in q.mounts)
    sc['art_roof149'] = True
    report = dict(original_trim_vertices=n,faces=len(mesh.polygons),fixtures=dict(counts))
    print('ART_ROOF149',report,flush=True)
    return report
