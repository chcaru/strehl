"""The capture as the referee of the merge: how much of the fine grain that single planes hold is still in a master.

    python -B referee.py <master folder or master.tiff> <warp map> <x,y> [x,y ...] [--also <master> ...] [--upright] [--half 24] [--planes a-b] [--out table.json] [--keep <folder>]

The first master's folder must hold result.four-shot-groups.json (names the RAW frames, read in place and never written) and result.depth.json (the cover scale). Places are
master px (--upright: px of the picture turned a quarter to the left). --also: other masters of the same stack and map, read at the same places.

THE MEASURE. For each place, one shot of every plane is decoded and brought to the master's grid; green only. Grain is contrast in a fine band: (Gaussian 0.8 px less Gaussian 3 px)
over the 3 px mean, on the calm px of the window (3 px mean under twice its median, and 4 px off anything brighter). A and B are neighbouring planes: separate exposures, so
cov(A, B) holds what they both saw and no noise. A, B = the pair with the largest cov.
    kept  = cov(master, A) / cov(B, A)                          how strong the common grain is in the master: 1 as in a single plane, 0 none, over 1 sharpened
    alike = cov(master, A) / sqrt(var(master) x cov(B, A))      how much of what the master shows in the band IS that grain: 1 all, 0 none; noise, made edges and spikes lower it
    copy  = alike of plane B itself. A copy of one plane reads kept 1 and alike = copy, never more: a merge that averages must read OVER copy
Read the two together. A good master: kept near 1 AND alike over copy. kept near 1 with alike under copy: a few spikes, noise or made edges carry the figure.

IT ANSWERS "cannot judge" in place of figures where
  - r(A,B) is under 0.5: more than half of what a plane shows in the band is noise; or
  - cov(A, B) is under 5 times the rms of A's cov with the planes 20 and more away: no pair stands out of chance; or
  - the pair is the first or last of the planes read: the sharp plane may lie outside them.

HOW IT CAN BE FOOLED, and which way
  - UPWARDS, kept: sharpening (1.24 to 1.28 for B + (B - blur 1 px)). Compare masters of like finish. alike does not reward it.
  - UPWARDS, both: planes that are ALL soft here. The least soft pair is then the measure, and a blurred master reads 1. It answers "how much of what the capture holds", never
    "is it sharp". grain % and the crop tell.
  - DOWNWARDS, both: grain of a second depth in the window, a slip of the master against the planes (0.5 px 0.95, 1 px 0.8), a wrong map.
  - NOT SEEN by kept: a step of 30 % (1.00 to 1.02), noise as strong as the grain (0.99 to 1.02). alike sees the noise (table), the step hardly: edges need edges.py and the eye.
  - Scale: the plane beside the pair 0.95, the mean of 8 planes 0.92, blur by 1 px 0.75, the mean of ALL planes 0.29 to 0.35. So 0.5 is much nearer to "everything averaged" than
    it sounds. All known inputs: referee-check.py, tables/referee-known-inputs.txt.
OTHER LIMITS: windows of 48 px and more (--half 24); at 32 px the moved control reached 0.3 at two places of twelve. Four-shot stacks, base exposure only; places in the short
exposures' range are not judged. CONTROLS, printed: the master moved by 9 px, and r of A with a plane 24 away. Both must be near 0.
"""
import argparse
import json
import pathlib
import re
import shutil
import struct
import subprocess
import tempfile
import time

import cv2
import numpy as np
import psutil
import rawpy
import tifffile
from scipy.ndimage import binary_dilation, gaussian_filter

PACK = 'C:/strehl-scratch/impl/qf-pitfloor/bin/strehl-raw-archive.exe'      # restores .ARW.straw
PAD = 12


def band(v):
    lo = gaussian_filter(v, 3)
    return (gaussian_filter(v, .8) - lo) / np.maximum(lo, 1e-6)


def cov(a, b, m):
    a, b = a[m], b[m]
    return float(((a - a.mean()) * (b - b.mean())).mean())


def calm(v, inner):
    lo = gaussian_filter(v, 3)
    return inner & ~binary_dilation(lo > 2 * np.median(lo[inner]), iterations=4)


def judge(planes, masters):
    """planes: {number: window}, masters: {name: window}; all (2 (half + PAD)) square, green, linear. The figures for one place."""
    ps = sorted(planes)
    H = planes[ps[0]].shape[0]
    inner = np.zeros((H, H), bool)
    inner[PAD:-PAD, PAD:-PAD] = True
    w = {i: band(planes[i].astype(np.float64)) for i in ps}
    A = max((i for i in ps if i + 1 in w), key=lambda i: cov(w[i], w[i + 1], calm(planes[i], inner)))
    m = calm(planes[A], inner)
    c = cov(w[A], w[A + 1], m)
    r = lambda i: cov(w[A], w[i], m) / np.sqrt(cov(w[A], w[A], m) * cov(w[i], w[i], m))      # noqa: E731
    far = min(ps, key=lambda i: abs(abs(i - A) - 24))
    u = {n: band(v.astype(np.float64)) for n, v in masters.items()}
    away = [cov(w[A], w[i], m) for i in ps if abs(i - A) >= 20]
    chance = float(np.sqrt(np.mean(np.square(away)))) if len(away) > 4 else 0.
    why = ('r(A,B) %.2f under 0.5' % r(A + 1) if r(A + 1) < .5 else 'the pair does not stand out of chance' if c < 5 * chance else 'the pair is at the end of the planes read' if A in (ps[0], ps[-2]) else None)
    alike = lambda v: round(cov(v, w[A], m) / np.sqrt(max(cov(v, v, m), 1e-30) * max(c, 1e-30)), 3)      # noqa: E731
    return dict(cannot_judge=why, over_chance=round(c / chance, 1) if chance else None, copy=alike(w[A + 1]), alike={n: alike(v) for n, v in u.items()}, planes=[A, A + 1], px=int(m.sum()), grain_percent=round(100 * max(c, 0) ** .5, 2), r_pair=round(r(A + 1), 2), far_plane=far, r_far=round(r(far), 2),
                kept={n: round(cov(v, w[A], m) / c, 3) for n, v in u.items()}, moved={n: round(cov(np.roll(v, 9, 1), w[A], m) / c, 3) for n, v in u.items()})


def main():
    a = argparse.ArgumentParser()
    a.add_argument('master', type=pathlib.Path), a.add_argument('map'), a.add_argument('places', nargs='+')
    a.add_argument('--also', nargs='*', default=[], type=pathlib.Path), a.add_argument('--upright', action='store_true'), a.add_argument('--half', type=int, default=24)
    a.add_argument('--planes'), a.add_argument('--out'), a.add_argument('--keep', type=pathlib.Path)
    a = a.parse_args()
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    cv2.setNumThreads(1)
    tiff = lambda p: p / 'master.tiff' if p.is_dir() else p      # noqa: E731
    d = tiff(a.master).parent
    num = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E731
    P = [[num(x) for x in re.findall(r'\b([0-9a-f]{16})\b', q)[:4]] for q in open(a.map) if re.match(r'\d+ placed', q)]
    G = json.load(open(d / 'result.four-shot-groups.json'))['groups']
    k = json.load(open(d / 'result.depth.json'))['cover']['k']
    assert len(P) == len(G), 'the map and the groups count different planes'
    M = {str(p): tifffile.memmap(tiff(p), mode='r') for p in [a.master, *a.also]}
    h, w = next(iter(M.values())).shape[:2]
    C, H = (w - 1) / 2 + 1j * (h - 1) / 2, a.half + PAD
    at = [tuple(map(int, q.split(','))) for q in a.places]
    xy = [(w - 1 - y, x) if a.upright else (x, y) for x, y in at]
    lo, hi = (0, len(P) - 1) if not a.planes else map(int, a.planes.split('-'))
    seen = [{} for _ in at]
    if a.keep:
        a.keep.mkdir(parents=True, exist_ok=True)
    for i in range(lo, hi + 1):
        keep = a.keep and a.keep / ('plane-%03d.npz' % i)
        if keep and keep.exists():
            z = np.load(keep)
            if z['xy'].tolist() == [list(q) for q in xy] and int(z['half']) == a.half:
                for q in range(len(at)):
                    seen[q][i] = z['w'][q]
                continue
        f = G[i]['member1']
        t = None
        if f.endswith('.straw'):
            t = tempfile.mkdtemp(dir=a.keep)
            subprocess.run([PACK, 'restore', f, '--output-dir', t], check=True, capture_output=True, creationflags=0x4000)
            f = str(next(pathlib.Path(t).iterdir()))
        with rawpy.imread(f) as r:
            v = r.raw_image_visible.copy()[20:20 + h, 32:32 + w].astype(np.float32) - 512
        if t:
            shutil.rmtree(t)
        z0, b = P[i][0] + 1j * P[i][1], P[i][2] + 1j * P[i][3]
        for q, (x, y) in enumerate(xy):
            Y, X = np.mgrid[y - H:y + H, x - H:x + H]
            z = 2 * (z0 * ((X + 1j * Y - C) * k / 2) + b) + C
            x0, y0 = int(z.real.min()) - 4, int(z.imag.min()) - 4
            c = v[y0:int(z.imag.max()) + 6, x0:int(z.real.max()) + 6]
            yy, xx = np.mgrid[y0:y0 + c.shape[0], x0:x0 + c.shape[1]]
            g = ((xx + yy) % 2 == 1).astype(np.float32)
            c = np.where(g > 0, c, cv2.filter2D(c * g, -1, np.array([[0, .25, 0], [.25, 0, .25], [0, .25, 0]], np.float32), borderType=cv2.BORDER_REFLECT_101))
            seen[q][i] = cv2.remap(c, (z.real - x0).astype(np.float32), (z.imag - y0).astype(np.float32), cv2.INTER_CUBIC)
        if keep:
            np.savez(keep, xy=np.array(xy), half=a.half, w=np.stack([s[i] for s in seen]))
        time.sleep(.2)
    res = {}
    names = ['master'] + ['also %d' % (j + 1) for j in range(len(a.also))]
    print('place        pair     px  grain %  r(A,B)  r(far)  over chance  copy   kept/alike, then the moved control: ' + ', '.join(names))
    for p, (x, y), s in zip(at, xy, seen):
        o = judge(s, {n: m[y - H:y + H, x - H:x + H, 1] for n, m in zip(names, M.values())})
        res['%d,%d' % p] = o
        fig = 'CANNOT JUDGE: ' + o['cannot_judge'] if o['cannot_judge'] else '  '.join('%.2f/%.2f' % (o['kept'][n], o['alike'][n]) for n in names) + '   |  ' + '  '.join('%.2f' % q for q in o['moved'].values())
        print('%5d,%5d  %3d,%3d  %5d  %5.2f    %5.2f   %5.2f   %8s   %5.2f   %s' % (*p, *o['planes'], o['px'], o['grain_percent'], o['r_pair'], o['r_far'], o['over_chance'], o['copy'], fig))
    if a.out:
        json.dump(dict(masters=[str(p) for p in M], map=a.map, half=a.half, places=res), open(a.out, 'w'), indent=1)


if __name__ == '__main__':
    main()
