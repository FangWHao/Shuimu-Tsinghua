"""A02/A03. Preserve the existing double locks; age folded and exposed copper independently."""
from film_grasslight import Grass
from math import sin,cos,pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy,random

class Copper(Grass):
    def age(self,k):
        m,b=self.math,self.band
        xyz=self.vec('ADD',self.p,(318.56,-160.17,-.105))
        x,y,z=self.split(xyz)
        r=m('SQRT',m('ADD',m('MULTIPLY',x,x),m('MULTIPLY',y,y)))
        # Green salts collect beside the locks, while the rounded bead itself is hand polished.
        theta=m('ARCTAN2',y,x)
        # The dome base is rotated 3.03 degrees east of the measured origin.
        interval=m('MULTIPLY',m('SUBTRACT',theta,3.03*pi/180),72/(2*pi))
        dist=m('MULTIPLY',m('ABSOLUTE',m('SUBTRACT',interval,m('ROUND',interval))),m('MULTIPLY',r,pi/36))
        runoff=self.noise(self.vec('MULTIPLY',xyz,(3.2,3.2,1.2)),1.,3.,'Carbonate bloom',.193)
        speck=self.noise(xyz,44.,2.25,'Pitting on old seams',.27)
        water=self.noise(self.vec('MULTIPLY',xyz,(18.,18.,1.4)),1.,2.,'Slow rain streaks',.29)
        rim=k in ('caprim','capbead');skirt=k=='capbronze'
        width=m('MULTIPLY_ADD',runoff,.135,.027)
        trough=b(m('SUBTRACT',width,dist),-.02,.076)
        mask=m('MULTIPLY',b(water,.35,.68,.09,.85),trough)
        br=self.upstream(self.bs,'Base Color');r0=self.upstream(self.bs,'Roughness')
        buff=b(speck,.41,.71,.0,.36 if rim else .11)
        cast=self.mix(br,'966442' if rim else '837059',buff)
        salts=m('MULTIPLY',mask,b(runoff,.315,.732,.01,.31 if rim else .48))
        cast=self.mix(cast,'648976' if skirt else '618575',salts)
        cast=self.mult(cast,b(water,.24,.743,.709,1.123),.49 if skirt else .217)
        cast=self.mult(cast,b(speck,.18,.75,.597,1.192),.245)
        self.C(self.bs,'Base Color',cast)
        fr=m('ADD',m('MULTIPLY',r0,b(speck,.33,.664,.728,1.071)),m('MULTIPLY',salts,.318))
        self.C(self.bs,'Roughness',b(fr,.0,1.,.049,.974))
        nm=self.N('Bump',0,0,'Oxide granulation')
        self.C(nm,'Distance',.00161);self.C(nm,'Strength',.278);self.C(nm,'Height',speck)
        if self.bs.inputs['Normal'].is_linked:self.C(nm,'Normal',self.upstream(self.bs,'Normal'))
        self.C(self.bs,'Normal',nm.outputs[0])
        self.arrange()

def autumn(sc):
    """Curled leaves in the horizontal copper valleys. Keep the upper roof uncluttered."""
    ob=sc.objects['大礼堂 03 • 八角鼓座与铜穹顶']
    me=ob.data;origin=Vector((-318.56,160.17,.105))
    visible=[p for p in me.polygons if me.materials[p.material_index].name in ('capbronze','capbead','caprim')]
    coords=[ob.matrix_world@v.co-origin for v in me.vertices]
    # Standing seam phase measured on the raised longitudinal locks.
    import numpy as np
    sel={v for p in visible if me.materials[p.material_index].name in ('caprim','capbead') for v in p.vertices}
    P=np.array([coords[j] for j in sel])
    P=P[(P[:,2]>20.738)&(P[:,2]<24.02)]
    phase=np.exp(72j*np.arctan2(P[:,1],P[:,0])).mean()
    print('CAP8',len(P),'phase',round(np.angle(phase,deg=True)/72%5,4),'confidence',round(abs(phase),3),flush=True)
    tree=BVHTree.FromPolygons(coords,[p.vertices[:]for p in visible])
    def contact(x,y):
        p,n,i,_=tree.ray_cast(Vector((x,y,23.)),Vector((0,0,-1)),5.)
        if p is None or abs(n.z)<.56 or p.z<19.42 or p.z>19.7:return None
        return p.z
    rng=random.Random(70817);V=[];F=[];M=[]
    # Dry, olive, and cuprous leaf remnants gather in leeward pockets.
    colors=[(.238,.092,.018),(.277,.17,.031),(.132,.063,.017),(.384,.174,.024),(.09,.042,.014)]
    count=0
    for a,n in [(3.415,2),(3.606,4),(3.717,1),(3.877,2),(4.058,5),(4.262,3),(4.413,2)]:
        for j in range(n):
            alpha=a+rng.uniform(-.016,.016);rad=9.719+rng.uniform(-.048,.054)
            x=cos(alpha)*rad;y=sin(alpha)*rad
            length=rng.uniform(.058,.119);width=length*rng.uniform(.285,.42)
            angle=alpha+1.57+rng.uniform(-1.3,1.3)
            vs=[];fs=[];mt=[]
            dye=rng.choices([0,1,2,3],[.39,.17,.36,.08])[0]
            for i in range(15):
                t=i/14;d=(t-.5)*length;span=width*.5*(.015+sin(pi*t)**.68)
                for jj,q in enumerate((-1,-.36,-.08,0,.08,.36,1)):
                    l=q*span+(sin(pi*t)*length*.066)
                    xx=x+cos(angle)*d-sin(angle)*l;yy=y+sin(angle)*d+cos(angle)*l
                    h=contact(xx,yy)
                    if h is None:continue
                    arch=.0003+abs(q)**1.24*width*(.19+.11*sin(t*3.86))+(t-.47)**2*length*.365
                    vs.append((xx,yy,h+arch))
                    if i and jj:
                        f=len(vs)-1
                        fs.append([len(V)+v for v in (f-8,f-1,f,f-7)])
                        mt.append(dye if jj not in (3,4)else 4)
            if len(vs)!=105 or max(v[2]for v in vs)-min(v[2]for v in vs)>.063:continue
            V+=vs;F+=fs;M+=mt;count+=1
    if not count:return
    mesh=bpy.data.meshes.new('铜檐 · 秋叶');mesh.from_pydata(V,[],F,shade_flat=False)
    for j,c in enumerate(colors):
        mat=bpy.data.materials.new('铜檐 · 枯叶 '+str(j));mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*c,1.);bs.inputs['Roughness'].default_value=.728
        mesh.materials.append(mat)
    for p,i in zip(mesh.polygons,M):p.material_index=i
    mesh.update();leaf=bpy.data.objects.new('檐边 · 留叶',mesh)
    leaf.location=origin;sc.collection.objects.link(leaf)
    return count
def add(sc,cam,spec):
    count=0
    for mat in bpy.data.materials:
        k=mat.name.partition('.')[0]
        if not (k.startswith('capcu') or k in ('caprim','capbead','capbronze')):continue
        if mat.node_tree and mat.users and any(n.type=='BSDF_PRINCIPLED'for n in mat.node_tree.nodes):
            Copper(mat).age(k);count+=1
    leaves=autumn(sc)
    print('COPPER8',spec['key'],count,leaves,flush=True)
