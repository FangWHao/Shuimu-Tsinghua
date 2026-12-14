"""Metric surfaces for exterior and interior. World variation survives both instancing and mesh splits."""
import bpy
from palette import Nodes, BASE,PBR,ROOT,rgb,darker,rendercolor
from math import *
MASONRY={'physicsbrick','claretbrick','rohmbrick','ivorytile','tkfloor','brickpave','warmGranite','historicSlab','hallbrick','honeybrick','oxblood','oldbrick','rosebrick','redbrick','qingbrick','terracotta','roseStone','roseDark','sienna','red','sand','sandpanel','panel','tan','cool','limestone','plaster','cream','white','whitepanel','granite','mortar','salmon','plinth','layerstone'}
TILES={'roof','rooflight','metalroof','darkroof','redroof','slate','graytile','claytile','gymtile','felt','dome','patina','greenpatina','seam'}
WEAR={'wood','oak','agedoak','sportwood','teakfloor','hardfloor','floorstone','chair','marble','mainpolish','rougePolish','verdestone','vault','plaster','brasswood','aisle'}
LAWN={'grass','shadegrass','meadow','turf','turf2'}
DRIVE={'asphalt','resurface','oldpatch','road','court','concrete','stone','wetstone','run','run2','track','trackblue','courtblue','courtgreen','courtbrown','clay'}
class Surface:
    def __init__(self,k):
        self.k=k
        m=bpy.data.materials.new(k);m.use_nodes=True;self.mat=m
        tc,rough,metal=rendercolor(k)
        color=rgb(tc);m.diffuse_color=color;m.metallic=metal;m.roughness=rough
        n=Nodes(m);self.n=n
        self.C=C=n.conn;self.N=N=n.node
        self.out=out=N('OutputMaterial',1650,100)
        self.bs=bs=N('BsdfPrincipled',1220,174,k)
        self.tex=N('TexCoord',-1100,250)
        self.geo=N('NewGeometry',-1100,900,'World position • metres')
        self.inf=N('ObjectInfo',-1100,1470,'Variation • instance')
        self.cm=color;self.seed=self.inf.outputs['Random'];self.r=rough;self.nor=None
        self.co=self.tex.outputs['Object'];self.p=self.geo.outputs['Position']
        self.z=self.split(self.p)[2]
        C(bs,'Metallic',metal);C(out,0,bs.outputs[0])
        if k in PBR:self.pbr()
        if k.startswith("fired_") or k in ('flashing','tin_aged','flashjoin'):
            import granitoid
            granitoid.ceramic(self)
        if k in ('riverdust','rivergrey','riverwarm','riverrepair'):
            import granitoid
            granitoid.flagstone(self)
        if k in ('biotite','stoneink','parkteak'):
            import granitoid
            granitoid.stone(self)
        if k.startswith('airbox_'):
            import patina
            patina.plant(self)
        if k=='zincduct':
            import granitoid
            granitoid.ceramic(self)
        if k=='landscape30':
            import airfield
            airfield.valleys(self)
        if k in ('girder','splice','ceramgreen','ceramwhite','ceramochre','ceramwear'):
            import mineral
            mineral.bridge(self)
        if k.startswith(('copse_','bole_')):
            import airfield
            airfield.woodland(self)
        if k.startswith(('town_','cap_','hills_')) or k in ('remote','remotewater'):self.district()
        if k=="clothjoin" or k.startswith('person_'):
            import wardrobe
            wardrobe.finish(self)
        if k in MASONRY or k in TILES:self.envelope()
        if k.startswith('capcu') or k in ('capbronze','caprim','capbead'):
            import patina
            patina.copper(self)
        if k.startswith("shingle_"):
            import granitoid
            granitoid.folds(self)
        if k.startswith('roofrepair') or k in ('roof','rooflight','felt','metalroof','darkroof'):
            import granitoid
            granitoid.membrane(self)
        if k in ('portico','stepgranite','parapet','honed','ashlar','kilnbrick'):
            import mineral
            mineral.memorial(self)
        if k.startswith('kiln_'):
            import mineral
            mineral.glazed(self)
        if k in ('ebonydoor','ebonyglint'):
            import mineral
            mineral.lacquer(self)
        if k.startswith("gatebrick_") or k=='gatejoint':
            import mineral
            mineral.greybrick(self)
        if k.startswith('tablet'):
            import mineral
            mineral.tablet(self)
        if k in ("gatebase","gatemould","gatelime"):
            import mineral
            mineral.lime(self)
        if k.startswith(('parvis','pave')) or k in ('railbrass','weatherstrip','leadcap','bayframe','lowiron'):
            import granitoid
            (granitoid.glazing if k=='lowiron' else granitoid.cutstone)(self)
        if k.startswith('castdeck'):
            import granitoid
            granitoid.panelled(self)
        if k.startswith('sashcoat'):
            import sashworks_look
            sashworks_look.glass(self)
        if k in LAWN:
            self.lawn()
            if k not in ('turf','turf2'):
                import granitoid
                granitoid.mowing(self)
        if k in DRIVE:
            self.transport()
            if k in ('court','asphalt','concrete','stone','road','resurface','oldpatch'):
                import granitoid
                granitoid.proximity(self,.193,.323,3)
        if k in WEAR:self.finish()
        if k in ['seat','seat2','velvet','velour','flag','curtain','acoustic','leather'] or k.startswith('fabric_'):self.textile()
        if k.startswith('fabric_') and '_ath' in k:
            import athletic_surface
            athletic_surface.finish(self)
        if k in ('window','window2','window3','window4','coatglass','glassblue','windowlit','darkglazing','porchglass','glazing','frosted','film','windshield','vehglass'):self.window()
        if k in ('mirror','sheetfall','jet','froth','drip','polished','slab'):self.flow()
        if k in ('poolwater','water','shore'):self.water()
        if k.startswith(('fol_','sward_','bloom_')) or k in ('plant','lotus','hedge','petal','pink','straw','pollen'):self.leaf()
        if k in ('trunk','twig','bark','limebark','mud','rock') or k.startswith('rock_'):self.garden()
        if k in ('nickel','steel','gold','agedbronze','bronze','copper','iron','charcoal','redwood','jade','teal','lacquer','vermilion') or k.startswith('paint_'):self.trim()
        if k in ('castplate','treadiron','tarseam','gutter','jointstone','crosshatch','roadpaint','bumppaint','rampyellow','resin','stripes','lines'):
            self.marks()
        if k.startswith('depthbox') or k=='stockpane':
            import aperture
            (aperture.pane if k=='stockpane' else aperture.space)(self)
        if k.startswith('course_'):
            paper=self.noise(self.co,194.,2,'Projector diffuser')
            self.dye(self.band(paper,.081,.781,.951,1.037))
            C(bs,'Emission Color',self.cm)
            C(bs,'Emission Strength',1.21)
            if hasattr(m,'cycles') and hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
        if k=='slateboard':
            swath=self.vec('MULTIPLY',self.co,(1.48,1.,22.7))
            eraser=self.noise(swath,1.383,4,'Chalk brush',.37)
            veil=self.noise(self.p,1.854,5,'Residual dust',.30)
            dry=self.noise(self.p,190.,3,'Slate')
            hold=self.math('MULTIPLY',self.band(eraser,.213,.764),self.band(veil,.22,.691,0,.136))
            self.cm=self.mix(self.cm,'c6cabc',hold)
            self.r=self.band(eraser,.264,.863,.509,.953)
            self.bump(dry,.311,.000514)
        if k=='wavelet':
            self.C(bs,'IOR',1.334)
            self.C(bs,'Coat Weight',.316)
            self.C(bs,'Coat Roughness',.048)
            self.bump(self.noise(self.p,6.633,4,'Ripple'),.22,.026)
            tr=N('BsdfTransparent',0,0)
            sh=N('MixShader',0,0);C(sh,0,.174);C(sh,1,tr.outputs[0]);C(sh,2,bs.outputs[0]);C(out,0,sh.outputs[0])
        if k.startswith('glaze_'):
            orange=self.noise(self.co,283.,3,'Glaze')
            self.r=self.math('MULTIPLY_ADD',self.seed,.048,self.band(orange,.163,.812,.186,.218))
            C(bs,'Coat Weight',self.band(self.seed,0,1,.331,.438))
            C(bs,'Coat Roughness',.142)
            self.bump(orange,.119,.00032)
            self.dye(self.band(orange,.137,.773,.969,1.032))
        if k.startswith('meal_'):
            crumb=self.noise(self.co,468.,3,'Crumb',.5)
            local=self.noise(self.co,96.,4,'Sauce',.692)
            self.r=self.band(crumb,.166,.783,.266,.511)
            self.dye(self.mix((.586,.611,.487),(1.266,1.193,1.24),self.band(local,.278,.696)))
            self.dye(self.band(crumb,.107,.891,.646,1.093))
            self.bump(crumb,.443,.00197)
            C(bs,'Subsurface Weight',.096)
            C(bs,'Subsurface Scale',.0028)
            C(bs,'Coat Weight',.121)
            C(bs,'Coat Roughness',self.band(local,.33,.697,.111,.258))
        if k.startswith('down_'):
            fiber=self.noise(self.vec('MULTIPLY',self.co,(1.,.18,.854)),428,2,'Barbules',.428)
            C(bs,'Sheen Weight',.146)
            C(bs,'Specular IOR Level',.265)
            self.dye(self.band(fiber,.216,.764,.644,1.264))
            self.r=self.band(fiber,.19,.833,.357,.716)
            self.bump(fiber,.385,.00183)
        if k.startswith('auto_'):
            self.C(bs,'Coat Weight',.557)
            self.C(bs,'Coat Roughness',self.band(self.seed,0,1,.161,.211))
            self.r=self.band(self.seed,0,1,.277,.359)
            self.dye(self.band(self.seed,0,1,.916,1.063))
        if k in ('aircloth','airblue'):
            weft=self.noise(self.co,217.,2,'Woven architectural membrane')
            stain=self.noise(self.vec('MULTIPLY',self.p,(1.162,1.186,.29)),2.117,4,'Weathering in seams')
            self.dye(self.band(stain,.247,.763,.844,1.037))
            self.C(bs,'Sheen Weight',.212)
            self.r=self.band(weft,.181,.791,.451,.712)
            self.bump(weft,.294,.0015)
            tr=N('BsdfTranslucent',0,0);C(tr,0,self.cm)
            sh=N('MixShader',0,0);C(sh,0,.12);C(sh,1,bs.outputs[0]);C(sh,2,tr.outputs[0]);C(out,0,sh.outputs[0])
        if k in ('lines','stripes','safety'):
            f=self.band(self.noise(self.p,16,3),.19,.66,.29,1.12)
            self.dye(f);self.r=self.math('MULTIPLY_ADD',f,-.149,.862)
        if k in ('crosshatch','roadpaint','bumppaint','stripes','lines'):
            # Paint is the topmost surface below several crossing paths.
            # Apply contact after the last worn-paint roughness assignment.
            import granitoid
            granitoid.proximity(self)
        if k in ('light','lantern','daywindow','windowlit','screen','star'):
            C(bs,'Emission Color',color)
            C(bs,'Emission Strength',{'light':5.58,'lantern':.887,'daywindow':.851,'windowlit':.145,'screen':.483,'star':.052}[k])
            if hasattr(m,'cycles'):
                try:m.cycles.emission_sampling='NONE'
                except:pass
        if k.startswith('aqua_') or k in ('wetstone','water','mirror','wavelet','sheetfall','jet','froth'):
            import aqua_surface
            aqua_surface.finish(self)
        if k.startswith('mainext_'):
            import mainfinish
            mainfinish.finish(self)
        if k.startswith('vista_'):
            import vista_finish
            vista_finish.finish(self)
        C(bs,'Base Color',self.cm);C(bs,'Roughness',self.r)
        if self.nor is not None:C(bs,'Normal',self.nor)
        self.arrange()
    def arrange(self):
        # Arrange the shader graph by dependency for hand editing in Blender.
        ns=self.n.ns;links=self.n.links
        ranks={self.out:0};queue=[self.out]
        src={}
        for v in links:src.setdefault(v.to_node,[]).append(v.from_node)
        while queue:
            n=queue.pop()
            for r in src.get(n,[]):
                if ranks.get(r,-1)<ranks[n]+1:ranks[r]=ranks[n]+1;queue.append(r)
        col={}
        for n in list(ns):
            if n not in ranks:ns.remove(n);continue
            col.setdefault(ranks[n],[]).append(n)
        for d,nodes in col.items():
            def height(n):
                return {'BSDF_PRINCIPLED':820,'TEX_IMAGE':336,'TEX_NOISE':478,'NEW_GEOMETRY':332,'MAP_RANGE':312,'VECT_MATH':258,'MATH':182,'BUMP':246}.get(n.type,283)
            y=sum(map(height,nodes))*.51
            for n in nodes:
                n.location=(1410-d*295,y);y-=height(n)
    def math(self,op,*vals,label=None,limit=False):
        node=self.N('Math',0,0,label);node.operation=op;node.use_clamp=limit
        for j,k in enumerate(vals):self.C(node,j,k)
        return node.outputs[0]
    def vec(self,op,a,b,label=None):
        n=self.N('VectorMath',0,0,label);n.operation=op
        self.C(n,0,a);self.C(n,'Scale' if op=='SCALE' else 1,b);return n.outputs[0]
    def split(self,v):
        n=self.N('SeparateXYZ',0,0);self.C(n,0,v);return list(n.outputs)
    def mult(self,a,b,mask=1,label=None):
        return self.mix(a,b,mask,'MULTIPLY',label)
    def dye(self,b,mask=1,label=None):
        self.cm=self.mult(self.cm,b,mask,label)
    def mix(self,a,b,f,mode='MIX',label=None):
        def c(x):
            if isinstance(x,(tuple,str,list)):return rgb(x)
            if isinstance(x,(int,float)):return (x,x,x,1.)
            return x
        return self.n.mix(mode,c(a),c(b),f,0,0,label)
    def band(self,v,l,h,a=0,b=1,label=None):
        n=self.N('MapRange',0,0,label);n.clamp=True
        for j,x in enumerate((v,l,h,a,b)):self.C(n,j,x)
        return n.outputs[0]
    def noise(self,co,scale,detail=3,label=None,dist=0,r=.542):
        n=self.n.noise(co,scale,0,0,detail);self.C(n,'Roughness',r)
        if dist:self.C(n,"Distortion",dist)
        if label:n.label=label
        return n.outputs['Fac']
    def bump(self,h,weight,d,label=None):
        n=self.N('Bump',0,0,label);self.C(n,'Height',h);self.C(n,'Strength',weight);self.C(n,'Distance',d)
        if self.nor is not None:self.C(n,'Normal',self.nor)
        self.nor=n.outputs[0]
    def bevel(self,r,samples=2):
        n=self.N('Bevel',0,0,'Edge glint • millimetres');n.samples=samples
        self.C(n,'Radius',r)
        if self.nor is not None:self.C(n,'Normal',self.nor)
        self.nor=n.outputs[0]
    def field(self):
        n=self.N("TexImage",0,0,"Canopy / ground edge / wear or depth")
        im=bpy.data.images.load(str(ROOT/'assets/maps/surface-fields.png'),check_existing=True)
        im.colorspace_settings.name='Non-Color';n.image=im;n.extension='CLIP'
        v=self.vec('ADD',self.p,(1230,1230,0))
        self.C(n,'Vector',self.vec('MULTIPLY',v,(1/2160.,1/2560.,0)))
        return self.split(n.outputs[0])
    def pbr(self):
        k=self.k;tile,span,f,_,base,strength=PBR[k]
        uv=self.vec('SCALE',self.tex.outputs["UV"],1/span,'Metric UV • metres')
        # Shift every map coherently across metre-scale patches. Avoid a grid of repeated asphalt seams.
        aggregate=k in ('asphalt','oldpatch','resurface')
        if aggregate:
            zone=self.noise(self.p,.293,2,'Asphalt batch',.184)
            alpha=self.band(zone,.422,.56,.0,1.)
            uv2=self.vec('ADD',self.vec('SCALE',uv,1.271),(.247,.511,0.))
        if k=='kilnbrick':
            # Photogrammetric reference has five stretchers and fourteen
            # courses per repeat. A two-brick, six-course slip keeps joints
            # registered across the albedo, roughness and tangent-space normals.
            aggregate=True
            wet=self.noise(self.p,.771,4,'Sections repointed at different dates',.243)
            alpha=self.band(wet,.453,.55)
            uv2=self.vec('ADD',uv,(.4,6./14.,0.),'Preserve the running bond')
        def sampler(passname):
            a=self.n.image(tile,passname,uv,0,0)
            if aggregate:a=self.mix(a,self.n.image(tile,passname,uv2,0,0),alpha)
            return a
        dif=sampler('albedo')
        if k in ('qingbrick','graytile','slate','historicSlab'):
            mono=self.N('RGBToBW',0,0);self.C(mono,0,dif)
            dif=mono.outputs[0]
        if k=='hallbrick':
            mono=self.N('RGBToBW',0,0);self.C(mono,0,dif)
            dif=self.mix(dif,mono.outputs[0],.557)
            f=(2.361,2.24,2.071)
        self.cm=self.mult(dif,f)
        if k in ('oxblood','redbrick','rosebrick','oldbrick','qingbrick'):
            self.cm=self.mult(self.cm,(.84,.833,.803))
            strength*=1.32
        gl=sampler('gl')
        nm=self.N('NormalMap',0,0);self.C(nm,'Strength',strength);self.C(nm,'Color',gl)
        self.nor=nm.outputs[0]
        if (ROOT/f'assets/pbr/{tile}_rgh.jpg').exists():
            rough=sampler('rgh')
            self.r=self.mix(base,rough,.31 if k in WEAR else .583)
    def district(self):
        k=self.k
        if k=='remote':
            m=self.N("TexImage",0,0,'Haidian • OSM and canopy')
            m.image=bpy.data.images.load(str(ROOT/'assets/maps/district.png'),check_existing=True)
            m.extension='EXTEND'
            t=self.vec('ADD',self.p,(8050,8050,0))
            self.C(m,'Vector',self.vec('SCALE',t,1/16100.))
            self.cm=m.outputs[0]
            import airfield
            airfield.lowland(self)
            self.dye(self.band(self.noise(self.p,.239,3),.16,.81,.677,1.198))
        elif k=='remotewater':
            grain=self.noise(self.p,.179,3,'Glints')
            self.bump(grain,.456,.417)
            self.C(self.bs,'Specular IOR Level',.342)
            self.r=self.band(grain,.254,.713,.143,.316)
        elif k.startswith('town_'):
            import airfield
            airfield.facades(self)
        elif k.startswith('cap_'):
            import airfield
            airfield.caps(self)
        else:
            cover=self.noise(self.p,.0048,6,'Hillside exposure')
            self.dye(self.mix((.213,.294,.336),(1.317,1.245,1.242),self.band(cover,.147,.739)))
            self.dye((1.286,1.272,1.527),self.band(self.z,240.,1340.))
            self.C(self.bs,'Specular IOR Level',.024)
    def envelope(self):
        k=self.k
        pale=k in ['ivorytile','tkfloor','warmGranite','limestone','plaster','white','whitepanel','mortar','cream','roseStone','sand','sandpanel']
        out=k in TILES
        # Irregular rain streaks follow gravity. Near the base use a lower, cooler bounce tint.
        macro=self.noise(self.p,.143 if not out else .257,5,'Broad exposure',.121)
        self.dye(self.mix((.732,.715,.677),(1.197,1.218,1.247),self.band(macro,.25,.73)),.773 if not pale else .562)
        if out:
            deposit=self.noise(self.p,.519,3,'Oxidation / drainage',.24)
            fine=self.noise(self.p,31,3,'Grain')
            if k in ('dome','patina','greenpatina','seam'):
                oxide=self.band(deposit,.361,.669,.0,.897)
                self.cm=self.mix(self.cm,self.mix('396b5e' if k=='greenpatina' else '485847','79b28d' if k=='greenpatina' else '789089',self.band(macro,.21,.69)),oxide,label="Verdigris • weather side")
                self.dye(self.band(fine,.21,.7,.751,1.238))
                self.r=self.band(deposit,.21,.71,.318,.694);self.C(self.bs,'Metallic',.222 if k=='greenpatina' else .421)
                self.bump(self.noise(self.p,7.47,4),.234,.0081)
            else:
                self.dye(self.mix((.496,.467,.423),(1.167,1.18,1.121),self.band(deposit,.23,.644)),.646)
                self.dye(self.band(self.seed,0,1,.86,1.045))
                self.r=self.mix(self.r,self.band(fine,.167,.697,.397,.953),.473)
            self.bump(fine,.248,.008)
        else:
            flow=self.noise(self.vec('MULTIPLY',self.p,(2.79,2.79,.197)),1.379,3,'Rain paths',.174)
            rain=self.band(flow,.511,.762,0,.135 if pale else .167)
            self.dye((.543,.509,.49),rain)
            baseHeight=self.math('MULTIPLY_ADD',macro,1.783,self.z)
            roots=self.band(baseHeight,.744,2.117,.542,0,'Wall foot • shaded stone')
            self.dye((.622,.672,.559),roots)
            if k not in ['mortar','plinth','panel']:
                self.dye(self.band(self.seed,0,1,.924,1.052))
            if k in ('oxblood','redbrick','oldbrick','rosebrick','qingbrick','granite','warmGranite','limestone','white','sandpanel','terracotta','roseStone'):
                ao=self.N('AmbientOcclusion',0,0,'Eaves / sheltered ledges')
                ao.samples=2
                self.C(ao,'Distance',.287)
                self.dye(ao.outputs['AO'],.238)
            pebble=self.noise(self.p,122 if pale else 79,2,'Pores')
            self.r=self.mix(self.r,self.band(pebble,.18,.78,.294,.958),.471)
            if k=='ivorytile':
                # Vertical cream ceramic facing with shallow recessed joints.
                U,V,_=self.split(self.tex.outputs['UV'])
                def units(x):
                    m=self.math
                    v=m('FRACT',m('MULTIPLY',x,12.5))
                    return m('MINIMUM',v,m('SUBTRACT',1.,v))
                edge=self.band(self.math('MINIMUM',units(U),units(V)),.009,.034,0.,1.,'8 cm ceramic grid')
                self.dye(self.mix((.596,.588,.557),(1.,1.,1.),edge))
                self.r=self.mix(.775,self.band(macro,.19,.837,.269,.592),edge)
                self.bump(edge,.483,.00158,'Recessed joints')
            if k=='tkfloor':
                grain=self.noise(self.p,102,2,'Ground aggregate')
                self.dye(self.band(grain,.265,.505,.283,1.097))
                self.dye(self.band(self.noise(self.p,225,2),.171,.427,.131,1.067))
                self.r=self.mix(self.band(grain,.221,.811,.193,.374),self.r,.146)
            if k=='warmGranite':
                grain=self.noise(self.p,196,2,'Mica • 2–6 mm')
                crystal=self.noise(self.p,413,2,'Feldspar • 1–3 mm')
                self.dye(self.mix((.589,.561,.543),(1.228,1.206,1.166),self.band(grain,.282,.666)))
                self.cm=self.mix(self.cm,'403c36',self.band(crystal,.65,.802,0,.944),label='Dark mineral speckle')
                self.dye(self.band(flow,.437,.731,1.04,.902))
                self.r=self.mix(self.r,self.band(grain,.23,.754,.807,.274),.512)
                self.bump(crystal,.27,.00062)
            if k in ('warmGranite','limestone','white','roseStone','terracotta'):
                self.bevel(.0098)
                self.C(self.bs,'Specular IOR Level',.329)
            self.bump(pebble,.217,.0022 if pale else .0041,'Wall profile')
            if k in ('oxblood','redbrick','oldbrick','rosebrick','qingbrick'):
                self.bump(self.cm,.275,.0126,'Brick and recessed binder')
    def lawn(self):
        k=self.k
        a,e,t=self.field()
        turf=k in ('turf','turf2'); 
        # Use three orders of magnitude for meadow variation, avoiding UV repetition from altitude.
        macro=self.noise(self.p,.052,5,'Moisture • 19 m',.357,r=.608)
        rough=self.noise(self.p,.427,4,'Dry grass / shade',.553,r=.631)
        clump=self.noise(self.p,4.78,3,'Grass clumps',.123)
        dryness=self.math("MULTIPLY_ADD",self.math('ADD',macro,rough),1.954,-1.49,label='Moisture zones',limit=True)
        if turf:
            self.dye(self.mix((.67,.703,.539),(1.254,1.132,.86),dryness),.748)
        else:
            base={'meadow':'61792a','grass':'52662b','shadegrass':'4e572b'}[k]
            self.cm=self.mix(self.cm,base,.472)
            pile=self.noise(self.p,12.58,3,'Fine thatch',.169)
            self.dye(self.mix((.236,.321,.198),(1.029,1.192,.718),self.band(pile,.273,.672)),.932)
            self.dye(self.mix((.469,.628,.598),(1.561,1.227,.968),dryness),.924)
            self.dye(self.mix((.608,.694,.729),(1.455,1.37,1.116),self.band(clump,.277,.739)),.647)
            self.dye((.439,.465,.438),a,label='Canopy: shade and deadfall')
            edge=self.math('MULTIPLY',e,self.band(rough,.274,.697,.136,.962))
            self.cm=self.mix(self.cm,'927751',edge,label='Trampled grass margin')
        micro=self.noise(self.p,54.14,2,'Fine stems')
        self.bump(rough,.431,.103);self.bump(micro,.51,.013)
        self.C(self.bs,'Sheen Weight',.109 if turf else .012)
        self.C(self.bs,'Specular IOR Level',.171 if turf else .031)
        self.r=self.band(micro,.194,.804,.518,.98)
    def marks(self):
        k=self.k
        age=self.noise(self.p,3.156,4,'Drainage and wash',.24)
        scale=self.noise(self.p,96,3,'Stipple')
        if k in ('treadiron','castplate'):
            self.dye(self.mix((.441,.372,.341),(1.345,1.159,.963),self.band(age,.222,.735)),.784)
            self.dye(self.band(self.seed,0.,1.,.728,1.19))
            self.r=self.band(scale,.263,.721,.272,.731)
            self.bump(scale,.379,.0026)
        elif k in ('crosshatch','roadpaint','bumppaint','stripes','lines'):
            _,_,run=self.field()
            mask=self.math('MULTIPLY_ADD',scale,.272,self.band(age,.281,.751,.024,.541))
            pickup=self.math('MULTIPLY_ADD',run,.225,mask)
            self.dye(self.band(pickup,.164,.85,1.043,.472))
            if k=='crosshatch':
                self.cm=self.mix(self.cm,'505054',self.band(pickup,.516,.804,.076,.941),label='Old marking / substrate through the paint')
            self.r=self.band(scale,.264,.793,.423,.874)
            self.bump(scale,.271,.003)
        else:
            self.dye(self.band(age,.201,.796,.621,1.26))
            self.r=self.band(scale,.238,.727,.341,.888)
            self.bump(scale,.317,.003)
    def transport(self):
        k=self.k;asphalt=k in ('asphalt','road','resurface','oldpatch')
        a,edge,traffic=self.field()
        long=self.noise(self.p,.242,4,'Oxidation, grading and repairs',.197)
        grains=self.noise(self.p,118 if asphalt else 71,2,'Aggregate')
        self.dye(self.mix((.683,.686,.731),(1.274,1.22,1.193),self.band(long,.189,.767)),.818)
        if k in ('asphalt','road','court','concrete'):
            self.dye((.672,.73,.783) if asphalt else (.882,.898,.91),traffic,'Contact paths')
            self.cm=self.mix(self.cm,self.mix('756e61','867d71',long),self.math('MULTIPLY',edge,.389 if asphalt else .091),label='Kerb dust')
            self.dye((.723,.748,.68),a)
            self.r=self.mix(self.r,.436 if asphalt else .388,self.math('MULTIPLY',traffic,.78))
        self.r=self.mix(self.r,self.band(grains,.264,.696,.363,.987),.389)
        self.bump(grains,.346,.0051 if asphalt else .0031)
        self.bump(long,.318,.032 if asphalt else .017)
        if k=='wetstone':
            h=self.math('MULTIPLY_ADD',self.noise(self.p,3.146,4),.317,self.z)
            wet=self.band(h,-.17,-.45,0.,1.,'Wetted bank')
            self.dye((.272,.348,.27),wet)
            self.r=self.mix(self.r,.187,wet)
            self.C(self.bs,'Coat Weight',self.math('MULTIPLY',wet,.312))

    def finish(self):
        k=self.k;wood=k in ('wood','oak','agedoak','sportwood','teakfloor','brasswood','chair')
        floor=k in ('sportwood','teakfloor','marble','mainpolish','rougePolish','verdestone','floorstone','hardfloor','aisle')
        n=self.noise(self.p,1.46 if floor else 4.14,3,'Handling / polish')
        pore=self.noise(self.p,183,2,'Fine pores')
        self.dye(self.band(self.seed,0,1,.879 if wood else .962,1.087 if wood else 1.039))
        if wood or floor:
            f=.348 if k=='sportwood' else .217 if wood else .151
            self.C(self.bs,'Coat Weight',self.band(n,.277,.656,.029,f))
            self.C(self.bs,'Coat Roughness',self.band(n,.326,.715,.364,.147))
            scratch=self.noise(self.vec('MULTIPLY',self.p,(8.7,163,129)),1.,2,'Soft abrasions',.23)
            self.r=self.mix(self.band(n,.283,.711,.154,.49 if floor else .481),self.band(scratch,.209,.741,.203,.862),.229)
            self.dye(self.band(n,.22,.72,.893,1.079),.61)
            self.bump(scratch,.179,.0009)
        if k=='aisle':
            # Varnish is worn by walkers but catches grazing highlights along the centre of the passage.
            panel=self.vec('DOT_PRODUCT',self.co,(.9986,.05286,0)).node.outputs['Value']
            trail=self.band(self.math('ABSOLUTE',panel),.137,.453,.922,.04)
            m=self.noise(self.vec('MULTIPLY',self.co,(12.3,5.21,1.88)),1,3,'Shoe scuffs',.463)
            direct=self.math('MULTIPLY',trail,self.band(m,.18,.741,.12,.97))
            self.r=self.math('MULTIPLY_ADD',direct,-.118,self.band(n,.217,.708,.435,.64))
            self.C(self.bs,'Coat Weight',self.band(direct,0,1,.022,.145))
            self.C(self.bs,'Coat Roughness',self.band(n,.29,.736,.294,.471))
            self.C(self.bs,'Specular IOR Level',.324)
            self.dye(self.band(m,.135,.835,.814,1.168),direct)
            self.bump(m,.184,.00068)
        if k in ('marble','mainpolish','rougePolish','verdestone','floorstone','vault','hardfloor','plaster'):
            v=self.noise(self.p,.75,5,'Fine stone tone',.721)
            self.dye(self.mix((.789,.781,.765),(1.126,1.132,1.145),self.band(v,.219,.676)),.427)
            if k in ('mainpolish','rougePolish','verdestone'):
                vein=self.noise(self.vec('MULTIPLY',self.p,(.419,2.194,1.643)),1.86,6,'Silicate veins',1.703)
                q=self.band(self.math('ABSOLUTE',self.math('SUBTRACT',vein,.491)),0.,.042,.794,1.025)
                self.dye(q,.51 if k=='verdestone' else .253)
                self.r=self.mix(self.band(n,.242,.698,.083,.223),self.band(scratch,.2,.83,.112,.541),.147)
                self.C(self.bs,'Coat Weight',.239)
                self.C(self.bs,'Coat Roughness',self.band(n,.21,.698,.066,.186))
                self.bevel(.0032)
            if k=='marble':
                self.C(self.bs,'Subsurface Weight',.043)
                self.C(self.bs,'Subsurface Scale',.0084)
                self.bevel(.0053)
            if k in ('vault','plaster'):
                self.r=self.band(n,.299,.651,.558,.942)
                self.bump(n,.209,.011)
        if k in ('sportwood','teakfloor'):
            mod=self.N('TexBrick',0,0,'Maple floor boards')
            self.C(mod,'Vector',self.vec('MULTIPLY',self.co,(1.,1.,1.)))
            for name,val in [('Scale',1.),('Brick Width',1.933),('Row Height',.128),('Mortar Size',.00094),('Color1',(.684,.652,.615,1)),('Color2',(1.36,1.319,1.221,1)),('Mortar',(.155,.142,.121,1))]:self.C(mod,name,val)
            self.dye(mod.outputs['Color'],.741)
        self.bump(pore,.243,.00156 if not floor else .0007)
    def textile(self):
        k=self.k
        yarn=self.noise(self.co,217,2,'Weave • mm')
        fibres=self.noise(self.co,17.3,3,'Directional nap')
        self.dye(self.mix((.78,.767,.74),(1.14,1.153,1.119),self.seed))
        self.dye(self.band(fibres,.226,.726,.736,1.214),.681)
        self.r=self.math("MULTIPLY_ADD",self.seed,.127,self.band(yarn,.216,.718,.556,.828))
        self.C(self.bs,'Sheen Weight',self.band(fibres,.184,.758,.299,.49 if k in ('seat','velour','velvet') else .339))
        self.C(self.bs,'Sheen Roughness',.633)
        if k in {'fabric_8a2025','fabric_8f252d','fabric_7c1c23','fabric_7e2027','fabric_942631'}:
            self.C(self.bs,'Sheen Tint',(.398,.154,.133,1.))
            self.C(self.bs,'Sheen Weight',self.band(fibres,.254,.671,.148,.289))
        self.bump(yarn,.366,.00271)
        if k in ('flag','fabric_781881'):
            self.C(self.bs,'Sheen Weight',.135)
            self.C(self.bs,'Specular IOR Level',.211)
            trans=self.N('BsdfTranslucent',0,0,'Opposite face of the weave')
            self.C(trans,'Color',self.cm)
            sh=self.N('MixShader',0,0,'Direct light through cloth')
            self.C(sh,0,.341);self.C(sh,1,self.bs.outputs[0])
            self.C(sh,2,trans.outputs[0]);self.C(self.out,0,sh.outputs[0])
    def thin(self,ior):
        # Reflectance for thin laminated sheets (same incident medium on either side).
        dot=self.N('VectorMath',0,0,'Direction • pane');dot.operation='DOT_PRODUCT'
        self.C(dot,0,self.geo.outputs['Incoming']);self.C(dot,1,self.nor)
        d=self.math('SUBTRACT',1.,self.math('ABSOLUTE',dot.outputs['Value']),limit=True)
        f0=((ior-1)/(ior+1))**2
        return self.math('MULTIPLY_ADD',self.math('POWER',d,5.),1-f0,f0,label='Thin glass • Schlick')
    def window(self):
        k=self.k
        # Island varies repeated glass in one frame, Object Info varies the entire window.
        self.seed=self.math('MULTIPLY_ADD',self.geo.outputs['Random Per Island'],.342,self.math('MULTIPLY',self.seed,.658))
        ripple=self.noise(self.p,.982,3,'Slight bow • glazing',.181)
        dist=self.noise(self.p,31,2,'Condensation / glass polish')
        self.bump(ripple,.359,.0165 if k not in ('glazing','film','vehglass','windshield') else .00675)
        self.bump(dist,.094,.000597)
        self.r=self.math('MULTIPLY_ADD',self.seed,.075,self.band(dist,.197,.739,.044,.149))
        if k=='porchglass':
            tr=self.N('BsdfTransparent',0,0,'Double laminated entrance pane')
            self.C(tr,0,self.mix((.292,.366,.361),(.453,.502,.474),self.seed))
            fres=self.thin(1.506)
            mask=self.math('MULTIPLY_ADD',fres,1.699,self.band(self.seed,0.,1.,.026,.068),limit=True)
            self.r=self.band(dist,.147,.824,.016,.119)
            self.C(self.bs,'Metallic',.983)
            self.cm=rgb('c9d4d2')
            sh=self.N('MixShader',0,0)
            self.C(sh,0,mask);self.C(sh,1,tr.outputs[0]);self.C(sh,2,self.bs.outputs[0]);self.C(self.out,0,sh.outputs[0])
            return
        if k=='coatglass':
            tr=self.N('BsdfTransparent',0,0,'Solar control laminate')
            light=self.N('LightPath',0,0)
            vlt=self.mix((.549,.71,.756),(.72,.79,.838),self.seed)
            self.C(tr,0,vlt)
            self.r=self.band(dist,.206,.725,.033,.097)
            fres=self.thin(1.529)
            mask=self.math('MULTIPLY_ADD',fres,1.837,self.band(self.seed,0.,1.,.142,.229),limit=True)
            mask=self.math('MULTIPLY',mask,self.math('SUBTRACT',1.,light.outputs['Is Shadow Ray']))
            self.C(self.bs,'Metallic',1.)
            self.cm=rgb('b6dfea')
            sh=self.N('MixShader',0,0)
            self.C(sh,0,mask);self.C(sh,1,tr.outputs[0]);self.C(sh,2,self.bs.outputs[0]);self.C(self.out,0,sh.outputs[0])
            return
        if k in ('vehglass','windshield'):
            side=k=='vehglass'
            tr=self.N('BsdfTransparent',0,0,'Tinted safety glass')
            self.C(tr,0,(.449,.636,.662,1) if side else (.778,.874,.891,1))
            self.r=self.band(dist,.204,.775,.028,.093)
            fres=self.thin(1.548 if side else 1.523)
            mask=self.math('MULTIPLY_ADD',fres,1.76,.064 if side else .018,limit=True)
            self.C(self.bs,'Metallic',1.0)
            self.cm=rgb('deeef1' if side else 'f1f7f8')
            sh=self.N('MixShader',0,0);self.C(sh,0,mask);self.C(sh,1,tr.outputs[0]);self.C(sh,2,self.bs.outputs[0]);self.C(self.out,0,sh.outputs[0])
            return
        if k=='darkglazing':
            tr=self.N('BsdfTransparent',0,0);self.C(tr,0,(.615,.78,.824,1.))
            sh=self.N('MixShader',0,0);self.C(sh,0,self.band(self.seed,0,1,.092,.174));self.C(sh,1,self.bs.outputs[0]);self.C(sh,2,tr.outputs[0]);self.C(self.out,0,sh.outputs[0])
            self.dye(self.mix((.632,.691,.691),(1.22,1.28,1.284),self.seed))
            self.C(self.bs,'Coat Weight',self.band(self.seed,0,1,.214,.465));self.C(self.bs,'Coat Roughness',self.band(ripple,.24,.72,.054,.133))
            self.C(self.bs,'Metallic',self.band(self.seed,0,1,.498,.673))
            return
        if k in ('glazing','frosted'):
            self.C(self.bs,'IOR',1.491)
            tr=self.N('BsdfTransparent',0,0);self.C(tr,0,self.mix((.842,.903,.934),(.985,.989,.993),self.seed))
            sh=self.N('MixShader',0,0)
            if k=='glazing':
                fres=self.thin(1.491)
                light=self.N('LightPath',0,0)
                mask=self.math('MULTIPLY',self.math('SUBTRACT',1,light.outputs['Is Shadow Ray']),self.math('MULTIPLY_ADD',fres,1.461,.032,limit=True))
                self.C(self.bs,'Metallic',1.0)
                self.cm=rgb("e4eff4")
                self.C(sh,0,mask)
            else:
                self.r=self.band(dist,.204,.783,.354,.559);self.C(self.bs,'Transmission Weight',.916)
                self.C(sh,0,.83)
            self.C(sh,1,tr.outputs[0]);self.C(sh,2,self.bs.outputs[0]);self.C(self.out,0,sh.outputs[0]);return
        self.dye(self.mix((.372,.418,.435),(1.381,1.319,1.235),self.seed))
        self.C(self.bs,'Coat Weight',self.band(self.seed,0,1,.188,.632))
        self.C(self.bs,'Coat Roughness',self.band(ripple,.25,.771,.036,.152))
        self.C(self.bs,'Metallic',self.band(self.seed,0,1,.271,.516))
    def flow(self):
        k=self.k
        if k in ('slab','polished'):
            wet=k=='polished'
            vein=self.noise(self.p,2.93,5,'Mineral grain',.318)
            dots=self.noise(self.p,249,2,'Quartz flecks',.2)
            self.dye(self.band(dots,.273,.663,.65,1.282))
            self.dye(self.mix((.381,.443,.502),(1.263,1.251,1.197),self.band(vein,.179,.684)),.78)
            self.bump(dots,.116 if wet else .311,.0021 if wet else .006)
            if not wet:self.bump(vein,.25,.021)
            self.r=self.band(vein,.243,.705,.144 if wet else .334,.33 if wet else .778)
            self.C(self.bs,'Coat Weight',.38 if wet else .123)
            self.C(self.bs,'Coat Roughness',.13 if wet else .526)
            return
        self.C(self.bs,'IOR',1.334)
        if k=='drip':
            self.C(self.bs,'Transmission Weight',.696)
            self.C(self.bs,'Coat Weight',.13)
            return
        adv=self.N('CombineXYZ',0,0,'Advection')
        up=(k=='jet')
        for f in range(-19,1850,24):
            v=(f-1)/24
            self.C(adv,0,-.063*v)
            self.C(adv,1,-.024*v)
            self.C(adv,2,(-2.089 if up else 2.776 if k=='sheetfall' else 0.51 if k=='froth' else 0.)*v)
            for j in range(3):adv.inputs[j].keyframe_insert('default_value',frame=f)
        pt=self.vec('ADD',adv.outputs[0],self.p)
        if k=='mirror':
            f=self.noise(self.vec('MULTIPLY',pt,(.88,2.7,1)),1.856,3,'Water film')
            self.C(self.bs,'Coat Weight',.491)
            self.C(self.bs,'Coat IOR',1.336)
            self.C(self.bs,'Coat Roughness',.03)
            self.C(self.bs,'Transmission Weight',.352)
            r=self.N('Value',0,0,'Wind and active fountain')
            for fr,v in [(1,.0013),(381,.0013),(413,.0116),(450,.0185),(1740,.0185)]:
                r.outputs[0].default_value=v
                r.outputs[0].keyframe_insert('default_value',frame=fr)
            self.bump(f,.363,r.outputs[0])
            self.r=self.band(f,.198,.724,.017,.045)
        else:
            if k=='sheetfall':
                v=self.noise(self.vec('MULTIPLY',pt,(.84,1,.076)),19.,3,'Filaments',.31)
                aer=self.noise(self.vec('MULTIPLY',pt,(1,1,.381)),62.,3,'Aeration',.427)
                hue=self.band(v,.293,.686)
                self.cm=self.mix('abc4c9','f4f6fc',hue)
                self.r=self.band(aer,.231,.766,.071,.368)
                self.C(self.bs,'Transmission Weight',self.band(v,.258,.61,.643,.066))
                self.bump(v,.47,.032);self.bump(aer,.524,.017)
                self.C(self.bs,'Emission Color',rgb('bcc8de'));self.C(self.bs,'Emission Strength',self.band(v,.276,.613,0,.118))
                clear=self.N('BsdfTransparent',0,0)
                trans=self.N('MixShader',0,0);self.C(trans,0,self.band(v,.164,.672,.132,.988));self.C(trans,1,clear.outputs[0]);self.C(trans,2,self.bs.outputs[0]);self.C(self.out,0,trans.outputs[0])
                return
            bubbles=self.noise(self.vec('MULTIPLY',pt,(1,1,.32 if up else .712)),27,3,'Bubbles',.459)
            self.C(self.bs,'Coat Weight',.151)
            self.C(self.bs,'Coat Roughness',.074)
            self.C(self.bs,'Transmission Weight',self.band(bubbles,.25,.622,.89 if up else .682,.287 if up else .094))
            self.dye(self.mix((.739,.81,.871),(1.384,1.431,1.301),bubbles))
            self.r=self.band(bubbles,.22,.654,.027,.183)
            self.bump(bubbles,.642,.041)
    def water(self):
        k=self.k;pool=k=='poolwater'
        def drift(speed,dy):
            flow=self.N('CombineXYZ',0,0,'Wave phase • metres')
            for f in range(-47,1970,144):
                for axis,v in enumerate([speed,dy]):
                    self.C(flow,axis,-v*(f-1)/24)
                    flow.inputs[axis].keyframe_insert('default_value',frame=f)
            return self.vec('ADD',self.p,flow.outputs[0])
        co=self.vec('MULTIPLY',drift(.116,-.037),(.768,1.91,1.))
        grad=self.noise(self.p,.0673,4,'Wind shelter',.216)
        def moving(c,scale,detail,speed,title):
            n=self.n.noise(c,scale,0,0,detail);n.label=title;n.noise_dimensions='4D';self.C(n,'Roughness',.537)
            for f in range(-47,1801,48):
                self.C(n,'W',(f-1)*speed/24)
                n.inputs['W'].keyframe_insert('default_value',frame=f)
            return n.outputs['Fac']
        wide=moving(co,.872,4,.047,'Wind-driven swell')
        short=moving(self.vec('MULTIPLY',drift(.052,-.011),(1.12,2.588,1)),3.342,3,.134,'Capillary ripples')
        self.bump(wide,.392 if not pool else .263,.092 if not pool else .031)
        self.bump(short,self.band(grad,.16,.671,.064,.311),.023 if not pool else .012)
        self.C(self.bs,'Coat Weight',.321 if not pool else .126)
        self.C(self.bs,'Coat Roughness',.079)
        self.C(self.bs,'IOR',1.334)
        self.C(self.bs,'Coat IOR',1.334)
        self.r=self.band(grad,.218,.784,.036,.148)
        if pool:
            self.C(self.bs,'Transmission Weight',.691)
            self.cm=self.mix('75b6c4','77afbd',grad)
        elif k=='shore':
            self.C(self.bs,'Transmission Weight',.39)
            self.cm=self.mix('244139','558485',grad)
        else:
            a,e,deep=self.field()
            self.C(self.bs,'Transmission Weight',self.band(deep,.078,.948,.544,.083))
            # Water column transmittance is lower towards the channel centre.
            self.cm=self.mix(self.mix('474c2b','617452',grad),self.mix('112d26','375453',grad),deep,label='Water column • attenuation')
            self.dye((.529,.591,.622),a)
    def leaf(self):
        k=self.k
        if k.startswith('fol_') and (ROOT/'src/silva.py').exists():
            import silva
            silva.leaf(self)
            return
        self.dye(self.mix((.704,.786,.682),(1.253,1.194,1.129),self.seed),1)
        self.C(self.bs,'Specular IOR Level',.218)
        if k.startswith('sward_'):
            height=self.split(self.tex.outputs['Generated'])[2]
            self.dye(self.mix((.374,.426,.287),(1.286,1.296,.934),self.band(height,.087,.647)),.91,label="Living grass • blade gradient")
            growth=self.noise(self.p,.388,5,'Late-season growth',.673)
            patch=self.band(growth,.318,.681)
            tip=self.band(height,.482,.887)
            sen=self.math('MULTIPLY',patch,self.band(height,.164,.76,.284,1.))
            self.cm=self.mix(self.cm,'b59950',self.math('MULTIPLY',sen,.661))
            self.dye(self.mix((.601,.766,.734),(1.34,1.171,1.068),patch))
            self.cm=self.mix(self.cm,'ae8a4b',self.math('MULTIPLY',tip,self.band(self.seed,.374,1.,0,.381)))
            self.C(self.bs,'Specular IOR Level',.114)
        self.r=self.band(self.seed,0,1,.527,.836)
        if k.startswith('bloom_'):
            veins=self.noise(self.co,274,3,'Petal veins',.543)
            marbling=self.noise(self.co,51,2,'Pigment')
            self.dye(self.mix((.863,.674,.589),(1.094,1.173,1.136),self.band(marbling,.176,.754)))
            self.bump(veins,.263,.000852)
            self.r=self.band(veins,.233,.817,.427,.821)
            self.C(self.bs,'Sheen Weight',.157)
        tr=self.N('BsdfTranslucent',0,0)
        self.C(tr,0,self.mult(self.cm,(1.168,1.131,1.038)))
        ms=self.N('MixShader',0,0)
        self.C(ms,0,.254 if not k in ('hedge','straw') else .121)
        self.C(ms,1,self.bs.outputs[0]);self.C(ms,2,tr.outputs[0])
        self.C(self.out,0,ms.outputs[0])
    def garden(self):
        k=self.k
        if k in ('bark','trunk','limebark') and (ROOT/'src/silva.py').exists():
            import silva
            silva.bark(self)
            return
        if k=='twig':
            self.dye(self.band(self.seed,0,1,.665,1.152));return
        if k in ('bark','trunk','limebark'):
            tex=self.noise(self.vec('MULTIPLY',self.co,(1.0,1.0,.186)),18.2,4,'Bark fissures',.216)
            self.bump(tex,.427,.021)
            self.dye(self.mix((.436,.455,.388),(1.382,1.326,1.251),self.band(tex,.245,.74)))
            self.dye((.571,.599,.475),self.band(self.z,.07,1.14,.696,0))
            if k=='limebark':
                edge=self.math('MULTIPLY_ADD',self.noise(self.p,7.925,3,'Brushstrokes'),.096,self.z)
                lime=self.band(edge,1.237,1.176,0,.894)
                lime=self.math('MULTIPLY',lime,self.band(tex,.281,.429,.22,1.))
                paint=self.mult(self.mix('a39278','e5e5df',self.band(edge,.063,.588)),self.band(tex,.244,.784,.759,1.013))
                self.cm=self.mix(self.cm,paint,lime)
        if k in ('rock','mud') or k.startswith('rock_'):
            tex=self.noise(self.p,2.693,3)
            self.dye(self.mix((.519,.535,.436),(1.112,1.169,.927),tex))
            wet=self.band(self.math('MULTIPLY_ADD',tex,.382,self.z),-.041,-.428,0,1)
            self.dye((.447,.515,.416),wet)
            self.r=self.mix(self.r,.152,wet)
    def trim(self):
        k=self.k
        if k in ('nickel','steel'):
            sweep=self.noise(self.co,7.07,2,'Handling / polish')
            grain=self.noise(self.co,138,2,'Brushed finish')
            self.dye(self.band(self.seed,0,1,.932,1.061))
            self.r=self.math('MULTIPLY_ADD',grain,.039,self.band(sweep,.271,.717,self.r-.047,self.r+.032))
            self.C(self.bs,'Coat Weight',.076)
            self.C(self.bs,'Coat Roughness',.283)
            self.bump(grain,.068,.000146)
            return
        s=self.noise(self.p,36,2,'Surface patina')
        self.dye(self.band(self.seed,0,1,.843,1.138))
        self.r=self.math('MULTIPLY_ADD',self.seed,.049,self.band(s,.224,.694,max(self.r-.153,.138),min(self.r+.129,.77)))
        if k in ('nickel','iron','redwood','lacquer','bronze','gold','agedbronze','copper','vermilion'):
            self.C(self.bs,'Coat Weight',.139 if k not in ('redwood','lacquer','vermilion') else .32)
            self.C(self.bs,'Coat Roughness',.234)
            self.bump(s,.158,.00147)
        elif k.startswith('paint_'):
            self.C(self.bs,'Coat Weight',.554);self.C(self.bs,'Coat Roughness',.146)
def make(k):return Surface(k).mat

