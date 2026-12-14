"""Blender material library. UV coordinates are specified in metres; all colours use sRGB."""
import bpy,json,os
from pathlib import Path
from math import *
ROOT=Path(__file__).resolve().parents[1]
def linval(v):
    x=v/255.
    return x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4
def rgb(h):
    if not isinstance(h,str):return tuple(h) if len(h)==4 else (*h,1.)
    return tuple(linval(int(h[i:i+2],16)) for i in (0,2,4))+(1.,)
def darker(c,m):return tuple(a*m for a in c[:3])+(1,)
BASE={
'parvisashlar':('d9d0bf',.66),'parvispink':('d5c3ad',.68),'parvisapron':('bd967e',.649),'parvistread':('c4b59e',.487),'parvisriser':('b5a78e',.659),
'weatherstrip':('272725',.712),'leadcap':('706a65',.393,.439),'bayframe':('777f78',.437,.513),'lowiron':('94aeb3',.084,.357),
'riverdust':('ad9578',.732),'rivergrey':('a39884',.762),'riverwarm':('b49a82',.747),'riverrepair':('92887b',.706),
'pavegran':('af9681',.697),'paverim':('a6a095',.711),'zincduct':('acaeac',.347,.571),'roofrepair0':('5a5653',.794),'roofrepair1':('797570',.811),'roofrepair2':('726964',.603),'paveink':('847e79',.643),'paveborder':('6b6058',.553),'pavethreshold':('908274',.477),'pavewalker':('363431',.82),'parviscolumn':('dcd4c3',.576),'porchglass':('58666a',.074,.276),'pavelight':('baaa95',.715),'pavemortar':('615c55',.839),'pavemist':('b1a191',.714),'railbrass':('d2a353',.426,.497),
'portico':('ddd7c9',.565),'stepgranite':('a49b89',.728),'parapet':('c8beae',.76),'honed':('cec6b5',.528),
'ashlar':('c7bfad',.748),'ebonydoor':('322823',.398),'ebonyglint':('6f6256',.376,.288),
'ivorytile':('c8c4bc',.416),'tkfloor':('cbc7ba',.346),'gatebase':('99968a',.742),'gatemould':('ddd8ca',.733),'gatelime':('e8e6da',.665),
'castplate':('4d4844',.557,.385),'treadiron':('625e56',.498,.41),'tarseam':('343435',.448),'resin':('322f2b',.54),
'crosshatch':('ae9254',.611),'roadpaint':('c2beb1',.581),'bumppaint':('caa64a',.557),'gutter':('766f61',.784),
'jointstone':('7c786f',.871),'rampyellow':('b6a587',.75),
'biotite':('e3dbd0',.717),'stoneink':('af1130',.412),'parkteak':('996446',.438),
'aircloth':('eeeae2',.619),'airblue':('88c5dc',.654),
'clothjoin':('afb9c1',.687),'wavelet':('214538',.054,.09),'limebark':('695643',.77),'sheetfall':('cfe2e5',.098),'jet':('b3ced0',.067),'froth':('e5eaeb',.19),'drip':('ecfbff',.041),'mirror':('1a2a33',.048,.083),'polished':('232322',.196,.064),'slab':('a89c85',.637),
'roseStone':('c59682',.739),'roseDark':('a07263',.716),'terracotta':('ac5943',.636),
'poolwater':('639cab',.085,.018),'trackblue':('22507d',.81),'shore':('44766a',.17,.18),'chalk':('f7f1d5',.69),'slateboard':('1b3b36',.59),'floorstone':('bab4a7',.319),'vault':('cfbda8',.789),'agedbronze':('78654b',.29,.61),'chalkdust':('9bafa9',.65),'straw':('c7a571',.795),'acoustic':('b5afac',.815),'velour':('764056',.879),'layerstone':('a59d97',.69),'frosted':('b8c6c9',.243,.02),'film':('dce8ee',.269,.32),'far':('818e88',.822),
'windshield':('92adb1',.061),'vehglass':('517178',.073),'white':('edeae2',.52),'limestone':('e2d9c7',.58),'warmGranite':('c5b6a0',.584),'granite':('9b968b',.71),'joint':('696967',.82),'mortar':('b4ada3',.82),'ink':('201e1c',.58),
'marble':('e8e2d5',.255),'rougePolish':('ac7053',.162),'mainpolish':('d5d2cb',.154),'verdestone':('43635c',.309),'plaster':('dccfb8',.76),'cream':('d9c4aa',.65),'sand':('cfab8a',.63),'tan':('af8c6a',.68),'sienna':('a4573f',.68),'red':('8c392f',.58),'lacquer':('a1261c',.37),'redwood':('690f0e',.36),'vermilion':('b53f29',.45),'jade':('136461',.42),'teal':('174843',.58),'turquoise':('41968e',.43),'navy':('143771',.38),'black':('141719',.68),
'gold':('be8b3d',.33,.77),'bronze':('493321',.43,.48),'copper':('735435',.43,.65),'patina':('597166',.47,.38),'greenpatina':('4e927a',.536,.299),'dome':('76785f',.52,.56),'seam':('515845',.54,.54),'nickel':('a6aaac',.29,.75),'steel':('697479',.42,.54),'iron':('23282b',.39,.65),'charcoal':('363838',.7),
'window':('243440',.17,.36),'window2':('48545b',.235,.39),'window3':('182530',.19,.36),'window4':('677779',.23,.39),'windowlit':('988977',.34,.23),'coatglass':('628296',.088,.073),'glassblue':('294558',.135,.45),'darkglazing':('415968',.103,.568),'glazing':('abc2c5',.078,.05),'deep':('121d24',.55),
'roof':('82837f',.72),'rooflight':('b5b8b4',.67),'metalroof':('718296',.53,.24),'redroof':('a7352b',.5,.21),'darkroof':('40474b',.62,.15),'felt':('484948',.7),'whitepanel':('d6d6ce',.54),'panel':('b6aba0',.67),'plinth':('807b75',.67),'cool':('afaeb0',.61),'sandpanel':('c49d81',.65),'salmon':('be8464',.69),
'paper':('ede4d1',.78),'oat':('bf9161',.55),'leather':('773e28',.43),'seat':('803d78',.88),'chair':('9b5d3d',.42),'seat2':('986091',.71),'brasswood':('c2874a',.44),'velvet':('a46048',.81),'curtain':('d9ad54',.78),'screendark':('122a40',.72),'wallgold':('b9804c',.53),'lightblue':('a4b9c0',.4),
'lines':('eee8dc',.67),'stripes':('c5bbae',.64),'safety':('d19e3b',.62),'run':('a54636',.78),'run2':('a85d4e',.73),'track':('ab5e4a',.72),'courtblue':('437980',.71),'courtgreen':('577f68',.71),'courtbrown':('a95445',.72),'turf':('5c854a',.76),'turf2':('658d50',.76),'clay':('bf7b56',.74),
'trunk':('574632',.83),'twig':('4d3b2a',.79),'plant':('456128',.78),'hedge':('38512b',.75),'lotus':('5f832e',.61),'pink':('ea86a3',.53),'petal':('f2d5b4',.54),'pollen':('d9902e',.55),'water':('173b38',.105,.08),
'flag':('df1415',.63),'star':('ffdb22',.56),'screen':('e1dbc1',.6),'lantern':('fff1cb',.29),'light':('fff2cd',.35),'daywindow':('cadcea',.38),'ruby':('cc4440',.62),'road':('4c4e50',.82),
'bookred':('703625',.62),'bookteal':('323f46',.6),'bookol':('746542',.67),'bookgray':('746a61',.72)
}
# Source tile, texture span (m), reflectance multiplier, chip, roughness, micronormal factor.
PBR={
'kilnbrick':('red_brick_03',1.061,(1.31,.811,.592),'984d36',.684,.921),
'physicsbrick':('red_brick_03',1.064,(2.016,1.223,.863),'b06645',.617,.633),
'claretbrick':('red_brick_03',1.12,(.72,.34,.39),'793c37',.68,.71),
'rohmbrick':('red_brick_03',1.027,(1.68,.852,.776),'a54e38',.676,.65),
'hallbrick':('red_brick_03',1.18,(1.825,2.539,2.646),'ad9281',.739,.71),
'teakfloor':('wood_table_001',2.237,(2.996,.952,1.192),'853d31',.274,.27),
'historicSlab':('red_brick_03',1.33,(.534,.646,.78),'625c55',.755,.71),
'sportwood':('wood_table_001',2.92,(6.44,14.184,17.61),'c7985c',.307,.307),
'wetstone':('stone_tiles_02',2.75,(1.35,1.43,1.49),'7c7872',.68,.63),
'agedoak':('wood_table_001',1.73,(2.3,2.69,2.777),'764621',.318,.34),
'aisle':('smooth_concrete_floor',2.69,(1.064,1.355,1.518),'aaa394',.443,.49),
'hardfloor':('smooth_concrete_floor',2.69,(1.36,1.82,2.097),'aba99f',.333,.456),
'oxblood':('red_brick_03',1.10,(1.15,.84,.72),'925241',.71,.66),
'honeybrick':('red_brick_03',1.112,(1.84,1.62,1.18),'ad7857',.704,.511),
'rosebrick':('red_brick_03',1.15,(1.48,1.23,1.14),'ab7562',.73,.47),
'redbrick':('red_bricks_04',2.35,(1.02,1.07,1.11),'9b5037',.74,.51),
'qingbrick':('red_brick_03',1.18,(.52,.58,.58),'62625e',.72,.75),
'brickpave':('red_brick_03',1.84,(1.65,1.171,1.043),'9d6549',.738,.591),
'oldbrick':('brick_wall_001',2.68,(.99,.94,.85),'8f5840',.74,.55),
'court':('square_concrete_pavers',2.31,(1.32,1.50,1.67),'b5aa99',.72,.56),
'resurface':('asphalt_02',2.91,(.485,.561,.612),'373b41',.738,.581),
'oldpatch':('asphalt_02',4.617,(.824,.849,.831),'4d5156',.823,.455),
'asphalt':('asphalt_02',3.8,(.73,.76,.78),'46494c',.83,.47),
'concrete':('rough_concrete',2.6,(.72,.69,.65),'a6a093',.75,.29),
'stone':('stone_tiles_02',2.65,(1.6,1.52,1.42),'928c87',.74,.57),
'rock':('mossy_rock',2.47,(.83,.79,.79),'75715e',.78,.8),
'wood':('wood_table_001',1.6,(1.8,1.62,1.37),'6b381f',.46,.18),
'oak':('wood_table_001',1.9,(4.15,5.3,4.82),'ae6b36',.38,.21),
'gymtile':('roof_slates_02',3.12,(.62,.45,.29),'947969',.77,.67),
'claytile':('roof_slates_02',3.32,(.74,.27,.135),'a45739',.74,.67),
'slate':('roof_slates_02',3.06,(.33,.41,.52),'656970',.75,.71),
'graytile':('roof_slates_02',2.7,(.24,.31,.40),'49515a',.71,.65),
'bark':('trident_maple_bark',1.72,(1.03,.96,.86),'5c4b38',.76,.81),
'mud':('brown_mud_02',3.2,(1,1,.98),'69513b',.82,.54),
'grass':('leafy_grass',3.2,(.41,.76,.23),'60723c',.83,.52),
'meadow':('grass_ground',3.17,(.59,1.27,.38),'6b8339',.79,.53),
'shadegrass':('leafy_grass',3.65,(.34,.52,.2),'4d572e',.8,.61)
}
TEXTURED={'white','limestone','plaster','granite','marble','dome','patina','greenpatina','trunk','turf','turf2','roof','plinth','run','sandpanel','wallgold','seat','velvet','hedge','clay','sand','charcoal','run2','road'}
def rendercolor(k):
    if k.startswith('vista_'):
        import vista_finish
        return vista_finish.tone(k)
    if k.startswith('mainext_'):
        import mainfinish
        return mainfinish.tone(k)
    if k.startswith('airbox_'):return k[7:],.489,.521
    if k.startswith('capcu'):return ['454f42','636d59','596457','51695e','74755e','656350'][int(k[-1])],.486,.386
    if k in ('capbronze','caprim','capbead'):return {'capbronze':'3d372c','caprim':'727664','capbead':'80785c'}[k],.379,.486
    if k.startswith("gatebrick_"):return k.split('_')[1],.749,0
    if k=='gatejoint':return 'a7a394',.826,0
    if k=='gatefox':return '996841',.634,0
    if k.startswith('tablet_'):return ['e1dece','e4ddd4','dbd9cc'][int(k[-1])],.538,0
    if k.startswith('tablet'):return {'tabletcarmine':('bb3039',.632,0.),'tabletscript':('171920',.344,.128),'tabletshadow':('13141b',.47,.104),'tabletwasher':('795438',.736,.311)}[k]
    if k.startswith("fired_"):
        x=k[6:-1];tone=int(k[-1])
        h={'grey':['716963','7c776f','89857b','918b80','9d9687'],
           'buff':['766352','847465','968677','9d9181','a69986'],
           'slate':['645f58','736d67','817b71','8a8780','968d7e'],
           'oxide':['705747','806655','8e7461','967e68','9d8973']}
        return h[x][tone],.691,0
    if k in ('flashing','tin_aged','flashjoin'):
        return {'flashing':('675c50',.591,.27),'tin_aged':('928775',.531,.351),'flashjoin':('584d41',.63,.181)}[k]
    if k.startswith("kiln_"):return k[5:],.661,0
    if k=='landscape30':return '53604a',.829,0
    if k.startswith('aqua_'):return k.split('_')[1],.61,0
    if k.startswith('rock_') and k not in PBR:
        tone=k[5:];assert len(tone)==6
        c=rgb(tone)
        # The average linear albedo of the source, accounting for the common weathering layer.
        f=tuple(c[i]/v for i,v in enumerate((.136,.134,.072)))
        PBR[k]=('mossy_rock',2.117+int(tone[-1],16)*.0341,f,tone,.801,.878)
    if k.startswith('shingle_'):return k.split('_')[1],.639,.113
    if k=='coatpipe':return '182635',.139,.613
    if k=='girder':return '4c505d',.369,.38
    if k=='splice':return '575e6b',.433,.28
    if k=='ceramgreen':return '55896e',.768,0
    if k=='ceramwhite':return 'd8d7c9',.727,0
    if k=='ceramochre':return 'da9c32',.641,0
    if k=='ceramwear':return '527865',.667,0
    if k.startswith(('copse_','bole_')):return k.split('_')[1],.932,0
    if k.startswith(('town_','cap_','hills_')):return k.split('_')[1],.739,0
    if k in ('remote','remotewater'):return ('7e7f68',.93,0) if k=='remote' else ('394d45',.226,.14)
    if k.startswith('depthbox'):return '303235',.813,0
    if k.startswith('castdeck'):return ('747270','75726e','777877','807c77','807971')[int(k[-1])],.587,.178
    if k.startswith('sashcoat'):return ('67716e','798182','718185','748287','697277','697375','626c6f')[int(k[-1])],.073,.171
    if k=='stockpane':return '374856',.116,.154
    if k.startswith('person_'):return '707474',.691,0
    if k.startswith(('fol_','sward_')):return k.split('_')[1],.71,0
    if k.startswith('bloom_'):return k[6:],.666,0
    if k.startswith('course_'):return k[7:],.468,0
    if k.startswith('meal_'):return k[5:],.384,0
    if k.startswith('glaze_'):return k[6:],.213,0
    if k.startswith('down_'):return k[5:],.581,.019
    if k.startswith('auto_'):return k.split('_')[1],.301,.205
    if k.startswith('paint_'):return k.split('_')[1],.36,.28
    if k.startswith('fabric_'):return k.split('_')[1],.81,0
    if k in PBR:return PBR[k][3],PBR[k][4],0
    x=BASE[k];return x[0],x[1],x[2] if len(x)>2 else 0
class Nodes:
    def __init__(self,m):
        self.mat=m;t=m.node_tree;self.tree=t;self.ns=t.nodes;self.ns.clear();self.links=t.links
    def node(self,id,x,y,name=None):
        n=self.ns.new('ShaderNode'+id);n.location=(x,y)
        if name:n.label=name;n.name=name
        return n
    def conn(self,input_node,input_name,value):
        i=input_node.inputs[input_name]
        if isinstance(value,bpy.types.NodeSocket):self.links.new(value,i)
        else:i.default_value=value
    def mix(self,blend,a,b,fac,x,y,label=None):
        n=self.node('MixRGB',x,y,label);n.blend_type=blend
        for i,v in enumerate((fac,a,b)):self.conn(n,i,v)
        return n.outputs[0]
    def noise(self,co,scale,x,y,detail=3):
        n=self.node('TexNoise',x,y);self.conn(n,'Vector',co);self.conn(n,'Scale',scale);self.conn(n,'Detail',float(detail));return n
    def bump(self,co,strength,dist,x,y):
        n=self.node('Bump',x,y);self.conn(n,"Height",co);self.conn(n,'Strength',strength);self.conn(n,'Distance',dist);return n.outputs[0]
    def image(self,tile,suf,co,x,y):
        path=ROOT/'assets'/'pbr'/f'{tile}_{suf}.jpg'
        im=bpy.data.images.load(str(path),check_existing=True)
        if suf!='albedo':im.colorspace_settings.name='Non-Color'
        n=self.node('TexImage',x,y);n.image=im;self.conn(n,'Vector',co)
        return n.outputs[0]
def make(k):
    from surface import make as material
    return material(k)
