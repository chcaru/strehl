"""Review of lane frame-blur: small bright points, measured and shown, on every group of the four beetle stacks.

  python rb_points.py <codec exe> <out dir>

A measure that shares nothing with the lane's or the earlier reviewer's (no spectrum, no tile grid, no sectors):

- Per group, the four members' first green site lattice (native lattice pixels, black subtracted). The points are found
  on the per-pixel median of the four (so the choice favours no member): local maxima of a 3 x 3 box mean, at least
  25 times the noise above the median of a ring of radius 5 to 7, no brighter neighbour within 6 px, no clipped site
  within 5 px in any member, at least 40 px from the edges; the 200 strongest (`points`).
- Per point and member: the ring's median subtracted, the second moments over the disc of radius 4 with negative values
  set to zero: sx2, sy2 (lattice px squared), and the centroid. `a = sy2 - sx2`.
- Per member: A = median over points of a. A smear of length L lattice px along y (a box) adds L^2 / 12 to sy2 and
  nothing to sx2, so E = A - min over the group's members of A estimates L^2 / 12; reported as L = sqrt(12 E), in
  photosites (2 x lattice px). Also the same for x (sx2 - sy2) and the members' centroid offsets (median over points).

Output: <out>/points.jsonl.gz, one row per member with A, E, L_y, L_x, n points, the centroid offset against member 1,
and per point sx2 / sy2 for the first 60 points.

Blind panels (`--panels`): the review's sample of groups (rb_panels.py's selection, seed 20261212), re-shuffled with
seed 7777 and lettered afresh; per panel, the 8 strongest points spread over the frame, an 11 x 11 lattice px cut at
8 x by pixel repetition (no resampling), one row per member (A to D top to bottom); each point column shown with one
display transform for the four members (linear over that point's peak in the median, clipped, sRGB curve). Key in
<out>/panels2/key2.json, not opened until the panels are graded.
"""
import gzip
import json
import pathlib
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rawpy

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_panels  # noqa: E402  (the sample and the RAW reader of the first panels)

TMP = pathlib.Path('C:/strehl-scratch/impl/review-blur/tmp')
R_IN, R_OUT = 4, (5, 7)
yy, xx = np.mgrid[-7:8, -7:8]
RR = np.hypot(yy, xx)
DISC = RR <= R_IN
RING = (RR >= R_OUT[0]) & (RR <= R_OUT[1])


def box3(a):
    p = np.pad(a, 1, mode='edge')
    return sum(p[1 + dy:1 + dy + a.shape[0], 1 + dx:1 + dx + a.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9


def find_points(med, clipmask, noise):
    s = box3(med)
    h, w = s.shape
    cand = []
    # local maxima of s in a 13 x 13 window (no brighter neighbour within 6 px)
    from scipy.ndimage import maximum_filter, binary_dilation
    mx = maximum_filter(s, size=13)
    near_clip = binary_dilation(clipmask, iterations=5)
    ys, xs = np.where((s == mx) & ~near_clip)
    keep = (ys >= 40) & (ys < h - 40) & (xs >= 40) & (xs < w - 40)
    for y, x in zip(ys[keep], xs[keep]):
        cut = med[y - 7:y + 8, x - 7:x + 8]
        bg = np.median(cut[RING])
        amp = med[y, x] - bg
        if amp >= 25 * noise:
            cand.append((amp, int(y), int(x)))
    cand.sort(reverse=True)
    return cand[:200]


def moments(img, y, x):
    cut = img[y - 7:y + 8, x - 7:x + 8].astype(np.float64)
    bg = np.median(cut[RING])
    v = np.where(DISC, np.maximum(cut - bg, 0.0), 0.0)
    t = v.sum()
    if t <= 0:
        return None
    cy = (v * yy).sum() / t
    cx = (v * xx).sum() / t
    sy2 = (v * (yy - cy) ** 2).sum() / t
    sx2 = (v * (xx - cx) ** 2).sum() / t
    return sx2, sy2, cy, cx


def group_work(args):
    codec, tag, folder, mem = args[:4]
    keep = len(args) > 4 and args[4]
    gs, top = [], None
    for m in mem:
        g, top = rb_panels.green(pathlib.Path(folder) / m['frame'], codec)
        gs.append(g)
    st = np.stack(gs)
    med = np.median(st, axis=0)
    clip = (st >= top).any(0)
    # noise: robust sigma of the difference of two members on the darkest quarter (temporal, like for like)
    d = (st[0] - st[1]) / np.sqrt(2)
    dark = med < np.percentile(med, 25)
    noise = 1.4826 * np.median(np.abs(d[dark] - np.median(d[dark])))
    pts = find_points(med, clip, noise)
    rows = []
    per = []
    for j, m in enumerate(mem):
        mo = [moments(st[j], y, x) for _, y, x in pts]
        per.append(mo)
    ok = [i for i in range(len(pts)) if all(per[j][i] is not None for j in range(len(mem)))]
    A = [float(np.median([per[j][i][1] - per[j][i][0] for i in ok])) if ok else None for j in range(len(mem))]
    off = [[float(np.median([per[j][i][2] - per[0][i][2] for i in ok])),
            float(np.median([per[j][i][3] - per[0][i][3] for i in ok]))] if ok else None for j in range(len(mem))]
    amin = min(a for a in A if a is not None) if ok else None
    amax = max(a for a in A if a is not None) if ok else None
    for j, m in enumerate(mem):
        E = None if A[j] is None else A[j] - amin
        Ex = None if A[j] is None else amax - A[j]
        rows.append(dict(tag=tag, stack=pathlib.Path(folder).name, ordinal=m['ordinal'], group=m['group'],
                         member=m['member'], frame=m['frame'], n_points=len(ok), noise=float(noise), A=A[j], E=E,
                         L_y=None if E is None else 2 * float(np.sqrt(12 * max(E, 0))),
                         L_x=None if Ex is None else 2 * float(np.sqrt(12 * max(Ex, 0))), offset_yx=off[j],
                         pts=[[round(per[j][i][0], 4), round(per[j][i][1], 4)] for i in ok[:60]]))
    return rows, ((pts, med, st) if keep else None)


def main():
    codec, out = sys.argv[1], pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    g = rb_panels.groups()
    jobs = [(codec, k[0], str(rb_panels.CAPS / rb_panels.STACKS[k[0]]), v) for k, v in sorted(g.items())]
    outp = out / 'points.jsonl.gz'
    with gzip.open(out / 'points.part', 'wt') as f, ProcessPoolExecutor(max_workers=8) as ex:
        for n, (rows, _) in enumerate(ex.map(group_work, jobs, chunksize=1)):
            for r in rows:
                f.write(json.dumps(r) + '\n')
            if (n + 1) % 10 == 0 or n + 1 == len(jobs):
                print('%d/%d groups' % (n + 1, len(jobs)), flush=True)
    (out / 'points.part').rename(outp)


def panels():
    from PIL import Image, ImageDraw
    codec, out = sys.argv[2], pathlib.Path(sys.argv[3])
    pd = out / 'panels2'
    pd.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(20261212)
    g = rb_panels.groups()
    pick = []
    n1 = sorted(k for k in g if k[0] == 'n1')
    pick += [(k, 'still') for k in rnd.sample(n1, 6)]
    for st in ('n2', 'n3', 'n4'):
        ks = sorted(k for k in g if k[0] == st)
        for s, n in (('deep', 3), ('mild', 3), ('none', 2)):
            cand = [k for k in ks if rb_panels.stratum(g[k]) == s]
            pick += [(k, s) for k in rnd.sample(cand, min(n, len(cand)))]
    r2 = random.Random(7777)
    r2.shuffle(pick)
    key = {}
    Z, H = 8, 5
    for i, (k, s) in enumerate(pick):
        name = 'Q%02d' % (i + 1)
        mem = g[k]
        _, (pts, med, st) = group_work((codec, k[0], str(rb_panels.CAPS / rb_panels.STACKS[k[0]]), mem, True))
        # 8 strong points spread over the frame: greedy, at least 300 px apart
        chosen = []
        for amp, y, x in pts:
            if all(abs(y - cy) + abs(x - cx) > 300 for cy, cx in chosen):
                chosen.append((y, x))
            if len(chosen) == 8:
                break
        order = list(range(4))
        r2.shuffle(order)
        S = (2 * H + 1) * Z
        img = np.full((4 * (S + 4), len(chosen) * (S + 4) + 20), 255, np.uint8)
        for c, (y, x) in enumerate(chosen):
            peak = float(med[y, x])
            for row, j in enumerate(order):
                cut = np.clip(st[j][y - H:y + H + 1, x - H:x + H + 1] / peak, 0, 1)
                cut = np.where(cut <= 0.0031308, 12.92 * cut, 1.055 * cut ** (1 / 2.4) - 0.055)
                t = np.kron((cut * 255 + 0.5).astype(np.uint8), np.ones((Z, Z), np.uint8))
                img[row * (S + 4):row * (S + 4) + S, 20 + c * (S + 4):20 + c * (S + 4) + S] = t
        im = Image.fromarray(img).convert('RGB')
        d = ImageDraw.Draw(im)
        for row, L in enumerate('ABCD'):
            d.text((5, row * (S + 4) + S // 2 - 5), L, fill=(0, 0, 0))
        im.save(pd / (name + '.png'))
        key[name] = dict(stack=k[0], ordinal=k[1], group=k[2], stratum=s,
                         letters={L: mem[order[j]]['member'] for j, L in enumerate('ABCD')},
                         points_lattice_yx=chosen, cut=2 * H + 1, zoom=Z)
        print(name, flush=True)
    (pd / 'key2.json').write_text(json.dumps(key, indent=1))


if __name__ == '__main__':
    import ctypes
    import os
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    if sys.argv[1] == '--panels':
        panels()
    else:
        main()
