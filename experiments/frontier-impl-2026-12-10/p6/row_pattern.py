"""P6 step 6: is the filled-row pattern in a picture? Blue's row-direction fine-detail power, folded by the map.

    python -I row_pattern.py <map json> <image.tiff> [--origin Y] [--scale K] [--plant S] [--json OUT]

Geometry. `image.tiff` is a linear master (H x W x 3) whose row y lies on active-area row
a(y) = Y + H/2 + (y - H/2) K of the reference frame. K = 1 for a crop or a single plane; the default coverage mode
("scale") shrinks the field by K about the centre and upsamples, so rows land between source rows: only rows within
a quarter row of a source row are used. Up to the other planes' sub-photosite placement.

Which rows. Every filled sensor row is a row of residue 3 modulo 6. In a four-shot plane a scene point takes its
blue from one member, so a filled row R reaches the assembled plane as two adjacent rows, R and R + 1 or R - 1 and
R, depending on which member supplies the even rows; both readings are given, and "R only".

Statistic. d = B(x + 1, y) - B(x, y) along the row; P(y) = mean of d^2 over a 256-px tile's row. For each used row y,
r(y) = log P(y) - log((P(y - 3) + P(y + 3)) / 2): against the rows three away, which are never filled (residues 0
and 1 or 5 modulo 6) and carry nearly the same picture. r is biased low by the log, alike for every class, so the
reading compares the FILLED rows with the PLACEBO rows, the rows of residue 3 modulo 6 the map does not list (the
same lattice phase, plain values), in the same tile: per tile, mean r over its filled rows minus mean r over its
placebo rows; the reading is exp(mean over tiles) - 1 with a standard error from the tile scatter. In-focus tiles:
the top 30 % by green's row-direction fine-detail power over its mean level squared, among tiles whose green level
is between 2 % and 80 % of the image's 99.9th percentile.

Controls: green read the same way must give about zero; `--plant S` multiplies blue by 1 + S on the filled rows of
the "R and R + 1" reading first, which must then read (1 + S)^2 - 1 there.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile

T = 256


def classes(rows_set, measured, origin, h, pair, scale):
    """Per image row: 1 filled class, 2 placebo class, 0 other used row, -1 not used. Rows are sensor rows."""
    lo, hi = measured
    a = origin + h / 2.0 + (np.arange(h) - h / 2.0) * scale
    near = np.rint(a).astype(int)
    out = np.full(h, -1)
    used = np.abs(a - near) <= 0.25
    out[used] = 0
    for i in np.where(used)[0]:
        r = near[i]
        for base in ((r, r - pair) if pair else (r,)):
            if lo <= base <= hi and base % 6 == 3:
                out[i] = 1 if base in rows_set else 2
    return out


def per_tile(chan, tiles, cls, which):
    """Per tile: mean of r(y) over the class's rows (None when under 4 rows)."""
    out = []
    for (y0, x0) in tiles:
        t = chan[y0:y0 + T, x0:x0 + T + 1]
        p = (np.diff(t, axis=1) ** 2).mean(1)
        c = cls[y0:y0 + T]
        r = []
        for y in range(3, T - 3):
            if c[y] == which and c[y - 3] == 0 and c[y + 3] == 0:
                ref = 0.5 * (p[y - 3] + p[y + 3])
                if p[y] > 0 and ref > 0:
                    r.append(np.log(p[y] / ref))
        out.append(np.mean(r) if len(r) >= 4 else None)
    return out


def summary(v):
    v = np.array(v)
    return {'tiles': int(len(v)), 'reading': round(float(np.expm1(v.mean())), 5),
            'standard error': round(float(v.std(ddof=1) / np.sqrt(len(v))), 5)}


def paired(chan, tiles, cls):
    """Filled rows against the placebo rows of the same tiles: exp(mean over tiles of the difference) - 1."""
    f, q = per_tile(chan, tiles, cls, 1), per_tile(chan, tiles, cls, 2)
    both = [(a, b) for a, b in zip(f, q) if a is not None and b is not None]
    return {'filled against placebo': summary([a - b for a, b in both]),
            'filled alone (biased low by the log)': summary([a for a, _ in both]),
            'placebo alone (biased low by the log)': summary([b for _, b in both])}


def main():
    a = sys.argv[1:]

    def opt(flag, default, conv):
        if flag in a:
            i = a.index(flag)
            v = conv(a[i + 1])
            del a[i:i + 2]
            return v
        return default
    origin = opt('--origin', 0.0, float)
    scale = opt('--scale', 1.0, float)
    plant = opt('--plant', 0.0, float)
    out = opt('--json', None, str)
    map_path, img_path = a[0], a[1]
    fs = json.loads(pathlib.Path(map_path).read_text(encoding='utf-8'))['filled_sites']
    ay = fs['active_area'][1]
    rows_set = set(fs['rows'])
    measured = tuple(fs['measured_rows'])
    img = tifffile.imread(img_path).astype(np.float32)
    h, w, _ = img.shape
    # image row -> active row (origin, scale) -> sensor row (+ ay)
    sensor_origin = origin + ay
    G, B = img[:, :, 1], img[:, :, 2].copy()
    if plant:
        sel = classes(rows_set, measured, sensor_origin, h, 1, scale) == 1
        B[sel] *= 1.0 + plant
    top = np.percentile(G[::7, ::7], 99.9)
    cand = []
    for y0 in range(0, h - T, T):
        for x0 in range(0, w - T - 1, T):
            g = G[y0:y0 + T, x0:x0 + T + 1]
            m = g.mean()
            if not (0.02 * top < m < 0.8 * top):
                continue
            cand.append(((np.diff(g, axis=1) ** 2).mean() / (m * m), y0, x0))
    cand.sort(reverse=True)
    tiles = [(y, x) for _, y, x in cand[:max(8, int(0.30 * len(cand)))]]
    res = {'image': img_path, 'plant': plant, 'scale': scale, 'origin (active rows)': origin, 'shape': [h, w],
           'tiles considered': len(cand), 'in-focus tiles': len(tiles)}
    for name, pair in (('R and R + 1', 1), ('R - 1 and R', -1), ('R only', 0)):
        cls = classes(rows_set, measured, sensor_origin, h, pair, scale)
        res[name] = {'rows: filled, placebo, other used': [int((cls == 1).sum()), int((cls == 2).sum()), int((cls == 0).sum())],
                     'blue': paired(B, tiles, cls), 'control: green': paired(G, tiles, cls)}
    print(json.dumps(res, indent=1))
    if out:
        pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
