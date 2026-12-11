"""Reviewer's independent re-measurement of the filled blue rows (not the lane's code).

    python -I rows_indep.py <map json> <out json> <folder>[@<frame>,<frame>...] ...

Per capture folder, frames are paired in order (1,2), (3,4) (disjoint). Each archived RAW is restored into
SCRATCH, decoded with rawpy (raw_image copied inside the context) and deleted at once.
Estimator (deliberately different from the lane's and the round's): D = A - k B per CFA plane (k = ratio of
medians), high-passed by subtracting a Gaussian of sigma 6 plane samples; level = Gaussian of (A + k B) / 2.
Row statistic: trimmed mean of D^2 / (1 + k^2) over the row (top 0.1 % of the plane clipped) divided by the
row's mean level. rel = row statistic / median of a 19-row window that is shifted inward at the edges (always 19
rows, so every row of the active area is classed). Filled when rel < 0.80. Controls: R, G1, G2.
"""
import json
import os
import pathlib
import subprocess
import sys

import numpy as np
import rawpy
from scipy import ndimage

SCRATCH = pathlib.Path('C:/strehl-scratch/impl/p6-review/raw')
ARCHIVE = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver' / 'strehl-raw-archive.exe'


def decode(folder, name):
    out = SCRATCH / (pathlib.Path(folder).name + '-' + name)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(ARCHIVE), 'restore', str(pathlib.Path(folder) / (name + '.straw')), '--output-dir', str(out)],
                   check=True, capture_output=True)
    arw = out / name
    try:
        with rawpy.imread(str(arw)) as raw:
            img = raw.raw_image.copy()
            s = raw.sizes
            area = (s.crop_left_margin, s.crop_top_margin, s.crop_width, s.crop_height)
            black = np.array(raw.black_level_per_channel, dtype=np.float32)
            pat = raw.raw_pattern.copy()
            iso = None
    finally:
        arw.unlink()
        out.rmdir()
    x0, y0, w, h = area
    a = img[y0:y0 + h, x0:x0 + w].astype(np.float32)
    planes = {}
    for name_, (dy, dx) in (('R', (0, 0)), ('G1', (0, 1)), ('G2', (1, 0)), ('B', (1, 1))):
        planes[name_] = a[dy::2, dx::2] - black[pat[dy, dx]]
    return planes, [int(v) for v in area]


def window_median(q, n=19):
    out = np.empty_like(q)
    L = len(q)
    for i in range(L):
        a = min(max(i - n // 2, 0), L - n)
        out[i] = np.median(q[a:a + n])
    return out


def row_stats(A, B):
    k = float(np.median(A) / max(np.median(B), 1e-6))
    d = A - k * B
    d = d - ndimage.gaussian_filter(d, 6, mode='nearest')
    m = ndimage.gaussian_filter(0.5 * (A + k * B), 6, mode='nearest')
    z = d * d / (1 + k * k)
    z = np.minimum(z, np.percentile(z[::5, ::5], 99.9))
    return z.sum(1, dtype=np.float64), m.sum(1, dtype=np.float64)


def main():
    map_path, out_path = sys.argv[1], sys.argv[2]
    fs = json.loads(pathlib.Path(map_path).read_text(encoding='utf-8'))['filled_sites']
    stored = set(fs['rows'])
    lo, hi = fs['measured_rows']
    res = {}
    for arg in sys.argv[3:]:
        folder, _, names = arg.partition('@')
        names = names.split(',') if names else sorted(p.name[:-6] for p in pathlib.Path(folder).glob('*.straw'))
        pairs = [(names[i], names[i + 1]) for i in range(0, len(names) - 1, 2)]
        S = None
        for a, b in pairs:
            A, area = decode(folder, a)
            Bf, area2 = decode(folder, b)
            assert area == area2
            st = {c: row_stats(A[c], Bf[c]) for c in A}
            S = st if S is None else {c: (S[c][0] + st[c][0], S[c][1] + st[c][1]) for c in S}
        y0 = area[1]
        rel = {c: (lambda q: q / window_median(q))(S[c][0] / S[c][1]) for c in S}
        level = float(S['B'][1].sum() / (S['B'][1].size * A['B'].shape[1] * len(pairs)))
        fb = np.where(rel['B'] < 0.80)[0]
        sensor = [int(y0 + 2 * r + 1) for r in fb]
        inside = [r for r in sensor if lo <= r <= hi]
        edge = [r for r in sensor if not lo <= r <= hi]
        stored_in = sorted(r for r in stored if lo <= r <= hi)
        plain = np.ones(len(rel['B']), bool)
        plain[fb] = False
        o = {'pairs': pairs, 'blue level DN': round(level, 1),
             'filled rows found (whole active area)': len(sensor),
             'inside the map measured range: found / stored / found-not-stored / stored-not-found': [
                 len(inside), len(stored_in), sorted(set(inside) - stored), sorted(set(stored_in) - set(inside))],
             'found outside the map measured range (edge rows)': edge,
             'rel filled p5/p50/p95': np.percentile(rel['B'][fb], [5, 50, 95]).round(3).tolist() if len(fb) else None,
             'rel other blue rows p1/p50/p99/min': np.percentile(rel['B'][plain], [1, 50, 99]).round(3).tolist() + [round(float(rel['B'][plain].min()), 3)],
             'controls rows under 0.93 (R, G1, G2)': [int((rel[c] < 0.93).sum()) for c in ('R', 'G1', 'G2')],
             'controls min rel (R, G1, G2)': [round(float(rel[c].min()), 3) for c in ('R', 'G1', 'G2')],
             'rel of every blue row in the edge bands (sensor row: rel)': {
                 int(y0 + 2 * r + 1): round(float(rel['B'][r]), 3) for r in range(len(rel['B']))
                 if not lo <= y0 + 2 * r + 1 <= hi}}
        print(arg, json.dumps({k: v for k, v in o.items() if 'edge bands' not in k}), flush=True)
        res[arg] = o
    pathlib.Path(out_path).write_text(json.dumps(res, indent=1), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
