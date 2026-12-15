"""Lane frame-blur, round 14: one native crop pair, still against smeared (night 5).

  python r14_crop.py <codec exe> <r14 abs json> <night5 folder> <out.png> <plane>

The plane is chosen by hand (stated in the record: the middle of S-on's forced-furnace half). Place, by rule on the
still frame only: A1's member 1 at that plane;
of the 400 x 400 windows of its first green lattice (native lattice pixels, one site per 2 x 2, black subtracted)
on a 200 px step, the one with the most detail along y (sum of squared differences between rows). The smeared
frame is S-on's member 1 at the same plane, its window moved by its integer shift against the reference
(r14_abs.py's phase correlation). One display transform for both: linear over the still crop's 99.9th
percentile, clipped, the sRGB curve. Left still, right smeared, a 16 px gap. Origins and shift printed.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
import rawpy
from PIL import Image

codec, absj, root, outp = sys.argv[1], json.load(open(sys.argv[2])), pathlib.Path(sys.argv[3]), sys.argv[4]
PLANE = int(sys.argv[5])
TMP = pathlib.Path('C:/strehl-scratch/impl/frame-blur/tmp')
TMP.mkdir(parents=True, exist_ok=True)


def green(path):
    with tempfile.TemporaryDirectory(dir=str(TMP)) as td:
        r = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as raw:
            img = raw.raw_image_visible.copy()
            pat = raw.raw_pattern.copy()
            desc = raw.color_desc.decode()
            black = float(np.mean(raw.black_level_per_channel))
        arw.unlink()
    for dy in range(2):
        for dx in range(2):
            if desc[pat[dy, dx]] == 'G':
                return img[dy::2, dx::2].astype(np.float64) - black


sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'reviews' / 'frame-blur'))
import rb_measure  # noqa: E402

plane = [p for p in absj['planes'] if p['plane'] == PLANE][0]
focus = plane['focus']


def member1(tag):
    folder = root / absj['stacks'][tag]
    ident = rb_measure.identity(folder)
    name = [k for k, v in ident.items() if v['focus'] == focus and v['member'] == 1 and v['tier'] == 'base'][0]
    return folder / name, name


a_path, a_name = member1('A1')
s_path, s_name = member1('S-on')
A, S = green(a_path), green(s_path)
row = [f for f in plane['frames'] if f['stack'] == 'S-on' and f['member'] == 1][0]
iy, ix = (int(round(v)) for v in row['shift_yx'])
h, w = A.shape
best = None
for y in range(200, h - 600, 200):
    for x in range(200, w - 600, 200):
        c = A[y:y + 400, x:x + 400]
        e = float((np.diff(c, axis=0) ** 2).sum())
        if best is None or e > best[0]:
            best = (e, y, x)
_, y0, x0 = best
a = A[y0:y0 + 400, x0:x0 + 400]
s = S[y0 + iy:y0 + iy + 400, x0 + ix:x0 + ix + 400]
top = np.percentile(a, 99.9)


def srgb(v):
    v = np.clip(v / top, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


pic = np.ones((400, 816)) * 0.0
pic[:, :400] = srgb(a)
pic[:, 416:] = srgb(s)
Image.fromarray((pic * 255 + 0.5).astype(np.uint8)).save(outp)
print(json.dumps(dict(plane=plane['plane'], focus=focus, still=str(a_path), smeared=str(s_path),
                      origin_still_yx=[y0, x0], shift_yx=[iy, ix], origin_smeared_yx=[y0 + iy, x0 + ix],
                      white_dn=float(top), still_Qa=None, smeared_Qa=row['Qa'],
                      smeared_L_photosites=row.get('L_photosites'), smeared_theta=row.get('point_theta'))))
