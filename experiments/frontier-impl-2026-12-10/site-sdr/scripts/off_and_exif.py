"""Lane site-sdr round 2: (a) PHOTOS_SDR_LINEAR=off gives round 1's resize: its SDR sizes decode to the
same pixels as round 1's build of the same pairs (staging-new-p); (b) Exif: whether each size file has
an Exif item, in round 1 and both round-2 arms, and in the HDR sizes' source (the download).

  python off_and_exif.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
import pillow_avif  # noqa: F401

S = Path(r'C:\strehl-scratch\impl\site-sdr')
ARMS = {'round1': (S / 'repo-new-p', S / 'staging-new-p'),
        'off': (S / 'round2' / 'repo-new-off', S / 'round2' / 'staging-off'),
        'lin': (S / 'round2' / 'repo-new-lin', S / 'round2' / 'staging-lin')}


def files(arm):
    repo, staging = ARMS[arm]
    m = json.loads((repo / 'app' / 'src' / 'data' / 'photos.json').read_text(encoding='utf-8'))
    album = next(a for a in m['albums'] if a['id'] == 'pairs')
    out = {}
    for p in album['photos']:
        for size, info in p['sizes'].items():
            out[(p['id'], size)] = staging / 'pairs' / p['id'] / f'{size}.{info["hash"]}.avif'
        o = p['original']
        out[(p['id'], 'original')] = staging / 'pairs' / p['id'] / f'original.{o["hash"]}.{o.get("ext", "avif")}'
    return out


def has_exif(path):
    with Image.open(path) as im:
        return bool(im.info.get('exif'))


r1, off, lin = files('round1'), files('off'), files('lin')
same_px = diff_bytes = 0
for k, p in r1.items():
    if k[1] == 'original':
        continue
    a = np.asarray(Image.open(p).convert('RGB'))
    b = np.asarray(Image.open(off[k]).convert('RGB'))
    same = a.shape == b.shape and not np.any(a != b)
    same_px += same
    diff_bytes += p.read_bytes() != off[k].read_bytes()
    if not same:
        print('pixels differ', k)
print(f'off against round 1: {same_px} of 18 sizes the same pixels; {diff_bytes} of 18 differ in bytes')
for name, fs in (('round1', r1), ('off', off), ('lin', lin)):
    sizes = [k for k in fs if k[1] != 'original']
    print(name, 'sizes with Exif:', sum(has_exif(fs[k]) for k in sizes), 'of', len(sizes),
          '| downloads with Exif:', sum(has_exif(fs[k]) for k in fs if k[1] == 'original'), 'of 6',
          '| downloads equal to round 1:', sum(fs[k].read_bytes() == r1[k].read_bytes() for k in fs if k[1] == 'original'))
