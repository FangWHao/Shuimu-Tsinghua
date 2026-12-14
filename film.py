"""24 fps photography, sound, picture finishing and assembly for Shuimu."""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from scipy.io import wavfile
from fetch import ROOT, recover, select

BUILD = ROOT / 'build'
OUT = ROOT / 'film/exports'
EDIT = json.loads((ROOT / 'film/edit.json').read_text('utf8'))
FF = imageio_ffmpeg.get_ffmpeg_exe()
DEFAULT_BLENDER = (os.environ.get('BLENDER') or shutil.which('blender') or
                   r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')


def ff(*args):
    subprocess.run([FF, '-hide_banner', '-nostdin', '-xerror', '-v', 'warning', '-y',
                    *map(str, args)], cwd=ROOT, check=True)


def mix():
    recover(select(audio=True), allow_edits=True)
    BUILD.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True, parents=True)
    tracks = []
    for f in select(audio=True):
        rate, x = wavfile.read(ROOT / f)
        if rate != 48000 or x.shape != (7152000, 2) or not np.isfinite(x).all():
            raise ValueError(f)
        tracks.append(x)
    signal = tracks[0].astype(np.float64) + tracks[1]
    signal[:360] *= np.sin(np.linspace(0, np.pi/2, 360)[:, None]) ** 2
    signal[-816:] *= np.cos(np.linspace(0, np.pi/2, 816)[:, None]) ** 2
    raw = BUILD / 'sum.wav'
    wavfile.write(raw, 48000, signal.astype(np.float32))
    pcm = OUT / 'Shuimu_149_PCM24.wav'
    aac = BUILD / 'sound.m4a'
    ff('-i', raw, '-af', 'volume=2.5500dB:precision=double,aresample=osf=s32:output_sample_bits=24:dither_method=triangular_hp',
       '-c:a', 'pcm_s24le', '-ar', 48000, '-metadata', 'title=水木之间 · 原声', pcm)
    ff('-i', pcm, '-c:a', 'aac', '-b:a', '320k', '-ar', 48000, '-ac', 2, '-movflags', '+faststart', aac)
    return aac


def finish(k, source, output, sample=False):
    options = EDIT[k]['options'].copy()
    if sample:
        options[options.index('-frames:v') + 1] = '1'
        vf = options.index('-vf') + 1
        options[vf] = 'settb=' + options[vf].split('settb=', 1)[1]
    tmp = output.with_suffix('.writing.mp4')
    ff('-threads', 3, '-i', source, *options, tmp)
    if imageio_ffmpeg.count_frames_and_secs(str(tmp))[0] != (1 if sample else EDIT[k]['stop']-EDIT[k]['first']):
        raise ValueError('Incorrect frame count for ' + k)
    tmp.replace(output)


def shoot(k, args, folder):
    cut = EDIT[k]
    output = folder / (k + '.mp4')
    if args.resume and output.exists():
        return output
    start, stop = cut['capture']
    tag = 'release'
    if args.sample:
        start = (cut['first'] + cut['stop']) // 2
        stop, tag = start + 1, 'sample'
    frame_dir = BUILD / 'frames' / tag / k
    cmd = [args.blender, '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
           '-P', str(ROOT / 'src/tour.py'), '--', k, '--tag', tag, '--device', args.device,
           '--width', str(cut['width']), '--from-frame', str(start), '--to', str(stop)]
    if not args.resume:
        cmd.append('--overwrite')
    subprocess.run(cmd, check=True, cwd=ROOT)
    src = folder / (k + '.mkv')
    vf = 'format=gbrp16le,setsar=1'
    if cut['width'] == 3840:
        vf = 'format=gbrp16le,zscale=w=1920:h=1080:filter=spline36:matrixin=gbr:matrix=gbr:rangein=full:range=full,' + vf
    ff('-threads', 3, '-framerate', 24, '-start_number', start, '-start_number_range', 1,
       '-i', frame_dir / (k + '_%04d.png'), '-filter_threads', 5 if k == 'A01' else 4,
       '-frames:v', stop-start, '-an', '-vf', vf, '-color_range', 'pc', '-colorspace', 0,
       '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-c:v', 'ffv1', '-level', 3,
       '-threads', 6, src)
    if args.ve:
        target = folder / (k + '.nr.mkv')
        target.unlink(missing_ok=True)
        subprocess.run([args.ve, 'render', str(src), '--nr-preset', 'b', '--strength', '0.320',
                        '--gpu', '0', '--json', '--quiet', '-o', str(target), '--codec', 'ffv1',
                        '--container', 'mkv', '--quality', 'max'], cwd=args.ve.parent, check=True)
        src.unlink()
        src = target
    finish(k, src, output, args.sample)
    src.unlink()
    if not args.keep_frames:
        for i in range(start, stop):
            (frame_dir / f'{k}_{i:04d}.png').unlink()
    print('Finished', output, flush=True)
    return output


def assemble(folder):
    aac = mix()
    listing = folder / 'film.ffconcat'
    listing.write_text('ffconcat version 1.0\n' + ''.join(f'file {k}.mp4\n' for k in EDIT), encoding='utf8')
    target = OUT / 'Shuimu_149_1080p.mp4'
    tmp = target.with_suffix('.writing.mp4')
    ff('-f', 'concat', '-safe', 0, '-i', listing, '-i', aac, '-map', '0:v:0', '-map', '1:a:0',
       '-c', 'copy', '-map_metadata', -1, '-metadata', 'title=水木之间 · 清华园之秋',
       '-metadata', 'artist=水木之间', '-metadata', 'comment=清华大学校园三维重建 · 秋日光影习作 / A digital reconstruction.',
       '-metadata', 'description=' + (ROOT / 'film/credits.txt').read_text('utf8').strip(),
       '-metadata:s:a:0', 'language=zxx', '-metadata:s:a:0', 'handler_name=Original score & field sound',
       '-metadata:s:v:0', 'handler_name=Shuimu | 24 fps | Rec.709', '-video_track_timescale', 24000,
       '-movie_timescale', 48000, '-movflags', '+faststart', tmp)
    if imageio_ffmpeg.count_frames_and_secs(str(tmp))[0] != 3576:
        raise ValueError('Expected 3576 frames')
    tmp.replace(target)
    print(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender', default=DEFAULT_BLENDER)
    parser.add_argument('--device', default='OPTIX')
    parser.add_argument('--shot', choices=EDIT)
    parser.add_argument('--audio', action='store_true')
    parser.add_argument('--sample', action='store_true', help='Single central frame, in a separate directory')
    parser.add_argument('--keep-frames', action='store_true')
    parser.add_argument('--resume', action='store_true', help='Reuse completed shots and frames after interruption')
    post = parser.add_mutually_exclusive_group()
    post.add_argument('--native', action='store_true', help='Use the built-in Cycles and FFmpeg workflow')
    post.add_argument('--ve', type=Path, help='Path to the optional legacy post-processing CLI')
    args = parser.parse_args()
    if args.audio:
        return mix()
    if not args.ve and not args.native:
        parser.error('Use --native for the built-in workflow or specify a compatible post-processing CLI')
    if args.ve:
        args.ve = args.ve.resolve(strict=True)
    folder = BUILD / ('samples' if args.sample else 'cut') / ('nrb32' if args.ve else 'native')
    folder.mkdir(exist_ok=True, parents=True)
    recover(select(shot=args.shot, film=True), allow_edits=True)
    for k in [args.shot] if args.shot else EDIT:
        shoot(k, args, folder)
    if not args.shot and not args.sample:
        assemble(folder)


if __name__ == '__main__':
    main()
