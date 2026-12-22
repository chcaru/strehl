"""qf-closeupp0: this lane's own estimate of what a warp map leaves between planes, from the RAWs, not from the engine.

    python -I ownscore.py <arm or capture dir> <frames.csv of placement.py> <out> [spans=1,2,4,8] [every=1] [bands=6]
                          [plant=<frame>:<dx>:<dy>]

For each pair (i, i + span) the two green planes (rawpy, LibRaw's visible area cut to the active area, copied inside the
context) are gathered into the reference frame through the map (cubic), the same way the fold reads them. Tiles of 256
plane px are used where both planes are in focus: the tile's fine energy (difference of Gaussians 1 and 3 px on the
square root of the signal) is at least half of its own best over all planes sampled, and well above the flat tiles'.
The left-over shift of a tile is the peak of the phase-normalised cross-correlation of the fine band, refined on a
Fourier-upsampled grid (skimage.registration.phase_cross_correlation, upsample 50). Nothing here is shared with the
engine: not its tiles, band, weights, solver nor its choice of what is in focus.

Controls: 'zero'  the same plane against itself through the map moved by (0.30, -0.20) px: must read (-0.30, 0.20);
          'flat'  tiles with the least energy: their readings must be useless (wide), which the energy gate keeps out;
          plant=  one frame moved in the map: its pairs must show it, the others not.
Reported by band of focus and span, for the in-focus and the ordinary map: median and 90th percentile of the left-over
shift, plane px, and the median vector (a common shift is misplacement; scatter is also noise and depth in the tile).
"""
import json
import pathlib
import subprocess
import sys
import tempfile

import cv2
import numpy as np
import rawpy
from skimage.registration import phase_cross_correlation

TOOL = r'C:\strehl-scratch\impl\qf-closeupp0\bin\strehl-raw-archive.exe'
TMP = r'C:\strehl-scratch\impl\qf-closeupp0\tmp'
PW, PH, T = 4752, 3168, 256


def planes_of(d):
    """Member 1 of each plane's last base group, in plane order."""
    last = {}
    for x in open(pathlib.Path(d) / 'events.jsonl', encoding='utf-8'):
        e = json.loads(x)
        if e['event'] == 'capture_buffered' and e['data'].get('tier', 'base') == 'base':
            f = min(e['data']['response']['files'], key=lambda f: f['member_index'])
            last[e['data']['ordinal']] = f['name']
    return [last[k] for k in sorted(last)]


def green(d, name):
    with tempfile.TemporaryDirectory(dir=TMP) as t:
        subprocess.run([TOOL, 'restore', str(pathlib.Path(d) / (name + '.straw')), '--output-dir', t], check=True,
                       capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / name)) as r:
            v = r.raw_image_visible.copy()
    a = v[20:20 + 6336, 32:32 + 9504].astype(np.float32) - 512
    g = 0.5 * (a[0::2, 1::2] + a[1::2, 0::2])
    s = np.sqrt(np.maximum(g, 0) + 8)
    return cv2.GaussianBlur(s, (0, 0), 1) - cv2.GaussianBlur(s, (0, 0), 3)


def gather(b, g, r, tx, ty, dx=0.0, dy=0.0):
    cx, cy = PW / 2, PH / 2
    M = np.array([[1 + g, -r, cx + tx + dx - (1 + g) * cx + r * cy], [r, 1 + g, cy + ty + dy - r * cx - (1 + g) * cy]])
    return cv2.warpAffine(b, M, (PW, PH), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)


def energy(b):
    return (b[:PH // T * T, :PW // T * T].reshape(PH // T, T, PW // T, T) ** 2).mean((1, 3))


WIN = np.hanning(T)[:, None] * np.hanning(T)[None]


def shift(a, b):
    s, *_ = phase_cross_correlation(a * WIN, b * WIN, upsample_factor=50, normalization=None)
    return -s[1], -s[0]


def main(d, frames, out, *opts):
    o = dict(x.split('=', 1) for x in opts)
    spans = [int(x) for x in o.get('spans', '1,2,4,8').split(',')]
    every, bands = int(o.get('every', 1)), int(o.get('bands', 6))
    plant = o['plant'].split(':') if 'plant' in o else None
    k = np.genfromtxt(frames, delimiter=',', names=True)
    names = planes_of(d)
    n = len(names)
    assert n == len(k), (n, len(k))
    maps = {'in-focus': [k[c].copy() for c in ('g', 'rot', 'tx', 'ty')],
            'ordinary': [k[c].copy() for c in ('ord_g', 'ord_rot', 'ord_tx', 'ord_ty')]}
    if plant:
        for m in maps.values():
            m[2][int(plant[0])] += float(plant[1])
            m[3][int(plant[0])] += float(plant[2])
    keep, E = {}, np.zeros((n, PH // T, PW // T))
    rows = []
    ctl, flat = [], []
    # one pass for the energies (in the reference frame), one for the shifts, holding only the longest span's planes
    for q in range(n):
        b = green(d, names[q])
        m = maps['in-focus']
        E[q] = energy(gather(b, *(v[q] for v in m)))
        np.save(pathlib.Path(TMP) / ('own-%03d.npy' % q), b.astype(np.float16))
    best = E.max(0)
    floor = 6 * np.percentile(best, 5)
    ok = (E >= 0.5 * best) & (best > floor)
    for i in range(0, n, every):
        for mname, m in maps.items():
            cache = {}

            def g_(q):
                if q not in cache:
                    b = keep.get(q)
                    if b is None:
                        b = keep[q] = np.load(pathlib.Path(TMP) / ('own-%03d.npy' % q)).astype(np.float32)
                    cache[q] = gather(b, *(v[q] for v in m))
                return cache[q]
            for s in spans:
                j = i + s
                if j >= n:
                    continue
                both = np.argwhere(ok[i] & ok[j])
                for ty, tx in both:
                    sl = np.s_[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T]
                    dx, dy = shift(g_(i)[sl], g_(j)[sl])
                    rows.append((mname == 'ordinary', i, j, tx, ty, dx, dy))
                if mname == 'in-focus' and s == spans[0] and i % (4 * every) == 0:
                    for ty, tx in both[:6]:
                        sl = np.s_[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T]
                        ctl.append(shift(g_(i)[sl], gather(keep[i], *(v[i] for v in m), 0.30, -0.20)[sl]))
                    for ty, tx in np.argwhere(best <= np.percentile(best, 5))[:3]:
                        sl = np.s_[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T]
                        flat.append(shift(g_(i)[sl], g_(j)[sl]))
        for q in [q for q in keep if q <= i]:
            del keep[q]
    for q in range(n):
        (pathlib.Path(TMP) / ('own-%03d.npy' % q)).unlink()
    R = np.array(rows, float)
    L = []

    def say(s):
        L.append(s)
        print(s, flush=True)
    say('own estimate, %s: %d frames, tiles %d px, %d readings' % (pathlib.Path(d).name, n, T, len(R)))
    c = np.array(ctl)
    say('control, a plane against itself moved by (0.30, -0.20), so (-0.30, 0.20) is due: read (%.3f, %.3f), spread %.3f over %d tiles'
        % (*np.median(c, 0), np.abs(c - np.median(c, 0)).max(), len(c)))
    f = np.hypot(*np.array(flat).T)
    say('control, flat tiles: left-over shift median %.2f, 90th percentile %.2f px over %d (must be useless)'
        % (np.median(f), np.percentile(f, 90), len(f)))
    pos = k['focus']
    edge = np.linspace(pos.min(), pos.max(), bands + 1)
    mid = 0.5 * (pos[R[:, 1].astype(int)] + pos[R[:, 2].astype(int)])
    mag = np.hypot(R[:, 5], R[:, 6])
    span = R[:, 2] - R[:, 1]
    say('left-over shift, plane px, median / 90th percentile (tiles) by span ' + ', '.join(str(s) for s in spans))
    for b in range(bands):
        for w, mname in enumerate(('in-focus', 'ordinary')):
            cells = []
            for s in spans:
                q = (R[:, 0] == w) & (span == s) & (mid >= edge[b]) & (mid <= edge[b + 1])
                cells.append('%.2f / %.2f (%d)' % (np.median(mag[q]), np.percentile(mag[q], 90), q.sum()) if q.sum() > 4 else 'too few')
            say('  %.0f-%.0f %-8s  %s' % (edge[b], edge[b + 1], mname, '   '.join(cells)))
    if plant:
        p = int(plant[0])
        for i, j in ((p - 1, p), (p, p + 1), (p + 1, p + 2)):
            q = (R[:, 0] == 0) & (R[:, 1] == i) & (R[:, 2] == j)
            say('  plant on frame %d: pair %d-%d median (%.2f, %.2f), %d tiles' % (p, i, j, *np.median(R[q][:, 5:7], 0), q.sum()))
    pathlib.Path(out + '.txt').write_text('\n'.join(L) + '\n', encoding='utf-8', newline='\n')
    np.savetxt(out + '-pairs.csv', R, delimiter=',', comments='', header='ordinary,i,j,tx,ty,dx,dy',
               fmt=['%d'] * 5 + ['%.3f'] * 2)


if __name__ == '__main__':
    main(*sys.argv[1:])
