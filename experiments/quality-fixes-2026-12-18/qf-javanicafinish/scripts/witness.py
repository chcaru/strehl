"""The true colour of glints: what the 0.6 s shots hold at a place, against what a master shows there.

    python witness.py raw   <out json> <warp map> <coverage> <places json: [{x, y}, ...]>
    python witness.py hue   <raw json> <master.tiff> [<master.tiff> ...]

`raw` follows every place through all 54 highlight groups and the base groups of the same planes. In each frame it sums the
photosites of each colour within 5 px of the place, less the median of a ring 9 to 14 px out, over the four shots of the
group (between them the shots see every colour at every place). Kept: the plane whose 0.6 s green sum is greatest, its base
group's sums, how many sites are pinned (15,860 DN over black or more) in each exposure, and the same over all 54 planes.
`hue` turns the sums into linear sRGB (as-shot white balance and rawpy's camera matrix) and compares hue and saturation with
the same disc less the same ring of each master. Control: at places not pinned in the base, the base sums must give the
hue of the 0.6 s sums.
"""
import colorsys
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import trace as T  # noqa: E402

PIN = 15860
R0, R1, R2 = 5, 9, 14


def disc(shape, y0, x0, x, y):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    d = np.hypot(yy + y0 - y, xx + x0 - x)
    return d <= R0, (d >= R1) & (d <= R2)


def sums(a, x, y):
    n = R2 + 2
    x0, y0 = min(max(int(round(x)) - n, 0), T.SW - 2 * n), min(max(int(round(y)) - n, 0), T.SH - 2 * n)
    b = a[y0:y0 + 2 * n, x0:x0 + 2 * n]
    core, ring = disc(b.shape, y0, x0, x, y)
    cy, cx = np.mgrid[y0:y0 + 2 * n, x0:x0 + 2 * n] % 2
    col = cy + cx                                   # RGGB: 0 red, 1 green, 2 blue
    out = []
    for c in range(3):
        k = col == c
        v = b[core & k]
        out.append((float(v.sum() - v.size * np.median(b[ring & k])), int(v.size)))
    return out, int((b[core] >= PIN).sum()), int(b[core].max())


def hue(v):
    v = np.maximum(np.asarray(v, float), 0)
    h, s, _ = colorsys.rgb_to_hsv(*(v / max(v.max(), 1e-12)))
    return 360 * h, s


def turn(a, b):
    return (a - b + 180) % 360 - 180


def measure_raw(out, wmap, cover, places):
    w = T.placements(wmap)
    pts = [(p['x'], p['y']) for p in json.load(open(places))]
    g = T.groups(T.C)
    hl = [(o, f) for o, t, f in g if t != 'base']
    base = {o: f for o, t, f in g if t == 'base'}

    def one(j):
        o, names = j
        tot = [[np.zeros(3), np.zeros(3), 0, 0] for _ in pts]
        for n in names:
            a = T.raw(T.C, n)
            for t, p in zip(tot, pts):
                s, pin, top = sums(a, *T.to_sensor(p, w[o], cover))
                t[0] += [q[0] for q in s]
                t[1] += [q[1] for q in s]
                t[2] += pin
                t[3] = max(t[3], top)
        return [dict(rgb=(t[0] / t[1]).tolist(), pinned=t[2], top=t[3]) for t in tot]
    with ThreadPoolExecutor(6) as ex:
        A = list(ex.map(one, hl))
        B = list(ex.map(one, [(o, base[o]) for o, _ in hl]))
    res = []
    for i, p in enumerate(pts):
        k = int(np.argmax([a[i]['rgb'][1] for a in A]))
        res.append(dict(x=p[0], y=p[1], plane=hl[k][0], short=A[k][i], base=B[k][i],
                        base_pinned_any=sum(b[i]['pinned'] for b in B), base_top_any=max(b[i]['top'] for b in B)))
    json.dump(res, open(out, 'w', newline='\n'), indent=1)


def compare(rawjson, masters):
    import rawpy
    import subprocess
    import tempfile
    import tifffile
    with tempfile.TemporaryDirectory(dir=T.W / 'work') as t:
        subprocess.run([T.TOOL, 'restore', str(T.C / 'frame-000001.ARW.straw'), '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / 'frame-000001.ARW')) as r:
            wb, m = np.array(r.camera_whitebalance[:3]), r.rgb_xyz_matrix[:3].copy()
    wb = wb / wb[1]
    x = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    c = m @ x
    c = np.linalg.inv(c / c.sum(1, keepdims=True))
    M = [tifffile.memmap(f) for f in masters]
    rows = json.load(open(rawjson))
    print('white balance', np.round(wb, 3), '; columns: place, plane, pinned base sites, 0.6 s hue/sat, base raw hue/sat, then each master hue/sat (turn)')
    turns = [[] for _ in range(len(M) + 1)]
    for r in rows:
        s, b = hue(c @ (np.array(r['short']['rgb']) * wb)), hue(c @ (np.array(r['base']['rgb']) * wb))
        line = ['(%d, %d)' % (r['x'], r['y']), 'plane %d' % r['plane'], 'pinned %d' % r['base']['pinned'], 'short %.0f/%.2f' % s, 'base %.0f/%.2f' % b]
        t = [turn(b[0], s[0])]
        for a in M:
            x0, y0 = int(r['x']) - R2 - 2, int(r['y']) - R2 - 2
            q = np.array(a[max(y0, 0):y0 + 2 * R2 + 4, max(x0, 0):x0 + 2 * R2 + 4])
            core, ring = disc(q.shape[:2], max(y0, 0), max(x0, 0), r['x'], r['y'])
            h = hue(q[core].mean(0) - np.median(q[ring], 0))
            t.append(turn(h[0], s[0]))
            line.append('%.0f/%.2f (%+.0f)' % (*h, t[-1]))
        print('  '.join(line))
        if s[1] > .25:
            for i, v in enumerate(t):
                turns[i].append((r['base']['pinned'] > 0, abs(v)))
    for i, n in enumerate(['base raw'] + [str(m) for m in masters]):
        for pin in (False, True):
            v = [a for p, a in turns[i] if p == pin]
            if v:
                print('%s, %s in the base: hue turn from the 0.6 s shots, median %.1f degrees, largest %.0f, n %d (colours of saturation over 0.25)' % (
                    n, 'pinned' if pin else 'not pinned', np.median(v), max(v), len(v)))


if __name__ == '__main__':
    if sys.argv[1] == 'raw':
        measure_raw(sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5])
    else:
        compare(sys.argv[2], sys.argv[3:])
