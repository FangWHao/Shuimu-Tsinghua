"""Shot-local bituminous wearing course. No render or disk operations.

Run last in tour's interlude list. Retains the original colour management,
physical contact shadows, light and traffic field, surveyed UVs and repairs.
The white and yellow markings are separate objects and remain untouched.
"""
import bpy
from palette import Nodes
from surface import Surface


SURFACES = {
    '主路系统': ('asphalt', .087),
    '支路': ('asphalt', .072),
    '骑行路': ('road', .079),
}


class WearingCourse(Surface):
    def __init__(self, source, key, name):
        self.k=source.name
        mat=self.mat=source.copy()
        mat.name=f'{key} • {name} • bitumen'
        n=self.n=Nodes.__new__(Nodes)
        n.mat=mat
        n.tree=mat.node_tree
        n.ns=n.tree.nodes
        n.links=n.tree.links
        self.C,self.N=n.conn,n.node
        self.out=next(a for a in n.ns if a.type=='OUTPUT_MATERIAL' and a.is_active_output)
        self.bs=next(a for a in n.ns if a.type=='BSDF_PRINCIPLED')
        self.p=next(a for a in n.ns if a.type=='NEW_GEOMETRY').outputs['Position']
        self.nor=self.original('Normal')

    def original(self,name):
        port=self.bs.inputs[name]
        if port.is_linked:
            return port.links[0].from_socket
        return None if name=='Normal' else port.default_value

    def mono(self,image):
        n=self.N('RGBToBW',0,0,'Aggregate luminance')
        self.C(n,0,image)
        return n.outputs[0]

    def qinghua(self,weather):
        """Signed distance to the Qinghua Road centre in metres.

        Survey fits the three straights at the gate and the westbound shot.
        Width is 11.60 m with 1.664 m shoulders on either side. Only this
        stretch gets directional wear. Other roads keep their own traffic map.
        """
        m,b=self.math,self.band
        x,y,_=self.split(self.p)
        dx=m('ADD',x,326.14)
        bend=m('SMOOTH_MIN',dx,0.,1.42)
        east=m('MAXIMUM',m('SUBTRACT',dx,16.18),0.)
        axis=m('MULTIPLY_ADD',dx,.0556,-153.469)
        axis=m('MULTIPLY_ADD',bend,.2607,axis)
        axis=m('MULTIPLY_ADD',east,.02004,axis)
        d=m('MULTIPLY',m('SUBTRACT',y,axis),b(dx,-2.,2.,.953,.998))
        drift=self.noise(self.vec('MULTIPLY',self.p,(.157,.261,.0)),1.,1.8,
                         'Shallow lateral drift')
        d=m('MULTIPLY_ADD',drift,.417,m('SUBTRACT',d,.2085))
        s=m('ABSOLUTE',d)
        active=m('MULTIPLY',b(x,-349.,-345.),b(x,-212.,-207.,1.,0.))
        active=m('MULTIPLY',active,b(s,5.37,5.72,1.,0.))
        # Wheel centres are 1.56 m apart. The broader, weaker polish at
        # the outer edge is from bicycles. No painted tyre marks.
        centre=m('ABSOLUTE',m('SUBTRACT',s,2.046))
        tyre=m('ABSOLUTE',m('SUBTRACT',centre,.78))
        contact=b(tyre,.043,.431,1.,0.)
        bike=b(m('ABSOLUTE',m('SUBTRACT',s,4.922)),.044,.443,.48,0.)
        touched=m('MULTIPLY',m('MAXIMUM',contact,bike),active)
        wear=m('MULTIPLY',touched,b(weather,.324,.682,.362,1.))
        # An old longitudinal paving join. It fades into the existing binder
        # and breaks up locally, with no added geometry in front of lines.
        chip=self.noise(self.p,7.2,2.,'Ragged edge of the pour')
        edge=m('MULTIPLY_ADD',chip,.069,m('ADD',d,.265))
        open_joint=b(m('ABSOLUTE',edge),.004,.029,1.,0.)
        seam=m('MULTIPLY',open_joint,m('MULTIPLY',active,b(weather,.424,.619)))
        return wear,seam

    def install(self,directional=False,close=False):
        m,b=self.math,self.band
        colour=self.original('Base Color')
        rough=self.original('Roughness')
        # The stock 3.8 m asphalt_02 map already supplies the base mineral
        # and cracking. Retain its tangent normals and add smaller aggregate.
        # World coordinates also work on the non-unwrapped cycle path.
        uv=self.vec('MULTIPLY',self.p,(1/1.479,1/1.479,0.),'Aggregate • 1.44 mm/texel')
        grit=self.mono(self.n.image('worn_asphalt','albedo',uv,0,0))
        high=b(grit,.021,.069,.0,1.,'Exposed chips in dark binder')
        region=self.noise(self.p,.847,2.3,'Patched and oxidised asphalt',.143)
        # The 20–70 cm variations remain visible behind shutter blur. The
        # pebbles modulate existing colour, roughness and glints together.
        fines=self.noise(self.p,4.24,2.35,'Fines across compacted patches')
        mottling=m('MULTIPLY_ADD',region,.638,m('MULTIPLY',fines,.362))
        colour=self.mult(colour,b(mottling,.334,.678,.804,1.196))
        colour=self.mult(colour,b(high,0.,1.,.71,1.527),.94 if close else .706)
        # Dark matrix is matte, a few polished chips return a short highlight.
        rough=self.mix(rough,b(high,0.,1.,.843,.351),.48 if close else .376)
        rough=m('MULTIPLY_ADD',mottling,-.169,m('ADD',rough,.0845))
        if directional:
            wear,seam=self.qinghua(region)
            colour=self.mult(colour,b(wear,0.,1.,1.,.878))
            colour=self.mult(colour,b(seam,0.,1.,1.,.671))
            rough=m('MULTIPLY_ADD',wear,-.118,rough)
            rough=m('MULTIPLY_ADD',seam,-.056,rough)
        # A small, bounded relief. Nothing moves at wheel/foot contacts.
        self.bump(high,.369 if close else .267,.00246,'Less than 1 mm of stone relief')
        self.C(self.bs,'Base Color',colour)
        self.C(self.bs,'Normal',self.nor)
        self.C(self.bs,'Roughness',b(rough,.336,.911,.336,.911))
        self.C(self.bs,'Specular IOR Level',b(high,.047,.973,.321,.535))
        self.arrange()
        return self.mat


def add(sc,cam,spec):
    key=spec['key']
    if key in ('B02','J03') or sc.get('asphalt8'):
        return
    names=[]
    for obj in sc.objects:
        if obj.type!='MESH' or obj.hide_render:
            continue
        name=obj.name.partition('.')[0]
        patch=name.startswith('修补 | ')
        if name not in SURFACES and not patch:
            continue
        mesh=obj.data
        for idx,slot in enumerate(obj.material_slots):
            mat=slot.material
            if not mat or not mat.node_tree:
                continue
            if patch:
                if mat.name not in ('oldpatch','resurface'):
                    continue
                z=None
            else:
                match,z=SURFACES[name]
                if mat.name!=match:
                    continue
            # Fail closed on mixed wall/deck materials and displaced assets.
            # All kerbs, crossings, markings and covers use different slots.
            t=obj.matrix_world
            faces=[p for p in mesh.polygons if p.material_index==idx]
            if not faces or any(p.normal.z<.988 for p in faces):
                continue
            levels=[(t @ p.center).z for p in faces]
            if z is not None and max(abs(h-z) for h in levels)>.001:
                continue
            if patch and (min(levels)<.065 or max(levels)>.099):
                continue
            if not any(n.type=='BSDF_PRINCIPLED' for n in mat.node_tree.nodes):
                continue
            main=(name=='主路系统' and key in ('B03','C01'))
            finish=WearingCourse(mat,key,name).install(main,key=='B03')
            slot.link='OBJECT'
            slot.material=finish
            names.append((name,mat.name,len(faces)))
    sc['asphalt8']=1
    print('ASPHALT8',key,names,flush=True)
