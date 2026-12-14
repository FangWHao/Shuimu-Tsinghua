"""Only visible parts of the L02 take: both ends of the oval and the adjoining fields."""
from math import pi
from film_grasslight import Grass

class Patch(Grass):
    def adjust(self,role):
        M,B,V,N,C=self.math,self.band,self.vec,self.noise,self.C
        tex=self.N('TexCoord',-400,10,'ReedOval • measured metres')
        uv=tex.outputs['UV']
        x,y,_=self.split(uv)
        ax=M('ABSOLUTE',x);ay=M('ABSOLUTE',y)
        color=self.upstream(self.bs,'Base Color')
        def hyp(a,b):return M('SQRT',M('MULTIPLY_ADD',a,a,M('MULTIPLY',b,b)))
        grad=N(V('MULTIPLY',uv,(.081,.104,1.)),1.,3.4,'Subsurface moisture',.31)
        turn=N(V('MULTIPLY',uv,(1.061,.703,1.)),1.,2.84,'Worn hard surface',.304)
        if role in ('infield','grass','base'):
            # Measured home-plate coordinate. One diamond for baseball and one
            # for softball; the two lengths are intentionally different.
            v=M('MULTIPLY_ADD',B(x,-1.,1.),6.465,12.93)
            dx=M('SUBTRACT',62.893,ax)
            toward=M('ABSOLUTE',M('SUBTRACT',dx,v))
            track=M('ABSOLUTE',M('SUBTRACT',M('ADD',toward,ay),v))
            pad=M('MINIMUM',hyp(toward,M('SUBTRACT',ay,v)),hyp(M('SUBTRACT',toward,v),ay))
            path=B(track,.31,1.61,1.,0.)
            station=B(pad,.18,2.64,1.,0.)
            laid=N(V('MULTIPLY',uv,(.074,.47,1.)),1.,3.728,'Half pass shifts',.38)
            if role=='base':
                # Packed material originally used the same fescue response
                # as the pitch. Retain variation but remove the green cast.
                color=self.mix(color,self.mix('9d7550','bc9671',grad),.583)
                cut=M('MULTIPLY',M('MAXIMUM',path,station),B(turn,.261,.698,.135,.64))
                color=self.mix(color,'bd9f7e',cut)
                color=self.mult(color,B(laid,.24,.741,.874,1.117))
                C(self.bs,'Roughness',M('MULTIPLY_ADD',cut,-.218,B(grad,.24,.707,.736,.943)))
            else:
                # Two offset mowing directions at a much fainter level than
                # the centre football field; no orientation changes per frame.
                angle=M('MULTIPLY_ADD',x,.353,M('MULTIPLY_ADD',grad,.61,y))
                roll=M('SINE',M('MULTIPLY',angle,pi/4.18))
                bias=M('MULTIPLY',B(roll,-.25,.25,-.074,.071),B(laid,.205,.683,.469,1.))
                color=self.mult(color,M('ADD',bias,1.))
                color=self.mult(color,B(grad,.3,.705,.896,1.080))
                edge=M('MINIMUM',M('SUBTRACT',29.594,ay),M('SUBTRACT',72.364,ax))
                dry=M('MAXIMUM',B(edge,.24,2.431,.451,0.),M('MULTIPLY',station,.397))
                color=self.mix(color,'9b884f',M('MULTIPLY',dry,B(turn,.217,.68,.252,1.)))
                C(self.bs,'Roughness',M('MULTIPLY_ADD',bias,-.636,B(grad,.25,.71,.76,.918)))
        elif role in ('apron','fan'):
            # Foot traffic from the main straight to the grandstand stairs,
            # and from the edge of the track towards both end zones.
            rx=M('MAXIMUM',0.,M('SUBTRACT',ax,42.195))
            distance=hyp(rx,y)
            line=B(M('ABSOLUTE',M('SUBTRACT',distance,49.711)),.24,1.89,1.,0.)
            strip=M('MULTIPLY',B(ax,67.,83.),B(M('ABSOLUTE',M('SUBTRACT',ay,40.)),.218,2.78,1.,0.))
            if role=='fan':
                line=B(M('ABSOLUTE',M('SUBTRACT',distance,34.176)),.59,2.669,1.,0.)
                strip=B(M('ABSOLUTE',M('SUBTRACT',ax,63.626)),.52,3.10,1.,0.)
            cast=N(V('MULTIPLY',uv,(.128,.731,1.)),1.,3.24,'Resurfacing overlap',.188)
            cut=M('MULTIPLY',M('MAXIMUM',line,strip),B(turn,.283,.711,.027,.287))
            color=self.mult(color,B(grad,.257,.688,.827,1.131))
            color=self.mult(color,B(cast,.229,.737,.948,1.039))
            color=self.mix(color,'848694' if role=='apron' else 'bc7962',cut)
            C(self.bs,'Roughness',M('MULTIPLY_ADD',cut,-.41,B(grad,.267,.742,.633,.876)))
        else:
            # Centre of each painted restricted area on the six parallel courts.
            if role=='key':
                mat=tex.outputs['Object'];ox,oy,_=self.split(mat)
                # Derive the heading of the actual long axis from its two
                # extremal court centres. The slab is 2.66 degrees off north.
                tx=M('MULTIPLY_ADD',ox,.99892,M('MULTIPLY',oy,.04634))
                ty=M('MULTIPLY_ADD',oy,.99892,M('MULTIPLY',ox,-.04634))
                bend=M('ABSOLUTE',M('SUBTRACT',ty,.093))
                side=M('SUBTRACT',M('ABSOLUTE',tx),4.557)
                r=M('MULTIPLY',side,3./46.759)
                d=M('MULTIPLY',M('SUBTRACT',M('FRACT',r),.5),46.759/3)
                pivot=hyp(M('SUBTRACT',bend,12.425),d)
                slip=B(pivot,.511,3.08,.451,.011)
            else:slip=B(grad,.331,.712,.011,.212)
            dirt=M('MULTIPLY',slip,B(turn,.182,.749,.198,.973))
            color=self.mix(self.mult(color,B(grad,.293,.724,.827,1.146)),'9f9583',dirt)
            C(self.bs,'Roughness',M('MULTIPLY_ADD',dirt,-.318,B(grad,.229,.713,.586,.878)))
        C(self.bs,'Base Color',color)
        self.arrange()

def add(sc,cam,spec):
    if spec.get('key')!='L02' or sc.get('East149'):return
    coated={}
    for obj in sc.objects:
        if obj.type!='MESH':continue
        if obj.name.startswith('东大操场 | 面层'):
            jobs={'fabric_424766_athapron0':'apron','fabric_a65346_athhard':'fan'}
        elif obj.name.startswith('东棒垒球场 | w226936619'):
            jobs={'fabric_426531_athgrass4':'grass','fabric_4d7037_athgrass4':'infield','fabric_7c6f50_athgrass4':'base'}
        elif obj.name.startswith('篮球场 | w1211983170'):
            jobs={'fabric_627569_athhard':'binder','fabric_457287_athhard':'key'}
        elif obj.name.startswith(('东操篮球场 | w84619946','东操篮球场 | w83789616')):
            jobs={'concrete':'side'}
        else:continue
        for i,mat in enumerate(obj.data.materials):
            if not mat or not mat.node_tree:continue
            role=jobs.get(mat.name.split('.')[0])
            if role is None or not any(n.type=='BSDF_PRINCIPLED' for n in mat.node_tree.nodes):continue
            if role not in coated:
                dest=mat.copy();dest.name='L02 · '+role+' · '+mat.name
                Patch(dest).adjust(role)
                coated[role]=dest
            obj.data.materials[i]=coated[role]
    print('EAST149',list(coated),flush=True)
    assert {'apron','fan','base','infield','grass','binder','key'}.issubset(coated)
    sc['East149']=1

