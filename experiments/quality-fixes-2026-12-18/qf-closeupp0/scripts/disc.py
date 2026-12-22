"""qf-closeupp0 H: how fast a point's defocus disc grows, measured on night 11's survey, 1/25 s frames.

    python -I disc.py <survey capture> <out txt>

Isolated bright glints are found on the frame where each is sharpest (peak of a 1.5 px Gaussian-smoothed green plane,
8 x the local median at 60 px, no other as bright within 60 plane px). In frames d units away the same glint is a disc.
The disc is the connected region above half of its own plateau (the median of the 7 x 7 px round its centre), its
diameter that of a circle of the same area. The glint is followed by the scaling of the frame about its centre
(1.86e-5 a unit, the engine's figure on night 11) with a +-12 px search for the centroid. Native px = 2 plane px.
Null: the same measurement at points moved 80 px off the glints must find no disc.
"""
import json
import pathlib
import sys
import tempfile

import cv2
import numpy as np
from scipy import ndimage as ni

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ownscore as O  # noqa: E402
import rawpy  # noqa: E402
import subprocess  # noqa: E402


def green(d, name):
    with tempfile.TemporaryDirectory(dir=O.TMP) as t:
        subprocess.run([O.TOOL, 'restore', str(pathlib.Path(d) / (name + '.straw')), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            v = r.raw_image_visible.copy()
    a = v[20:20 + 6336, 32:32 + 9504].astype(np.float32) - 512
    return 0.5 * (a[0::2, 1::2] + a[1::2, 0::2])


def disc(img, x, y, r=90):
    x, y = int(round(x)), int(round(y))
    if x < r + 1 or y < r + 1 or x >= O.PW - r - 1 or y >= O.PH - r - 1:
        return None
    w = cv2.GaussianBlur(img[y - r:y + r + 1, x - r:x + r + 1], (0, 0), 1.0)
    bg = np.percentile(w, 20)
    p = np.median(w[r - 3:r + 4, r - 3:r + 4]) - bg
    if p < 25 or p < 1.0 * abs(bg):
        return None
    lab, n = ni.label(w - bg > 0.5 * p)
    k = lab[r, r]
    if k == 0:
        return None
    area = (lab == k).sum()
    ys, xs = np.nonzero(lab == k)
    if xs.min() == 0 or ys.min() == 0 or xs.max() == 2 * r or ys.max() == 2 * r:
        return None
    if area < 0.55 * (max(np.ptp(xs), np.ptp(ys)) + 1) ** 2:       # not round
        return None
    return 2 * np.sqrt(area / np.pi)


def main(d, out):
    ev = [json.loads(x) for x in open(pathlib.Path(d) / 'events.jsonl', encoding='utf-8')]
    ev = [e['data'] for e in ev if e['event'] == 'capture_buffered' and e['data']['exposure']['shutter'] == 65561]
    fr = {e['target']: e['response']['files'][0]['name'] for e in ev}
    pos = np.array(sorted(fr))
    pos = pos[(pos >= 56000)]
    img = {p: green(d, fr[p]) for p in pos}
    best = []
    for p in pos[4:-4:3]:
        s = cv2.GaussianBlur(img[p], (0, 0), 1.5)
        pk = (s == ni.maximum_filter(s, 121)) & (s > 300)
        for y, x in np.argwhere(pk):
            if 200 < x < O.PW - 200 and 200 < y < O.PH - 200 and s[y, x] > 8 * max(np.median(img[p][y - 60:y + 61, x - 60:x + 61]), 5):
                near = [cv2.GaussianBlur(img[q][y - 20:y + 21, x - 20:x + 21], (0, 0), 1.5).max() for q in (pos[np.searchsorted(pos, p) - 1], pos[np.searchsorted(pos, p) + 1])]
                if s[y, x] > max(near):
                    best.append((p, x, y))
    L = ['%d glints, sharpest frame between %d and %d; %d frames read' % (len(best), pos[0], pos[-1], len(pos))]
    print(L[0], flush=True)
    rows = {}
    for off in (0, 80):
        for p, x, y in best:
            for q in pos:
                D = q - p
                if abs(D) > 1500:
                    continue
                k = 1 + 1.86e-5 * D
                best_v = []
                for sg in ((1, -1) if D else (1,)):       # the sign is read from the picture, not assumed
                    kk = 1 + sg * 1.86e-5 * D
                    best_v.append(disc(img[q], O.PW / 2 + (x - O.PW / 2) * kk + off, O.PH / 2 + (y - O.PH / 2) * kk))
                v = [b for b in best_v if b]
                rows.setdefault((off, int(D)), []).append(np.mean(v) if v else np.nan)
    L.append('distance  glints read  median disc diameter, native px  [quartiles]   |  null: points 80 px away read')
    xs, ys = [], []
    for D in sorted({k[1] for k in rows}):
        a, b = np.array(rows[0, D]), np.array(rows[80, D])
        g = a[np.isfinite(a)]
        if len(g) >= 8:
            L.append('%+6d %5d of %3d   %6.1f  [%.1f, %.1f]   |  %d of %d' % (D, len(g), len(a), 2 * np.median(g), *(2 * np.percentile(g, [25, 75])), np.isfinite(b).sum(), len(b)))
            xs.append(abs(D)), ys.append(2 * np.median(g))
    xs, ys = np.array(xs), np.array(ys)
    q = (xs >= 180) & (xs <= 900)
    if q.sum() > 3:
        c = np.polyfit(xs[q], ys[q], 1)
        L.append('growth between 180 and 900 units: %.4f native px a unit, offset %.1f px' % tuple(c))
    print('\n'.join(L[1:]))
    pathlib.Path(out).write_text('\n'.join(L) + '\n', newline='\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
