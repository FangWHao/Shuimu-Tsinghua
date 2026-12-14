from pathlib import Path
import bpy,math,sys
from math import *
from mathutils import Vector, Euler
import palette, optics
def solar(hour,day=282,lat=40.001,lon=116.322):
    # Approximate apparent sun vector in local east-north-up / UTC+08.
    g=2*pi/365*(day-1+(hour-12)/24)
    e=229.18*(.000075+.001868*cos(g)-.032077*sin(g)-.014615*cos(2*g)-.040849*sin(2*g))
    d=.006918-.399912*cos(g)+.070257*sin(g)-.006758*cos(2*g)+.000907*sin(2*g)-.002697*cos(3*g)+.00148*sin(3*g)
    t=radians((hour-12)*15+lon-120+e/4);L=radians(lat)
    return Vector((-cos(d)*sin(t),sin(d)*cos(L)-cos(d)*cos(t)*sin(L),sin(d)*sin(L)+cos(d)*cos(t)*cos(L)))
def lighting(sc,hour,frame=None,day=282):
    sc['Beijing day of year']=int(day)
    sc['Beijing clock']=float(hour)
    sun=bpy.data.objects['Sun • 北京']
    n=sc.world.node_tree.nodes;sky=n['Physical sky'];bg=n['Ambient']
    v=solar(hour,day)
    el=asin(v.z)
    sky.sun_elevation=max(.009,el);sky.sun_rotation=atan2(v.x,v.y)
    sun.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    optics.orientation(sc,v,frame)
    sun.data.energy=5.23*max(0.,min(1.,v.z/.4))**.52
    u=max(0,min(.95,(.53-v.z)*1.87))
    sun.data.color=(1.,.875-.376*u,.724-.643*u)
    bg.inputs['Strength'].default_value=.296 if v.z>0 else .061
    if frame:
        sun.keyframe_insert("rotation_euler",frame=frame)
        sun.data.keyframe_insert("energy",frame=frame);sun.data.keyframe_insert("color",frame=frame)
        sky.keyframe_insert("sun_elevation",frame=frame);sky.keyframe_insert("sun_rotation",frame=frame)
        bg.inputs['Strength'].keyframe_insert('default_value',frame=frame)
def local(x,y,deg,p):
    a=radians(deg);u,v,z=p
    return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z)
def setup(sc,link,meta):
    world=bpy.data.worlds.new("北京 • 秋日晴空");sc.world=world;world.use_nodes=True
    n=palette.Nodes(world)
    sky=n.node('TexSky',-581,321,'Physical sky')
    sky.sky_type='MULTIPLE_SCATTERING';sky.sun_disc=False;sky.altitude=47;sky.aerosol_density=1.35;sky.air_density=1.03
    bg=n.node('Background',-131,284,'Ambient');out=n.node('OutputWorld',201,290)
    n.conn(bg,0,sky.outputs[0]);n.conn(out,0,bg.outputs[0])
    data=bpy.data.lights.new("北京 • 秋日",'SUN');sun=link("Sun • 北京","00 相机与光照 / 太阳",data);data.angle=radians(.85)
    optics.environment(sc,n,bg,sky)
    lighting(sc,15.84)
    cams={}
    def cam(key,title,xyz,target,lens=43,ortho=None,az=0,shift=0,exposure=0,focus_m=None,fstop=None):
        if key in cams:raise RuntimeError('Choose a unique camera ID: '+key+' = '+cams[key].name+' / '+title)
        name=f'{key} | {title}'
        d=bpy.data.cameras.new(name);d.lens=lens;d.clip_start=.065;d.clip_end=71700;d.shift_y=shift
        o=link(name,"00 相机与光照 / 固定机位",d);o.location=xyz;o.rotation_euler=(Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
        select={'Sails':(1.244,6.3),'Pair':(3.08,5.6),'Pondlife':(4.612,7.1),'Ripple':(4.206,6.8),'Rill':(7.242,4.5),
                'Crown':(10.43,5.6),'Spray':(4.895,5.3),'Pods':(3.6,8.),'Seating':(3.817,5.196),'Thicket':(36.1,8.),'Turf':(9.62,14)}
        if key in select:focus_m,fstop=select[key]
        if focus_m or fstop:
            d.dof.use_dof=True
            d.dof.focus_distance=float(focus_m or (Vector(target)-Vector(xyz)).length)
            d.dof.aperture_fstop=fstop or 8.
            d.dof.aperture_blades=9
            d.dof.aperture_rotation=.158
        if ortho:d.type='ORTHO';d.ortho_scale=ortho;o.rotation_euler=(0,0,radians(az))
        o['exposure_add']=exposure;o['target']=tuple(target)
        cams[key]=o;return o
    def focus(key,title,P,src,to,lens=43,**kw):
        if key in ('Seats','Stage','Quiet','Seating','Stalls'):kw['exposure']=kw.get('exposure',0.)+2.381
        return cam(key,title,local(*P,src),local(*P,to),lens,**kw)
    G=(-318.74,-143,1.696);H=(-318.56,160.17,3.03);M=(372.84,-74.23,1.644)
    focus('Gate','二校门',G,(6.32,-19.99,1.529),(-.14,0,4.044),33.33)
    focus('GateFront','二校门 · 正立面',G,(0,-21.842,1.481),(0,0,4.042),36.72,focus_m=19.31,fstop=7.11)
    focus('Scroll','匾额与柱式',G,(-3.43,-7.72,3.9),(-.38,0,6.47),46)
    focus('Hall','大礼堂',H,(-3.5,-82,2.4),(0,0,11.45),49)
    focus('SunSeats','窗光 · 观众席',H,(-6.49,-6.133,4.772),(5.433,4.194,2.165),36.85,exposure=1.937,focus_m=13.65,fstop=5.1)
    focus('SideBox','包厢 · 红砖与檐口',H,(9.024,-8.33,7.182),(-3.056,-.743,9.497),22.78,exposure=1.772)
    focus('Dome','铜穹顶',H,(-60,-70,50),(0,.3,11),43)
    cam('Turf','大草坪 · 草尖',(-308.425,24.323,.325),(-318.71,151.88,7.82),46.81,exposure=.249)
    cam('Steps','礼堂前的秋日',(-330.41,102.239,1.621),(-318.9,152.71,7.948),33.541,exposure=.162)
    cam('Lawn','大草坪 · 东侧',(-282.94,19.67,1.376),(-337.17,127.9,7.31),42.06,exposure=.24)
    cam('Gold','主楼前的银杏',(388.49,-288.47,1.664),(372.04,-75.216,13.94),46.67,exposure=.233)
    cam('Glimpse','梅林一隅',(-362.12,62.04,.914),(-349.41,112.31,4.93),28.4,exposure=.491)
    cam('Axis','日晷与礼堂',(-302.67,-61.22,1.95),(-318.84,159.7,9.87),92)
    focus('Seats','大礼堂 · 楼座',H,(.12,-10.967,8.03),(0,7,5.79),15.67,exposure=-.47)
    focus('Stage','大礼堂 · 台口',H,(0,8.28,3.75),(0,-8.1,5.15),15.05,exposure=-.47)
    focus('Stalls','大礼堂 · 池座',H,(.062,-14.643,2.829),(.04,7.887,5.449),21.12,exposure=-.39)
    focus('Quiet','大礼堂 · 侧窗入光',H,(-8.18,-10.873,3.24),(3.33,3.757,5.942),21.89,exposure=-.41)
    focus('Seating','大礼堂 · 扶手和绒面',H,(.22,.156,2.995),(1.798,-2.615,2.04),42.89,exposure=-.232)
    focus('Main','中央主楼',M,(.88,-130.46,1.721),(.167,1,22.873),31.71,exposure=.162)
    focus('MainAir','东区轴线',M,(126,-292,158),(0,3,12),41)
    focus('Atrium','主楼 · 大厅',M,(.21,4.74,5.477),(0,23,8.74),17.15,exposure=-.77)
    cam('Campus','北京主校区',(1007,-2400,2415),(-161,-43,13),42.14,exposure=.22)
    cam('District','海淀 · 北望主校区',(964,-2830,3445),(-161,0,16),36.4,exposure=.192)
    cam('WestHills','西山 · 北望万泉河',(786,-267,209),(-826,118,128),42.4,exposure=.0)
    cam('Evening','西山日影',(496,1027,291),(-577,-487,60),43.04,exposure=.06)
    cam('OldAxis','清华园 · 南望',(99.84,449.71,241),(-396.31,-28.4,21.4),42.24,exposure=.086)
    cam('SouthAerial','东南校门至大礼堂',(837,-1201,815),(-113,192,12),35.838,exposure=.19)
    cam('GateSky','主楼与广场',(528,-525,146),(313,29,10),56.94,exposure=.135)
    cam('LibrarySky','旧区 · 一脉相承',(-43,40.3,182),(-377,242,1.25),34.215,exposure=.09)
    cam('Aureole','光影 · 大草坪',(-147,255,108),(-389,29,3),50)
    cam('Reflections','光影 · 工字厅',(-417.176,130.127,2.33),(-460.4,99.2,3.3),40)
    cam('NorthUp','校园分区 • 北向上',(-165,70,3020),(-165,70,0),ortho=2505)
    cam('Plan','正射 · 北向上',(-165,70,3020),(-165,70,0),ortho=4460)
    cam('Map','正射 · 校图方向',(-165,70,3020),(-165,70,0),ortho=4460,az=3.48)
    cam('HeritageAir','礼堂 · 草坪之上',(-308.46,-49.63,57.78),(-319.03,149.14,13.44),39.12,exposure=.235)
    cam('NorthLine','从大草坪到海淀北部',(-312.82,23.73,52.11),(-318.61,159.11,29.42),33.65,exposure=.191)
    cam('PineSun','礼堂与西山夕照',(-241.35,202.49,53.72),(-320.07,151.08,27.1),30.16,exposure=.04)
    cam('LibraryRise','旧馆上空的秋色',(-190.34,41.15,47.67),(-302.16,157.8,21.69),41.52,exposure=.196)
    cam('Yufeng','西山向晚',(101.3,-138.19,131.),(-6025.4,-800.86,17.),104.,exposure=.029)
    cam('Family','教工住区',(-365.3,-400.4,41.17),(-501.4,-354.,9.2),47.76,exposure=.213)
    cam('Housing','中楼与西楼',(-447.117,-399.938,19.061),(-477.39,-349.,8.677),44.216,exposure=.136)
    cam('Ridge','瓦屋面与出风口',(-446.267,-382.59,24.687),(-433.17,-361.661,14.262),41.384,exposure=.043)
    cam('SouthWest','老屋顶',(-867.51,-685.8,132.77),(-432.3,-418.39,8.61),57.17,exposure=.04)
    cam('Old','西区历史建筑群',(-185,-396,315),(-367,137,7),45)
    for row in meta['props'].get('cameras',[]):
        # Support catalogs from before the two different hydraulic halls got permanent distinct keys.
        if row['key']=='Flume' and row['title'].startswith('大草坪东侧'):row['key']='LawnHydraulic'
        if row['key']=='NewHydro':row['xyz']=(-227.94,120.17,1.944);row['lens']=25.53
        if row['key']=='One':row['xyz']=(-318.72,-98.274,1.86);row['lens']=27.366
        if row['key'] in ('One','Two'):row['exposure']=.962 if row['key']=='One' else .595
        if row['key']=='Linyi':row['xyz']=(-763.38,-107.56,1.84)
        cam(**row)
    # Retain the final location-scout shots in the full scene.
    if 'east_corridor' in meta['props'] and 'building_totals' in meta['props']:
        import scout
        for key,title,pos,aim,mm,ev in scout.SHOTS:
            if key not in cams:cam(key,title,pos,aim,mm,exposure=ev)
    sc.camera=cams.get(meta['props'].get('default','Campus'))
    if meta['props'].get('tour'):
        import motion;motion.direct(sc,link,cams)
    return cams
