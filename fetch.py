"""Recover original, editable Blender blocks and sound stems from the source release."""
import argparse
import hashlib
import json
import mmap
import os
import shutil
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import zstandard as zstd

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / '.sources'
INDEX = ROOT / 'recipes'
URL = 'https://github.com/FangWHao/Shuimu-Tsinghua/releases/download/sources-v1/'
MANIFEST = json.loads((INDEX / 'index.json').read_text(encoding='utf8'))
FILES = MANIFEST['files']


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def check(p, info):
    return p.is_file() and p.stat().st_size == info['size'] and digest(p) == info['sha256']


def get_pack(info):
    name = info['name']
    dest = CACHE / name
    if check(dest, info):
        return dest
    partial = dest.with_suffix('.part')
    for attempt in range(5):
        try:
            print('Downloading', name, flush=True)
            with urllib.request.urlopen(URL + name, timeout=120) as src, partial.open('wb') as out:
                shutil.copyfileobj(src, out, 2**20)
            if not check(partial, info):
                raise ValueError('Bad SHA-256 for ' + name)
            partial.replace(dest)
            return dest
        except (OSError, ValueError) as err:
            if attempt == 4:
                raise
            print(err, flush=True)
            time.sleep(2 ** attempt)


def read_array(name):
    return np.frombuffer(zstd.ZstdDecompressor().decompress((INDEX / name).read_bytes()), '<u4')


def select(shot=None, audio=False, master=False, film=False):
    if shot:
        data = json.loads((ROOT / 'film/shotlist' / (shot + '.json')).read_text(encoding='utf8'))
        names = [data['blend']]
        if shot == 'I06':  # Library trees outside the lecture hall
            names.append('stage/classes03.blend')
        return names
    if master:
        return ['Tsinghua.blend']
    if audio:
        return [f for f in FILES if f.endswith('.wav')]
    return [f for f in FILES if not film or f != 'Tsinghua.blend']


def recover(names, *, verify=False, jobs=3, allow_edits=False):
    needed = {}
    for name in names:
        target = ROOT / name
        if target.exists():
            if allow_edits or check(target, FILES[name]):
                continue
            raise ValueError(f'{name} differs from the release. Back up or move your edits before restoring.')
        if verify:
            raise FileNotFoundError(name)
        needed[name] = read_array(FILES[name]['recipe'])
    if not needed:
        print('Sources ready:', len(names))
        return
    lengths = read_array('lengths.zst')
    used = np.zeros(len(lengths), dtype=bool)
    for ids in needed.values():
        used[ids] = True
    packs = [p for p in MANIFEST['packs'] if used[p['begin']:p['end']].any()]
    peak = (sum(FILES[n]['size'] for n in needed)
            + sum(p['raw'] + (0 if (CACHE / p['name']).exists() else p['size']) for p in packs))
    print(f'{len(packs)} packs, up to {peak/2**30:.2f} GiB extra space', flush=True)
    if shutil.disk_usage(ROOT).free < peak:
        raise OSError('Insufficient disk space to extract selected sources')
    CACHE.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(get_pack, packs))
    offsets = np.zeros(len(lengths), dtype=np.int64)
    decoder = zstd.ZstdDecompressor()
    with tempfile.TemporaryFile(dir=CACHE) as tmp:
        for info in packs:
            a, b = info['begin'], info['end']
            data = decoder.decompress((CACHE / info['name']).read_bytes())
            if len(data) != info['raw'] or sum(map(int, lengths[a:b])) != len(data):
                raise ValueError('Invalid layout in ' + info['name'])
            offsets[a:b] = tmp.tell() + np.cumsum(lengths[a:b], dtype=np.int64) - lengths[a:b]
            tmp.write(data)
        tmp.flush()
        with mmap.mmap(tmp.fileno(), 0, access=mmap.ACCESS_READ) as blocks:
            for name, ids in needed.items():
                target = ROOT / name
                target.parent.mkdir(parents=True, exist_ok=True)
                part = target.with_suffix(target.suffix + '.partial')
                print('Restoring', name, flush=True)
                sha = hashlib.sha256()
                with part.open('wb', buffering=2**20) as f:
                    for pos, size in zip(offsets[ids].tolist(), lengths[ids].tolist()):
                        block = blocks[pos:pos+size]
                        sha.update(block)
                        f.write(block)
                if sha.hexdigest() != FILES[name]['sha256'] or part.stat().st_size != FILES[name]['size']:
                    raise ValueError('Reconstruction failed for ' + name)
                if target.exists():
                    raise FileExistsError(target)
                part.rename(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--shot', choices=json.loads((ROOT/'film/edit.json').read_text('utf8')))
    mode.add_argument('--master', action='store_true')
    mode.add_argument('--audio', action='store_true')
    mode.add_argument('--film', action='store_true')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--jobs', type=int, default=3)
    a = parser.parse_args()
    recover(select(a.shot, a.audio, a.master, a.film), verify=a.verify, jobs=a.jobs)
