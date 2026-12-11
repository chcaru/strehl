"""P6 step 6, single plane: the filled-row pattern in one four-shot group's own RAW samples.

    python -I raw_rows.py <map json> <capture folder> <frame name> [<frame name> ...] [--plant S] [--json OUT]

A four-shot plane's blue at each scene point is one member's raw blue sample, so the pattern a single assembled
plane can carry is the pattern in each member's raw blue plane, rows interleaved. This reads each member's blue
plane (rawpy, active area, black subtracted) directly, where the geometry is exact: plane row r is sensor row
active_y + 2 r + 1.

Statistic (as row_pattern.py, in plane coordinates): d = B(x + 1, r) - B(x, r) along the plane row; P(r) = mean d^2
over a 128-sample tile's row; s(r) = log P(r) - log((P(r - 1) + P(r + 1)) / 2), against the blue rows next to it,
which are never filled. Per tile: mean s over its filled rows minus mean s over its PLACEBO rows (rows of the same
residue, sensor row 3 modulo 6, that the map does not list); the reading is exp(mean over tiles) - 1 with a standard
error from the tile scatter. In-focus tiles: the top 30 % by green's (G1 plane) row-direction fine-detail power over
its mean level squared, among tiles whose G1 level is between 2 % and 80 % of the frame's 99.9th percentile. Controls:
red read on the rows of the same 2 x 2 cells must give about zero; `--plant S` multiplies blue by 1 + S on the filled
rows first, which must read (1 + S)^2 - 1.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import filled_sites as FS  # noqa: E402

T = 128


def per_tile(plane, tiles, cls, which):
    out = []
    for (y0, x0) in tiles:
        t = plane[y0:y0 + T, x0:x0 + T + 1]
        p = (np.diff(t, axis=1) ** 2).mean(1)
        c = cls[y0:y0 + T]
        s = [np.log(p[r] / (0.5 * (p[r - 1] + p[r + 1])))
             for r in range(1, T - 1) if c[r] == which and c[r - 1] == 0 and c[r + 1] == 0 and p[r] > 0]
        out.append(np.mean(s) if len(s) >= 2 else None)
    return out


def paired(plane, tiles, cls):
    f, q = per_tile(plane, tiles, cls, 1), per_tile(plane, tiles, cls, 2)
    v = np.array([a - b for a, b in zip(f, q) if a is not None and b is not None])
    return {'tiles': int(len(v)), 'reading': round(float(np.expm1(v.mean())), 5),
            'standard error': round(float(v.std(ddof=1) / np.sqrt(len(v))), 5)}


def main():
    a = sys.argv[1:]

    def opt(flag, default, conv):
        if flag in a:
            i = a.index(flag)
            v = conv(a[i + 1])
            del a[i:i + 2]
            return v
        return default
    plant = opt('--plant', 0.0, float)
    out = opt('--json', None, str)
    fs = json.loads(pathlib.Path(a[0]).read_text(encoding='utf-8'))['filled_sites']
    folder, names = pathlib.Path(a[1]), a[2:]
    rows = set(fs['rows'])
    lo, hi = fs['measured_rows']
    res = {'capture': str(folder), 'plant': plant, 'members': {}}
    for name in names:
        P, C, geom = FS.decode(folder, name)
        ay = geom['active_area'][1]
        B, G, R = P['B'].copy(), P['G1'], P['R']
        h, w = B.shape
        sensor = ay + 2 * np.arange(h) + 1
        cls = np.zeros(h, int)
        for r in range(h):
            if lo <= sensor[r] <= hi and sensor[r] % 6 == 3:
                cls[r] = 1 if sensor[r] in rows else 2
        if plant:
            B[cls == 1] *= 1.0 + plant
        top = np.percentile(G[::5, ::5], 99.9)
        cand = []
        for y0 in range(0, h - T, T):
            for x0 in range(0, w - T - 1, T):
                g = G[y0:y0 + T, x0:x0 + T + 1]
                m = g.mean()
                if 0.02 * top < m < 0.8 * top:
                    cand.append(((np.diff(g, axis=1) ** 2).mean() / (m * m), y0, x0))
        cand.sort(reverse=True)
        tiles = [(y, x) for _, y, x in cand[:max(8, int(0.30 * len(cand)))]]
        o = {'tiles considered': len(cand), 'in-focus tiles': len(tiles), 'rows: filled, placebo': [int((cls == 1).sum()), int((cls == 2).sum())],
             'blue, filled against placebo': paired(B, tiles, cls), 'control: red, same rows': paired(R, tiles, cls),
             'blue level DN (in-focus tiles)': round(float(np.mean([B[y:y + T, x:x + T].mean() for y, x in tiles])), 1)}
        print(name, json.dumps(o), flush=True)
        res['members'][name] = o
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
