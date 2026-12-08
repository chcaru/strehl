"""Glint centroids in the members of short (highlight) four-shot groups and in their partners.

  python glints.py <capture folder> <index.json> <scratch> <out.npz> <groups per tier> <workers> [scan.json]

For each sampled short group (evenly over the capture, per shutter): isolated glints are found in
member 1 (block luma, local maxima, nothing a quarter as bright within 12 px), each glint's colour
(red/green, blue/green aperture means in member 1) is measured, and an adaptive (Gaussian-matched)
centroid is read in every member over all photosites divided by the glint's own colour, so the
one-photosite steps of the pixel-shift mechanism, which change which colour samples a point, do
not move it. The same glints are read in the partner groups' member 1: the base group of the same
focus position taken before it, and for a ladder's shorter rung the longer rung's member 1 (the
fusion's `measure_shift` pairs). A measurement is kept only where no photosite of its window is
at the clip. Reads RAW archives with `strehl-raw-archive restore` into <scratch>, deletes each
ARW after loading. Writes nothing near the capture.

Saved per group: glint positions (member 1, px), centroids (members 1-4, partners) as offsets from
the seed, ok masks, peak and colour ratio, shutter, focus, member times.
"""
import importlib.util
import json
import multiprocessing as mp
import pathlib
import sys

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

ANALYSIS = pathlib.Path(__file__).resolve().parents[2] / 'improvement-opportunities-2026-12-05' / 'analysis'
sys.path.insert(0, str(ANALYSIS))
import raws  # noqa: E402

spec = importlib.util.spec_from_file_location('gt', ANALYSIS / 'glint-track.py')
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)
HALF, YY, XX, RING = gt.HALF, gt.YY, gt.XX, gt.RING
MAX_GLINTS = 4000


def load(src, name, scratch):
    arw = raws.restore(src / (name + '.straw'), scratch)
    d = raws.load(arw)
    arw.unlink()
    return d


def seeds_of(d):
    k = np.array([1, 2, 1], np.float32) / 4
    lum = ndimage.convolve1d(ndimage.convolve1d(d['cfa'], k, axis=0, mode='nearest'), k, axis=1, mode='nearest')
    sm = ndimage.gaussian_filter(lum, 1.0)
    ys, xs = np.nonzero((sm == ndimage.maximum_filter(sm, size=9)) & (sm > 60))
    H, W = lum.shape
    inside = (ys > 40) & (ys < H - 40) & (xs > 40) & (xs < W - 40)
    ys, xs = ys[inside], xs[inside]
    pk = sm[ys, xs]
    pts = np.stack([ys, xs], 1)
    iso = np.ones(len(ys), bool)
    for a, nbr in enumerate(cKDTree(pts).query_ball_point(pts, 12)):
        for b in nbr:
            if b != a and pk[b] > 0.25 * pk[a]:
                iso[a] = False
                break
    order = np.argsort(-pk[iso])[:MAX_GLINTS]
    return pts[iso][order], pk[iso][order]


def colours(d, iy, ix):
    letter = np.array([[d['colours'][d['pattern'][y, x]] for x in (0, 1)] for y in (0, 1)])
    return letter[(iy[:, None, None] + YY[None].astype(int)) % 2, (ix[:, None, None] + XX[None].astype(int)) % 2]


def patches(d, iy, ix):
    v = np.stack([d['cfa'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)])
    clip = np.stack([d['clip'][a - HALF:a + HALF + 1, b - HALF:b + HALF + 1] for a, b in zip(iy, ix)])
    return v, clip


def centroids(d, iy, ix, ratio_r, ratio_b):
    v, clip = patches(d, iy, ix)
    col = colours(d, iy, ix)
    g, r, b = col == 'G', col == 'R', col == 'B'
    bg = np.array([np.median(v[a][RING & g[a]]) for a in range(len(iy))], np.float32)
    v = v - bg[:, None, None]
    rr = np.isfinite(ratio_r)[:, None, None]
    rb = np.isfinite(ratio_b)[:, None, None]
    fr = np.where(np.isfinite(ratio_r), ratio_r, 1)[:, None, None]
    fb = np.where(np.isfinite(ratio_b), ratio_b, 1)[:, None, None]
    vn = np.where(r, v / fr, np.where(b, v / fb, v))
    w = g | (r & rr) | (b & rb)
    c, C, S, ok = gt.adaptive(vn, w, np.zeros(len(iy), np.float32), np.zeros(len(iy), np.float32))
    size = 0.5 * (C[:, 0] + C[:, 1])
    near = np.hypot(YY, XX)[None] < 8
    ok = ok & ~(clip & near).any((1, 2)) & (size > 0.4) & (size < 12)
    peak = (v * (np.hypot(YY, XX)[None] < 2.5)).max((1, 2))
    return c.astype(np.float64), ok, S, peak


def one(args):
    src, g, scratch, k = args
    scratch = pathlib.Path(scratch) / ('w%d' % k)
    d1 = load(src, g['members'][0], scratch)
    pts, pk = seeds_of(d1)
    iy, ix = pts[:, 0], pts[:, 1]
    col = colours(d1, iy, ix)
    v, _ = patches(d1, iy, ix)
    bg = np.array([np.median(v[a][RING & (col[a] == 'G')]) for a in range(len(iy))], np.float32)
    v = v - bg[:, None, None]
    ap = np.hypot(YY, XX)[None] < 6
    mean = {c: (v * ((col == c) & ap)).sum((1, 2)) / np.maximum(((col == c) & ap).sum((1, 2)), 1) for c in 'RGB'}
    with np.errstate(invalid='ignore', divide='ignore'):
        ratio_r = np.where(mean['G'] > 5, mean['R'] / mean['G'], np.nan)
        ratio_b = np.where(mean['G'] > 5, mean['B'] / mean['G'], np.nan)
    ratio_r = np.where(ratio_r > 0.08, ratio_r, np.nan)
    ratio_b = np.where(ratio_b > 0.08, ratio_b, np.nan)
    H, W = d1['cfa'].shape
    cen, ok, S, peak = [], [], [], []
    c, o, s, p = centroids(d1, iy, ix, ratio_r, ratio_b)
    cen.append(c); ok.append(o); S.append(s); peak.append(p)
    del d1
    for name in g['members'][1:]:
        d = load(src, name, scratch)
        c, o, s, p = centroids(d, iy, ix, ratio_r, ratio_b)
        cen.append(c); ok.append(o); S.append(s); peak.append(p)
        del d
    partners, pnames = [], []
    for label, names in (('base', g.get('base')), ('longer', g.get('longer'))):
        if not names:
            continue
        d = load(src, names[0], scratch)
        c, o, s, p = centroids(d, iy, ix, ratio_r, ratio_b)
        partners.append((c, o, s, p))
        pnames.append(label)
        del d
    out = {'iy': iy, 'ix': ix, 'pk': pk, 'ratio_r': ratio_r, 'ratio_b': ratio_b, 'H': H, 'W': W,
           'cen': np.array(cen), 'ok': np.array(ok), 'S': np.array(S), 'peak': np.array(peak),
           'pcen': np.array([q[0] for q in partners]) if partners else np.zeros((0, len(iy), 2)),
           'pok': np.array([q[1] for q in partners]) if partners else np.zeros((0, len(iy)), bool),
           'ppeak': np.array([q[3] for q in partners]) if partners else np.zeros((0, len(iy))),
           'partners': json.dumps(pnames), 'shutter': g['shutter_s'], 'focus': g['focus'] or -1,
           'ordinal': g['ordinal'], 'names': json.dumps(g['members'])}
    print(src.name, g['ordinal'], g['shutter_s'], 'glints', len(iy), 'ok per member', out['ok'].sum(1).tolist(),
          'partners', pnames, out['pok'].sum(1).tolist(), flush=True)
    return out


def main():
    src = pathlib.Path(sys.argv[1])
    groups = json.load(open(sys.argv[2]))
    scratch = pathlib.Path(sys.argv[3])
    out = pathlib.Path(sys.argv[4])
    per = int(sys.argv[5])
    workers = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    # a ladder's shorter rung pairs with the longer rung of the same focus taken just before it
    short = [g for g in groups if g['tier'] == 'short']
    shutters = sorted({round(g['shutter_s'], 6) for g in short}, reverse=True)
    last = {}
    for g in groups:
        if g['tier'] != 'short':
            continue
        s = round(g['shutter_s'], 6)
        if s != shutters[0]:
            prev = last.get((g['focus'], shutters[shutters.index(s) - 1]))
            g['longer'] = prev['members'] if prev else None
        last[(g['focus'], s)] = g
    # scan.py's glint counts: groups with at least 300 glints in member 1, evenly among them
    counts = {r['ordinal']: r['seeds'] for r in json.load(open(sys.argv[7]))} if len(sys.argv) > 7 else {}
    jobs = []
    for s in shutters:
        tier = [g for g in short if round(g['shutter_s'], 6) == s and g.get('base')
                and counts.get(g['ordinal'], 300) >= 300]
        pick = np.unique(np.linspace(0, len(tier) - 1, min(per, len(tier))).round().astype(int))
        jobs += [tier[i] for i in pick]
    args = [(src, g, scratch, i % workers) for i, g in enumerate(jobs)]
    with mp.Pool(workers) as pool:
        res = pool.map(one, args, chunksize=1)
    np.savez_compressed(out, n=len(res), **{'%03d_%s' % (j, k): v for j, r in enumerate(res) for k, v in r.items()})
    print('saved', out, len(res))


if __name__ == '__main__':
    main()
