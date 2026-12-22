"""qf-unionnoise: the sensor's own fixed pattern at long exposure against one frame's noise, from night 11's dark frames.

    python -B dark.py <out json> <shutter s> <frames> [<shutter s> <frames> ...]

Each frame less nothing but the camera's black. The spatial slow part is taken out per site by the mean of the eight nearest
sites of the same colour. The frames of one shutter are split into two halves by turn; per site and half the mean is taken.
Fixed pattern: the covariance of the two half means over sites (their noise is independent). Temporal: the variance over the
frames at a site, averaged over sites. Both of the same high-passed samples. Given over all sites, and without the sites whose
mean stands 3 DN or more over their ring (the hot ones), as a share of the sites. Control: the same with a pattern of 1 DN planted
in every frame alike must read 1 DN more in the square; the null is the covariance after moving one half by (6, 10) sites."""
import json
import pathlib
import subprocess
import sys
import tempfile

import cv2
import numpy as np
import rawpy

TOOL = r'C:\strehl-scratch\impl\qf-hotsites\bin\strehl-raw-archive.exe'
TMP = pathlib.Path(r'C:\strehl-scratch\impl\qf-unionnoise\tmp')
N11 = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\night11')
W, H, X0, Y0, BLACK = 9504, 6336, 32, 20, 512


def decode(folder, name):
    TMP.mkdir(exist_ok=True)
    src = folder / (name + '.straw')
    with tempfile.TemporaryDirectory(dir=TMP) as t:
        p = folder / name
        if src.exists():
            subprocess.run([TOOL, 'restore', str(src), '--output-dir', t], check=True, capture_output=True)
            p = pathlib.Path(t) / name
        with rawpy.imread(str(p)) as r:
            v = r.raw_image_visible.copy()
            assert (r.raw_pattern == np.array([[0, 1], [3, 2]])).all()
    return v[Y0:Y0 + H, X0:X0 + W].astype(np.float32) - BLACK


def files():
    out = []
    for part in ('D-early', 'D'):
        for d in sorted((N11 / part).iterdir()):
            last = None
            for line in open(d / 'events.jsonl', encoding='utf-8'):
                e = json.loads(line)
                x = e['data']
                if e['event'] == 'capture_intent':
                    last = x.get('camera_status', {}).get('properties', {}).get('ShutterSpeed', {}).get('value') or last
                if e['event'] == 'capture_buffered':
                    s = (x.get('exposure') or {}).get('shutter') or last
                    iso = (x.get('exposure') or {}).get('iso') or 100
                    out += [(d, f['name'], (s >> 16) / (s & 0xffff), iso) for f in x['response']['files']]
    return out


K = np.zeros((5, 5), np.float32)
K[::2, ::2] = 1 / 8
K[2, 2] = 0
res, F = {}, files()
for sh, n in zip(sys.argv[2::2], sys.argv[3::2]):
    pick = [f for f in F if abs(f[2] - float(sh)) < .01 * float(sh) and f[3] == 100][:int(n)]
    s, sq = [np.zeros((H, W), np.float64) for _ in range(2)], np.zeros((H, W), np.float64)
    for i, f in enumerate(pick):
        a = decode(f[0], f[1])
        a = a - cv2.filter2D(a, -1, K, borderType=cv2.BORDER_REFLECT_101)
        s[i % 2] += a
        sq += a * a
    m = len(pick) // 2 * 2
    if m != len(pick):
        raise SystemExit('give an even number')
    A, B = s[0] / (m / 2), s[1] / (m / 2)
    mean = (A + B) / 2
    tvar = (sq / m - mean ** 2) * m / (m - 1)
    e = np.s_[16:-16, 16:-16]
    hot = np.abs(mean) >= 3
    rec = {'frames': m, 'level, DN': None}
    P = np.random.default_rng(0).standard_normal(A.shape)
    for name, k in (('all sites', np.ones_like(hot)), ('without sites 3 DN and more off', ~hot)):
        a, b, t, p = A[e][k[e]], B[e][k[e]], tvar[e][k[e]], P[e][k[e]]
        moved = np.roll(B, (10, 6), (0, 1))[e][k[e]]
        c = lambda u, v: float((u * v).mean() - u.mean() * v.mean())
        rec[name] = {'share of sites, %': round(100 * float(k[e].mean()), 3), 'fixed, DN': round(max(c(a, b), 0) ** .5, 3),
                     'one frame temporal, DN': round(float(t.mean()) ** .5, 3), 'temporal, median site': round(float(np.median(t)) ** .5, 3),
                     'null, variance DN2': round(c(a, moved), 5), 'fixed variance DN2': round(c(a, b), 5),
                     'with 1 DN planted, variance DN2': round(c(a + p, b + p), 4)}
    rec['sites over, share in 1e-6'] = {str(t): round(1e6 * float((mean[e] >= t).mean()), 1) for t in (3, 5, 8, 20, 50)}
    res['%s s' % sh] = rec
    print(sh, json.dumps(rec, indent=1), flush=True)
json.dump(res, open(sys.argv[1], 'w', newline='\n'), indent=1)
