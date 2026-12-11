"""Reviewer: does the camera's fill remove blue DETAIL, not only noise? A local measure, on raw member planes.

    python -I transfer.py <map json> <out json> <folder> <frame> [<frame> ...]

Per frame (rawpy, active area, black subtracted). Blue plane rows of residue 3 modulo 6 in sensor rows are
FILLED (in the map) or PLACEBO (not in the map); PLACEBO is also split at random into halves A and B, a null
that must read zero. In-focus tiles: 128 x 128 plane samples, top 30 % by G1's row-direction detail over level^2,
G1 level 2 % to 80 % of the 99.9th percentile (the lane's choice, so the tiles are the same kind).

1. power: the lane's statistic (row-direction first-difference power of blue against the blue rows next to it,
   filled against placebo); reproduced, plus the A-against-B null.
2. transfer (horizontal): d_B = first difference of blue along its plane row; d_G = the mean of G2's first
   differences on the G2 plane rows one above and one below (sensor rows 2 away, whose noise the fill does not
   share), aligned by sensor column. Transfer = sum d_B d_G / sum d_G^2, pooled over a class's rows in all
   tiles; reading = transfer(filled) / transfer(placebo) - 1. Noise in blue does not bias it (it is not in the
   denominator and is uncorrelated with d_G); real detail lost from the filled rows does.
3. transfer (vertical): v_B = B(r) - (B(r-1) + B(r+1)) / 2 against v_G the same on G2 at the same plane row
   (noise of G2 at the same sensor row IS shared with a filled site, so the flats give this one's bias).
Standard errors: bootstrap over tiles (200 draws).
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/p6/experiments/frontier-impl-2026-12-10/p6')
import filled_sites as FS  # noqa: E402  (decode only: restore into scratch, rawpy, delete)

FS.SCRATCH = pathlib.Path('C:/strehl-scratch/impl/p6-review/raw')
T = 128
RNG = np.random.default_rng(7)


def tile_sums(B, G2, tiles, rows_of):
    """Per tile, per class: [power stat list], horizontal num, den, vertical num, den."""
    out = []
    for (y0, x0) in tiles:
        rec = {}
        for cls, rows in rows_of.items():
            rs = [r for r in rows if y0 + 1 <= r < y0 + T - 1]
            if len(rs) < 2:
                rec[cls] = None
                continue
            hn = hd = vn = vd = 0.0
            pw = []
            for r in rs:
                b = B[r, x0:x0 + T + 1]
                db = np.diff(b)
                g = 0.5 * (G2[r - 1, x0:x0 + T + 1] + G2[r + 1, x0:x0 + T + 1])
                dg = np.diff(g)
                hn += float(db @ dg)
                hd += float(dg @ dg)
                vb = B[r, x0:x0 + T] - 0.5 * (B[r - 1, x0:x0 + T] + B[r + 1, x0:x0 + T])
                vg = G2[r, x0:x0 + T] - 0.5 * (G2[r - 1, x0:x0 + T] + G2[r + 1, x0:x0 + T])
                vn += float(vb @ vg)
                vd += float(vg @ vg)
                p = (np.diff(B[r - 1:r + 2, x0:x0 + T + 1], axis=1) ** 2).mean(1)
                if p[1] > 0:
                    pw.append(np.log(p[1] / (0.5 * (p[0] + p[2]))))
            rec[cls] = (np.mean(pw), hn, hd, vn, vd)
        out.append(rec)
    return out


def readings(recs, a, b):
    ok = [r for r in recs if r[a] is not None and r[b] is not None]
    if len(ok) < 8:
        return None

    def stat(sel):
        P = np.mean([r[a][0] - r[b][0] for r in sel])
        h = (sum(r[a][1] for r in sel) / sum(r[a][2] for r in sel)) / (sum(r[b][1] for r in sel) / sum(r[b][2] for r in sel))
        v = (sum(r[a][3] for r in sel) / sum(r[a][4] for r in sel)) / (sum(r[b][3] for r in sel) / sum(r[b][4] for r in sel))
        return np.array([np.expm1(P), h - 1, v - 1])
    main = stat(ok)
    boot = np.array([stat([ok[i] for i in RNG.integers(0, len(ok), len(ok))]) for _ in range(200)])
    se = boot.std(0)
    names = ('power (lane statistic)', 'horizontal detail transfer', 'vertical detail transfer')
    return {'tiles': len(ok), **{n: [round(float(m), 4), round(float(s), 4)] for n, m, s in zip(names, main, se)}}


def main():
    fs = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))['filled_sites']
    out_path, folder, names = sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4:]
    rows = set(fs['rows'])
    lo, hi = fs['measured_rows']
    res = {}
    for name in names:
        P, C, geom = FS.decode(folder, name)
        ay = geom['active_area'][1]
        B, G1, G2 = P['B'], P['G1'], P['G2']
        h, w = B.shape
        filled, placebo = [], []
        for r in range(2, h - 2):
            s = ay + 2 * r + 1
            if lo <= s <= hi and s % 6 == 3:
                (filled if s in rows else placebo).append(r)
        perm = RNG.permutation(len(placebo))
        half_a = sorted(placebo[i] for i in perm[: len(perm) // 2])
        half_b = sorted(placebo[i] for i in perm[len(perm) // 2:])
        top = np.percentile(G1[::5, ::5], 99.9)
        cand = []
        for y0 in range(0, h - T - 1, T):
            for x0 in range(0, w - T - 2, T):
                g = G1[y0:y0 + T, x0:x0 + T + 1]
                m = g.mean()
                if 0.02 * top < m < 0.8 * top:
                    cand.append(((np.diff(g, axis=1) ** 2).mean() / (m * m), y0, x0))
        cand.sort(reverse=True)
        tiles = [(y, x) for _, y, x in cand[:max(8, int(0.30 * len(cand)))]]
        recs = tile_sums(B, G2, tiles, {'filled': filled, 'placebo': placebo, 'A': half_a, 'B': half_b})
        o = {'in-focus tiles': len(tiles), 'blue level DN': round(float(np.mean([B[y:y + T, x:x + T].mean() for y, x in tiles])), 1),
             'filled against placebo [reading, se]': readings(recs, 'filled', 'placebo'),
             'NULL placebo half A against half B [reading, se]': readings(recs, 'A', 'B')}
        print(name, json.dumps(o), flush=True)
        res[name] = o
    pathlib.Path(out_path).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
