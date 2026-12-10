"""Census lane: look at single frames of a single-shot focus sweep (the new subject), half resolution.

  python sweepview.py <folder> frames=1,11,21,31,41 [reduce=6] [gain=auto] [name=sweep]
  python sweepview.py <folder> frames=... crop=x,y,size  (half-resolution pixel coordinates, native half-res)

Each frame: 2x2 photosite cells -> RGB (R, mean G, B) with the camera white balance, black removed; one linear
gain for the strip (auto: the 99.5th percentile of green of the middle frame -> 0.9), sRGB coding.
Orientation only: no colour matrix, no demosaic.
"""
import pathlib, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames
from stackview import srgb
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
folder = pathlib.Path(pos[0])
want = [int(v) for v in kv['frames'].split(',')]
imgs = []
for n in want:
    cfa, cl, colour, wb = frames.decode(folder, 'frame-%06d.ARW' % n, frames.SCR / 'tmp' / 'sweep')
    H, W = cfa.shape
    out = np.zeros((H // 2, W // 2, 3), np.float32); cnt = np.zeros(3)
    for yy in (0, 1):
        for xx in (0, 1):
            ch = 'RGB'.index(colour[yy, xx])
            out[..., ch] += cfa[yy::2, xx::2][:H // 2, :W // 2]; cnt[ch] += 1
    out /= cnt
    out *= (wb / wb[1])[None, None, :]
    imgs.append(out)
g = float(kv['gain']) if kv.get('gain', 'auto') != 'auto' else 0.9 / np.percentile(imgs[len(imgs) // 2][..., 1], 99.5)
tiles = []
if 'crop' in kv:
    x, y, s = (int(v) for v in kv['crop'].split(','))
    for im in imgs:
        tiles += [(srgb(im[y:y + s, x:x + s] * g) * 255 + 0.5).astype(np.uint8), np.full((s, 3, 3), 255, np.uint8)]
    tag = 'crop-x%d-y%d-s%d-halfres' % (x, y, s)
else:
    r = int(kv.get('reduce', 6))
    for im in imgs:
        h, w = (im.shape[0] // r) * r, (im.shape[1] // r) * r
        red = im[:h, :w].reshape(h // r, r, w // r, r, 3).mean(axis=(1, 3))
        tiles += [(srgb(red * g) * 255 + 0.5).astype(np.uint8), np.full((h // r, 3, 3), 255, np.uint8)]
    tag = 'overview-reduced%d' % (2 * r)
f = pathlib.Path('C:/strehl-scratch/frontier/shared/census') / ('%s-frames-%s-%s.png' % (kv.get('name', 'sweep'), '-'.join(str(n) for n in want), tag))
Image.fromarray(np.concatenate(tiles[:-1], axis=1)).save(f)
print('gain', g, f)
