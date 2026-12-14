"""A small two-stage Cycles negative pipeline for one local camera take.
Trace all shutter times on the GPU. Hand the undenoised linear RGBA,
denoise guides and unmodified camera passes to a CPU compositor as 32-bit
multi-layer OpenEXR, in parallel with the next path trace. Only files
owned by this run inside its private temporary directory are consumed.
"""
from pathlib import Path
import sys,json,os,subprocess,time,tempfile,shutil,uuid,math
import bpy
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'build'/'developing'
def try_io(fn,*args):
    # A just-renamed marker can still be locked by the file system on Windows.
    for j in range(32):
        try:return fn(*args)
        except PermissionError:
            if j==31:raise
            time.sleep(min(.35,.024*(1+j)))
def write(p,d):
    q=p.with_suffix(p.suffix+'.part')
    q.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
    try_io(os.replace,q,p)
def read(p):return json.loads(try_io(lambda:p.read_text(encoding='utf8')))
def now():return time.strftime('%H:%M:%S')
def latent(sc):
    sc.render.use_compositing=False
    sc.render.use_sequencer=False
    sc.cycles.use_denoising=False
    sc.view_layers[0].cycles.denoising_store_passes=True
    sc.render.image_settings.media_type='MULTI_LAYER_IMAGE'
    sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
    sc.render.image_settings.exr_codec='NONE'
    sc.render.image_settings.color_mode='RGBA'
    sc.render.image_settings.color_depth='32'
    sc.render.use_file_extension=True
def trace(sc,opt,spec,root,ids,track):
    folder=BASE/(spec['key']+'_'+uuid.uuid4().hex[:12])
    folder.mkdir(parents=True,exist_ok=False)
    key=spec['key'];count=spec['count']
    remain=[i for i in ids if opt.overwrite or not (root/f'{key}_{i:04d}.png').exists()]
    if not remain:return
    assert all(0<=i<count for i in remain)
    camera=sc.camera
    info=dict(key=key,spec=spec,tag=opt.tag,width=sc.render.resolution_x,height=sc.render.resolution_y,ids=remain,track=track,
              sensor=sc.view_settings.view_transform,look=sc.view_settings.look)
    write(folder/'batch.json',info)
    latent(sc)
    logfile=BASE/('develop_'+folder.name+'.txt')
    with logfile.open('wb') as log:
        cmd=[bpy.app.binary_path,'-b','--factory-startup','--disable-autoexec','--python-exit-code','1','-P',str(ROOT/'src'/'tour.py'),'--',key,'--device','CPU','--lab-path',folder.name]
        worker=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,cwd=ROOT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        print('LAB',folder.name,logfile,flush=True)
        def check():
            if worker.poll() is not None:raise RuntimeError('Development stopped: '+str(logfile))
        try:
            for i in remain:
                check()
                while len(list(folder.glob('*.exr')))>=spec.get('pipeline',2):
                    check();time.sleep(.11)
                assert shutil.disk_usage(folder).free>3400000000
                start=time.monotonic()
                tm=time.time()
                print('EXPOSE',now(),key,i,count,flush=True)
                sc.frame_set(spec['start']+i)
                filepath=folder/f'{i:04d}.exr'
                sc.render.filepath=str(filepath)
                bpy.ops.render.render(write_still=True)
                assert filepath.exists() and filepath.stat().st_size>500
                elapsed=round(time.monotonic()-start,3)
                print('NEGATIVE',now(),key,i,elapsed,filepath.stat().st_size,flush=True)
                write(folder/f'{i:04d}.ready',dict(i=i,sec=elapsed,start=tm,ev=sc.view_settings.exposure))
        finally:
            write(folder/'wrap.json',dict(time=time.time()))
            rc=worker.wait(timeout=1600)
    if rc:raise RuntimeError('Lab failed, consult '+str(logfile))
    assert all((root/f'{key}_{i:04d}.png').is_file() for i in remain)
    print('PRINTED',len(remain),key,flush=True)
def darkroom(o,info):
    # The compositor has the same calibrated camera and sun, including every
    # driver at 24 fps. It has zero scene meshes. It cannot render a second view.
    import rig,sensor,lensbook
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.threads_mode='FIXED';sc.render.threads=info['spec'].get('lab_threads',16)
    spec=info['spec']
    filename=(ROOT/spec['blend']).with_suffix('')/'assembly.json'
    meta=read(filename)
    anchors=[x for x in meta['props'].get('cameras',[])if x['key']==spec['anchor']]
    def link(name,layer,data):
        ob=bpy.data.objects.new(name,data)
        sc.collection.objects.link(ob);return ob
    rig.setup(sc,link,{'props':{'cameras':anchors}})
    rig.lighting(sc,spec['h'],day=spec.get('day',282))
    sensor.develop(sc,spec['profile'])
    sc.render.use_compositing=True;sc.render.use_sequencer=False
    sc.render.compositor_precision='FULL';sc.render.compositor_device='CPU'
    sc.render.resolution_x=info['width'];sc.render.resolution_y=info['height'];sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='16' if info['width']>=3000 or spec.get('rgb16') else '8'
    sc.render.image_settings.compression=spec.get('png',5)
    sc.render.dither_intensity=.577
    sc.cycles.samples=1;sc.cycles.use_denoising=False;sc.cycles.device='CPU'
    cam,track=lensbook.studio(sc,spec)
    for row,actual in zip(track,info['track']):
        assert max(abs(a-b) for a,b in zip(row[:-1],actual[:-1]))<.012,(row,actual)
    sc.view_settings.view_transform=info['sensor'];sc.view_settings.look=info['look']
    return sc
def replace_layers(sc,im):
    net=sc.compositing_node_group
    old=net.nodes['Cycles']
    n=net.nodes.new('CompositorNodeImage')
    n.image=im
    n.location=(-2650,300)
    print('INPUTS',[(x.name,x.type,x.enabled)for x in n.outputs],flush=True)
    den=net.nodes.new('CompositorNodeDenoise')
    den.location=(-2230,190)
    print('DENOISE',[(x.name,x.type)for x in den.inputs],flush=True)
    def choose(*ks):
        for k in ks:
            if n.outputs.get(k):return n.outputs[k]
        raise ValueError(ks)
    def plug(k,v):
        if den.inputs.get(k):den.inputs[k].default_value=v
        else:print('Legacy API socket?',k,flush=True)
    if hasattr(den,'prefilter'):den.prefilter='ACCURATE'
    if hasattr(den,'use_hdr'):den.use_hdr=True
    if den.inputs.get('HDR'):plug('HDR',True)
    if den.inputs.get('Prefilter'):plug('Prefilter','Accurate')
    if den.inputs.get('Quality'):plug('Quality','High')
    net.links.new(choose('Image','Combined','Noisy Image'),den.inputs['Image'])
    net.links.new(choose('Denoising Normal','DenoisingNormal'),den.inputs['Normal'])
    net.links.new(choose('Denoising Albedo','DenoisingAlbedo'),den.inputs['Albedo'])
    mapping={'Image':den.outputs[0]}
    for x in old.outputs:
        if not x.is_linked:continue
        y=mapping.get(x.name) or choose(x.name)
        links=list(x.links)
        print('CONNECT',x.name,'to',y.name,len(links),flush=True)
        for l in links:net.links.new(y,l.to_socket)
    net.nodes.remove(old);return n
def develop(o):
    assert o.device=='CPU' and o.lab_path.startswith(o.key+'_')
    folder=(BASE/o.lab_path).resolve()
    assert folder.parent==BASE.resolve() and folder.is_dir()
    info=read(folder/'batch.json')
    spec=info['spec'];key=spec['key']
    assert key==o.key
    dest=ROOT/'build'/'frames'/info['tag'] if info['tag'] else BASE.parent/'negatives'
    root=dest/key;assert root.is_dir()
    sc=darkroom(o,info);node=None;prev=None
    for i in info['ids']:
        token=folder/f'{i:04d}.ready'
        t=time.monotonic()
        while not token.is_file():
            if (folder/'wrap.json').exists() and not token.is_file():raise RuntimeError('Exposure incomplete, resubmit shot')
            if time.monotonic()-t>1900:raise RuntimeError('No feed')
            time.sleep(.093)
        t=time.monotonic();state=read(token)
        raw=folder/f'{i:04d}.exr'
        im=bpy.data.images.load(str(raw),check_existing=False)
        print("INPUT",im.type,im.source,im.size[:],flush=True)
        if node is None:node=replace_layers(sc,im)
        else:node.image=im
        if prev is not None:bpy.data.images.remove(prev)
        prev=im
        print('PROCESS',now(),key,i,im.name,flush=True)
        sc.frame_set(spec['start']+i)
        sc.view_settings.exposure=state['ev']
        target=root/f'{key}_{i:04d}.png'
        tmp=target.with_suffix('.writing.png')
        sc.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        assert tmp.is_file() and tmp.stat().st_size>500
        import struct
        with tmp.open("rb") as pic:
            assert struct.unpack(">II",pic.read(24)[16:])==(info["width"],info["height"])
        try_io(os.replace,tmp,target)
        tm=time.time()
        rec=dict(now=tm,shot=key,i=i,duration=round(tm-state['start'],3),frame=spec['start']+i,size=target.stat().st_size,
                 trace_s=state['sec'],print_s=round(time.monotonic()-t,3))
        with (root/'ledger.jsonl').open('a',encoding='utf8')as f:print(json.dumps(rec),file=f)
        print('DONE',rec,flush=True)
        assert raw.parent==folder and raw.name==f'{i:04d}.exr'
        # Private bounded producer/consumer spool, exclusively generated above.
        try_io(raw.unlink)

