"""Render one or several views from a saved .blend. Kept separate to test reopening the file."""
import sys,math,time,os,json,bpy,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import rig
def gpu(sc,device='OPTIX'):
    sc.render.engine='CYCLES'
    if device=='CPU':sc.cycles.device='CPU';return
    try:
        pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type=device;pr.refresh_devices()
        for d in pr.devices:d.use=d.type==device
        sc.cycles.device='GPU' if any(d.use for d in pr.devices) else 'CPU'
        print("Using:",[(d.name,d.type) for d in pr.devices if d.use],flush=True)
    except Exception as e:print(e);sc.cycles.device='CPU'
def parse():
    a=argparse.ArgumentParser()
    a.add_argument('blend');a.add_argument('views');a.add_argument('--width',type=int,default=960)
    a.add_argument('--height',type=int,default=0);a.add_argument('--quality',type=int,default=12)
    a.add_argument('--dir',default='checks');a.add_argument('--suffix',default='');a.add_argument('--device',default='OPTIX')
    a.add_argument('--day',type=int,choices=range(1,367),metavar='1..366',help='Day of year for the local sun direction')
    a.add_argument('--depth',choices=('8','16'),default='8',help='Bits per PNG channel')
    a.add_argument('--hour',type=float);a.add_argument('--exposure',type=float,default=0);a.add_argument('--fast',action='store_true');a.add_argument('--no-persist',action='store_true')
    a.add_argument('--profile',default='')
    a.add_argument('--air2',action='store_true')
    a.add_argument('--legacy-air',action='store_true')
    a.add_argument('--compact',action='store_true',help='Activate distance bands on an older pack')
    a.add_argument('--recompose',action='store_true',help='Apply the current optical pipeline to an older packed test')
    a.add_argument('--sector',type=float,help='Conservative off-frame culling margin in metres')
    a.add_argument('--reach',type=float,help='Limit optional tests to this radius in metres')
    a.add_argument('--bare',action='store_true',help='Inspect raw Cycles beauty pass')
    return a.parse_args(sys.argv[sys.argv.index('--')+1:])
def work(args):
    p=ROOT/args.blend;bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
    sc=bpy.context.scene;gpu(sc,args.device)
    if args.compact:
        import focusfield
        focusfield.retrofit(sc)
    day=getattr(args,'day',None)
    if day is not None and args.hour is None:args.hour=sc.get('Beijing clock',16.02)
    day=day or sc.get('Beijing day of year',282)
    if sc.get('Optics') and (args.profile or args.hour is not None or args.recompose):
        import sensor
        if not args.profile and not args.recompose:args.profile=sc['Optics']
        sensor.clear(sc)
    if args.profile:
        import sensor
        if args.hour is not None:rig.lighting(sc,args.hour,day=day)
        sensor.develop(sc,args.profile)
    elif args.recompose:
        import optics
        optics.compose(sc);optics.horizon(sc)
    sc.cycles.samples=args.quality;sc.cycles.use_adaptive_sampling=args.quality>=24;sc.cycles.adaptive_threshold=.0128 if args.quality>=96 else .0187 if args.quality>45 else .041
    if args.quality>=46:
        sc.cycles.adaptive_min_samples=13 if args.quality<80 else 24
        sc.cycles.transparent_max_bounces=12
        sc.cycles.max_bounces=7
    sc.render.resolution_x=args.width;sc.render.resolution_y=args.height or int(args.width*9/16)
    sc.render.resolution_percentage=100;sc.render.use_persistent_data=not args.no_persist;sc.render.use_file_extension=True
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth=getattr(args,'depth','8');sc.render.image_settings.color_mode='RGB'
    if args.fast:
        sc.cycles.max_bounces=2;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=1;sc.cycles.transmission_bounces=2;sc.cycles.transparent_max_bounces=3
    d=ROOT/args.dir;d.mkdir(exist_ok=True,parents=True)
    base=sc.view_settings.exposure
    sector=None
    if getattr(args,'sector',None) or getattr(args,'reach',None):
        from frameclip import Sector
        sector=Sector(sc,args.sector or 158.,args.reach)
    for key in args.views.split(','):
        if '@' in key:key,fr=key.split('@');fr=int(fr)
        else:fr=1
        sc.frame_set(fr)
        if key!='auto':
            import scout
            ob=next((o for o in sc.objects if o.type=='CAMERA' and o.name.split(' | ')[0]==key),None)
            sc.camera=ob or scout.temporary(sc,key)
        if args.recompose or args.profile:
            for o in sc.objects:
                if '薄尘与窗光' in o.name:o.hide_render=(o.location-sc.camera.location).length>50.
        if sector:
            bpy.context.view_layer.update()
            sector.apply()
        sc.render.use_compositing=not args.bare and sc.camera.data.type!='ORTHO'
        if args.hour is not None and not args.profile:rig.lighting(sc,args.hour,day=day)
        sc.view_settings.exposure=base+sc.camera.get('exposure_add',0)+args.exposure
        nm=key+('_%04d'%fr if fr!=1 else '')+args.suffix
        sc.render.filepath=str(d/(nm+'.png'));print("Render",nm,sc.camera.name,sc.view_settings.exposure,flush=True)
        start=time.time()
        bpy.ops.render.render(write_still=True)
        print("PNG",nm,"took",round(time.time()-start,2),flush=True)
if __name__=="__main__":work(parse())
