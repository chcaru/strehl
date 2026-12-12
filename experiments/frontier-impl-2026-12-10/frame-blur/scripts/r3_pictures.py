"""Lane frame-blur, round 3: two pictures for the owner, native pixels, one display transform each, lettered.

  python r3_pictures.py <codec exe> <rows-slim.jsonl.gz> <out dir>

(1) raw-frames.png: A = one RAW frame of the still stack n1 (plane 16, member 1), B = the same plane and member of
    n3, the same place. The frame's full-resolution green (red and blue sites filled from their four green
    neighbours: the reviewer's `green_plane(full=True)`), no demosaic, no sharpening. Place by rule on A only: of
    the tiles in focus at that plane, the one with the most detail along y (sector y of band H); the 384 x 384
    square at its centre. B is cut at A's origin moved by B's integer shift (phase correlation of a 1024 px window).
    Display: linear over A's 99.5th percentile in the crop, clipped, the sRGB curve, the same for both.
(2) finished.png: C = n1's finished linear master, D = n3's, rendered under the desktop's default four-shot settings
    by this lane's build (engine crates equal to the installed candidate's). Place: round 1's rule place
    (results/crop-place.json, the subject tile with the most B2 detail along y in n1's master), the same 384 px
    square; D at its integer shift. Display: linear RGB over C's 99.9th-percentile luma in the crop, clipped, sRGB.
"""
import gzip
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

import fb_crops as fc
import r2_dir as rd
import frames  # noqa: E402  (imported by r2_dir's path setup)

C = 384
codec, slim, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
rows = [json.loads(l) for l in gzip.open(slim, 'rt') if '"n1"' in l or '"n3"' in l]
pick = {t: [r for r in rows if r['tag'] == t and r['ordinal'] == 16 and r['member'] == 1][0] for t in ('n1', 'n3')}


def panel(imgs, letters, path):
    gap = 6
    canvas = Image.new('RGB', (len(imgs) * C + (len(imgs) - 1) * gap, C), 'white')
    d = ImageDraw.Draw(canvas)
    for k, t in enumerate(imgs):
        canvas.paste(Image.fromarray(t), (k * (C + gap), 0))
        x = k * (C + gap) + 6
        d.rectangle([x - 2, 4, x + 12, 20], fill='black')
        d.text((x + 1, 6), letters[k], fill='white')
    canvas.save(path)


# (1) RAW frames
rd.TMP.mkdir(parents=True, exist_ok=True)
caps = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night3')
full = {}
for t, r in pick.items():
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory(dir=str(rd.TMP)) as td:
        subprocess.run([codec, 'restore', str(caps / r['stack'] / r['frame']), '--output-dir', td], check=True,
                       capture_output=True)
        arw = next(pathlib.Path(td).glob('*.ARW'))
        full[t] = frames.green_plane(arw, full=True)
        arw.unlink()
# the n1 frame's tiles in focus at plane 16 (best plane by n1's member-1 ring 2 within one plane), most y detail
n1first = {r['ordinal']: r for r in rows if r['tag'] == 'n1' and r['member'] == 1}
ords = sorted(n1first)
best = np.array(ords)[np.array([n1first[o]['ring2'] for o in ords]).argmax(0)]
sec = np.array(pick['n1']['sec'])
cand = np.where(np.abs(best - 16) <= 1)[0]
i = int(cand[np.argmax(sec[cand, 2])])
h, w = full['n1'].shape[0] // 2, full['n1'].shape[1] // 2
grid = [(y, x) for y in range(256, h - 512, 256) for x in range(256, w - 512, 256)]
ty, tx = grid[i]
cy, cx = 2 * ty + 256, 2 * tx + 256                      # centre of the 512 px full-resolution tile
oy, ox = cy - C // 2, cx - C // 2
ref = full['n1'][cy - 512:cy + 512, cx - 512:cx + 512]
dy, dx = fc.shift(ref, full['n3'][cy - 512:cy + 512, cx - 512:cx + 512])
a = full['n1'][oy:oy + C, ox:ox + C]
b = full['n3'][oy - dy:oy - dy + C, ox - dx:ox - dx + C]
scale = float(np.percentile(a, 99.5))
imgs = [(fc.srgb(np.clip(x, 0, None) / scale) * 255 + 0.5).astype(np.uint8) for x in (a, b)]
panel([np.stack([g] * 3, -1) for g in imgs], 'AB', out / 'raw-frames.png')
rec = dict(picture='raw-frames.png', A=dict(frame=pick['n1']['stack'] + '/' + pick['n1']['frame'], origin_yx=[oy, ox]),
           B=dict(frame=pick['n3']['stack'] + '/' + pick['n3']['frame'], origin_yx=[int(oy - dy), int(ox - dx)],
                  shift_yx=[int(dy), int(dx)]), size=C, scale_dn=scale,
           transform='full-resolution green (red, blue sites filled), linear / A p99.5, clipped, sRGB curve')
# (2) finished pictures
place = json.loads((pathlib.Path(__file__).resolve().parents[1] / 'results' / 'crop-place.json').read_text())
cy, cx = place['centre']
oy, ox = place['panels'][0]['origin_yx']
OUT = pathlib.Path('C:/strehl-scratch/impl/frame-blur/out')
m1 = tifffile.memmap(str(OUT / 'r3-n1' / 'master.tiff'))
m3 = tifffile.memmap(str(OUT / 'r3-n3' / 'master.tiff'))
dy, dx = fc.shift(np.asarray(m1[cy - 512:cy + 512, cx - 512:cx + 512, 1], np.float32),
                  np.asarray(m3[cy - 512:cy + 512, cx - 512:cx + 512, 1], np.float32))
c = np.asarray(m1[oy:oy + C, ox:ox + C, :], np.float32)
d = np.asarray(m3[oy - dy:oy - dy + C, ox - dx:ox - dx + C, :], np.float32)
sc = float(np.percentile(c @ np.array([0.2126, 0.7152, 0.0722], np.float32), 99.9))
panel([(fc.srgb(x / sc) * 255 + 0.5).astype(np.uint8) for x in (c, d)], 'CD', out / 'finished.png')
rec2 = dict(picture='finished.png', C=dict(master='n1 f1d03264...', origin_yx=[oy, ox]),
            D=dict(master='n3 3160f0d9...', origin_yx=[int(oy - dy), int(ox - dx)], shift_yx=[int(dy), int(dx)]),
            size=C, scale=sc, transform='linear RGB / C p99.9 luma, clipped, sRGB curve')
(out / 'pictures.json').write_text(json.dumps([rec, rec2], indent=1))
print(json.dumps([rec, rec2]))
