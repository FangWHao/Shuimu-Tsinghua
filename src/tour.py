"""Render individual shots at their actual 24 fps shutter with Cycles.
Example: blender -b -P src/tour.py -- A01 --frames 1,48,95 --tag scout
"""
from pathlib import Path
import os,sys,json,time,math,argparse,gc
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import rig,render,sensor,lensbook
def args():
    a=argparse.ArgumentParser()
    a.add_argument('key')
    a.add_argument('--frames',default='') # 0-based local frame numbers
    a.add_argument('--from-frame',type=int,default=0)
    a.add_argument('--to',type=int)
    a.add_argument('--tag',default='')
    a.add_argument('--device',default='OPTIX')
    a.add_argument('--width',type=int)
    a.add_argument('--settings',type=json.loads,default={})
    a.add_argument('--save',default='')
    a.add_argument('--lab-path',default='')
    a.add_argument('--camera-only',action='store_true')
    a.add_argument('--overwrite',action='store_true')
    return a.parse_args(sys.argv[sys.argv.index('--')+1:])
def spec_for(a):
    root=ROOT/'film'/'shotlist';spec=json.loads((root/(a.key+'.json')).read_text(encoding='utf8'))
    spec.update(a.settings)
    return spec
def prepare(sc,spec,opt):
    import lensbook
    sc.frame_start=1;sc.frame_end=2000
    sc.render.use_sequencer=False
    sc.timeline_markers.clear()
    render.gpu(sc,opt.device)
    if opt.device=="CPU":
        sc.render.threads_mode="FIXED";sc.render.threads=spec.get("threads",10)
    if sc.get("Optics"):sensor.clear(sc)
    rig.lighting(sc,spec['h'],day=spec.get('day',282))
    sensor.develop(sc,spec['profile'])
    sc.render.use_compositing=True
    sc.render.compositor_precision='FULL'
    sc.render.compositor_device=spec.get('compositor','CPU')
    sc.render.resolution_percentage=100
    sc.render.resolution_x=opt.width or 3840;sc.render.resolution_y=round(sc.render.resolution_x*spec.get('aspect',.5625))
    sc.render.use_persistent_data=spec.get("persist",True)
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_depth='16' if (opt.width or 3840)>=3000 or spec.get('rgb16') else '8'
    sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=spec.get('png',5)
    sc.render.dither_intensity=.577
    sc.render.use_motion_blur=spec.get('shutter',.5)>0.
    sc.render.motion_blur_shutter=spec.get('shutter',.5)
    sc.render.motion_blur_position='CENTER'
    r=sc.cycles
    r.use_denoising=True
    r.denoiser='OPENIMAGEDENOISE'
    r.denoising_quality='HIGH'
    r.denoising_use_gpu=spec.get("gpudn",False)
    r.denoising_input_passes='RGB_ALBEDO_NORMAL'
    r.denoising_prefilter=spec.get("prefilter","ACCURATE")
    r.max_bounces=spec.get('bounce',8)
    r.glossy_bounces=spec.get('gloss',4)
    r.diffuse_bounces=spec.get('diffuse',4)
    r.transmission_bounces=6
    r.transparent_max_bounces=spec.get('transparent',12)
    r.volume_bounces=2
    r.use_adaptive_sampling=True;r.adaptive_threshold=spec.get('noise',.023)
    r.adaptive_min_samples=spec.get('minimum',16);r.samples=spec.get("spp",128)
    r.light_sampling_threshold=.005
    r.pixel_filter_type="BLACKMAN_HARRIS";r.filter_width=spec.get('filter',1.52)
    r.seed=spec.get('seed',379);r.use_animated_seed=spec.get('animated_seed',True)
    r.use_auto_tile=bool(spec.get('tile',1536))
    if r.use_auto_tile:r.tile_size=spec.get('tile',1536)
    cam,track=lensbook.studio(sc,spec)
    if spec.get("screen"):
        import film_envelope
        film_envelope.project(sc,cam,spec,track)
    for o in sc.objects:
        if '薄尘与窗光' in o.name:o.hide_render=True
    if spec.get('sector') or spec.get('reach'):
        import frameclip
        region=frameclip.Sector(sc,spec.get('sector',100.),spec.get('reach'))
        sc.frame_set(spec['start']+spec['count']//2);bpy.context.view_layer.update()
        region.apply();sc.frame_set(spec['start'])
    if spec.get('effects'):
        import filmleaves
        report=filmleaves.add(sc,cam,spec)
        sc["Film Autumn report"]=json.dumps(report,ensure_ascii=False)
    if spec.get('interlude'):
        import importlib
        for mod in spec['interlude']:
            assert mod.startswith('film_')
            importlib.import_module(mod).add(sc,cam,spec)
    print('FILM',spec,flush=True)
    print('CAM',cam.name,track[0],track[-1],cam.data.dof.aperture_fstop,flush=True)
    return track
def main():
    a=args()
    if a.lab_path:
        import filmlab
        return filmlab.develop(a)
    if a.tag in ('feature_1920','feature_2560'):
        policy=ROOT/'film'/'feature'/'policy.json'
        if policy.exists() and json.loads(policy.read_text(encoding='utf8')).get('stop_after_chunk'):
            print('Exposure deferred by the feature plan',flush=True)
            return
    spec=spec_for(a)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/spec['blend']),load_ui=False)
    sc=bpy.context.scene
    p=ROOT/'build'/'negatives'
    if a.tag:p=ROOT/'build'/'frames'/a.tag
    root=p/spec['key'];root.mkdir(parents=True,exist_ok=True)
    track=prepare(sc,spec,a)
    s=spec['start'];n=spec['count']
    log=root/'ledger.jsonl'
    data=dict(effects=json.loads(sc.get('Film Autumn report','{}')),spec=spec,rows=track,columns='frame,x,y,z,u,v,w,mm,focus,ev'.split(','))
    (root/'take.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    if not a.tag:(ROOT/'film'/'camera'/(a.key+'.json')).write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    if a.save:
        sc.render.filepath='//renders/'+a.key+'_'
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/a.save),copy=True,compress=False)
    if a.camera_only:return
    ids=[int(i) for i in a.frames.split(',')] if a.frames else range(a.from_frame,n if a.to is None else a.to)
    if spec.get("lab"):
        import filmlab
        return filmlab.trace(sc,a,spec,root,ids,track)
    for i in ids:
        assert 0<=i<n
        target=root/(f'{a.key}_{i:04d}.png')
        if not a.overwrite and target.is_file() and target.stat().st_size>500:continue
        t=time.monotonic()
        sc.frame_set(s+i)
        tmp=target.with_suffix('.writing.png')
        sc.render.filepath=str(tmp)
        print('BEGIN',time.strftime('%H:%M:%S'),a.key,i,n,flush=True)
        bpy.ops.render.render(write_still=True)
        assert tmp.is_file() and tmp.stat().st_size>500
        os.replace(tmp,target)
        record=dict(now=time.time(),shot=a.key,i=i,duration=round(time.monotonic()-t,3),frame=s+i,size=target.stat().st_size)
        with log.open('a',encoding='utf8') as f:f.write(json.dumps(record)+'\n')
        print('DONE',record,flush=True)
if __name__=='__main__':main()

