"""Do the glints fill the lens's aperture? Flux of the same glints, and of the lit body, at three apertures.

  python aperture-flux.py <sweeps folder> <series.jsonl> <scratch> <out.json> <ref label:f:seconds> <label:f:seconds> ...

The sweeps were exposed to compensate: f/5.6 at 1/30 s, f/8 at 1/15 s, f/11 at 1/8 s. A surface that
scatters light into the whole aperture (the matte body) then reads the same number at each. A glint
is a mirror reflection of the lamp: its light leaves in a narrow cone set by the lamp's angular
size and the facet's curvature. If that cone is narrower than the aperture, closing the iris does not
dim the glint until the iris reaches the cone, and the compensating exposure makes it brighter:
by 2.0 per stop for a cone well inside the aperture, by 1.0 for a glint that fills it.

Glint flux: the sum over a 6 px radius aperture on the green photosites, background removed, at the
track's brightest sampled focus position (glints.npz 'ap', colour 1). Tracks are matched by position.
Body: at 1/30 s the lit body reads a fraction of one count per photosite, so it is measured on
means of 128 x 128 blocks of green photosites (values above 24 counts, the glints, left out) on the
frame nearest the middle of each sweep. Each frame's zero is the mean of its darkest tenth of blocks
(the ground). Blocks are chosen on the sum of the two frames compared (a choice on one frame alone
regresses toward the mean and read 0.5 for identical exposures in the first version of this script):
the brightest half of the blocks that are not ground. Frames are not registered; the walk between
sweeps is under 3 px against 256 px blocks.

Control: the two wide-open sweeps (same aperture and time, five minutes apart) must read 1.0 for both.
"""
import json
import pathlib
import sys

import numpy as np
from scipy.spatial import cKDTree

import raws

root, series, scratch, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3]), sys.argv[4]
arms = [a.split(':') for a in sys.argv[5:]]
folders = {}
for line in open(series):
    r = json.loads(line)
    if 'folder' in r:
        folders[r['label']] = pathlib.Path(r['folder'])


def glints(label):
    d = np.load(root / label / 'glints.npz')
    ap = d['ap'][:, :, 1].astype(float)
    okc = d['okc'][:, :, 1]
    flux = np.nanmax(np.where(okc, ap, np.nan), 1)
    return d['seed'].astype(float), flux


def body(label):
    meta = json.loads((root / label / 'meta.json').read_text())
    mid = meta['frames'][len(meta['frames']) // 2]
    arw = raws.restore(folders[label] / (mid['name'] + '.straw'), scratch)
    d = raws.load(arw)
    arw.unlink()
    letter = np.array([[d['colours'][d['pattern'][y, x]] for x in (0, 1)] for y in (0, 1)])
    gy, gx = np.argwhere(letter == 'G')[0]
    g = d['cfa'][gy::2, gx::2].astype(np.float32)
    B = 128
    h, w = (g.shape[0] // B) * B, (g.shape[1] // B) * B
    blk = g[:h, :w].reshape(h // B, B, w // B, B).transpose(0, 2, 1, 3).reshape(h // B, w // B, B * B)
    keep = blk < 24
    return (blk * keep).sum(2) / np.maximum(keep.sum(2), 1), mid['focus']


def body_ratio(ga, gb):
    """Ratio of body light gb / ga on blocks chosen from their sum."""
    tot = ga + gb
    ground = tot <= np.percentile(tot, 10)
    za, zb = ga - ga[ground].mean(), gb - gb[ground].mean()
    lit = tot > np.percentile(tot, 55)
    return float(zb[lit].sum() / za[lit].sum()), float(za[lit].mean()), float(zb[lit].mean())


def med(v):
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    m = float(np.median(v))
    return {'n': int(len(v)), 'median': round(m, 3),
            'se': round(float(1.2533 * 1.4826 * np.median(np.abs(v - m)) / np.sqrt(len(v))), 3),
            'q25': round(float(np.percentile(v, 25)), 3), 'q75': round(float(np.percentile(v, 75)), 3)}


ref = arms[0]
ps, fs = glints(ref[0])
gref, focus_ref = body(ref[0])
res = {'reference': ref[0], 'arms': {}}
for label, fnum, secs in arms[1:]:
    p, f = glints(label)
    tree = cKDTree(p)
    dist, idx = tree.query(ps, distance_upper_bound=12)
    hit = np.isfinite(dist)
    shift = np.median(p[idx[hit]] - ps[hit], 0)
    dist, idx = tree.query(ps + shift, distance_upper_bound=3)
    hit = np.isfinite(dist) & (fs > 20)
    ratio = f[idx[hit]] / fs[hit]
    g, focus = body(label)
    br = body_ratio(gref, g)
    stops = 2 * np.log2(float(fnum) / float(ref[1]))
    time_ratio = float(eval(secs)) / float(eval(ref[2]))
    bright = fs[hit] > np.nanpercentile(fs[hit], 66)
    res['arms'][label] = {
        'f_number': float(fnum), 'stops_closed': round(float(stops), 2), 'exposure_time_ratio': round(time_ratio, 3),
        'matched_glints': int(hit.sum()),
        'glint_flux_ratio': med(ratio), 'glint_flux_ratio_brightest_third': med(ratio[bright]),
        'glint_light_ratio_per_second': round(float(np.nanmedian(ratio)) / time_ratio, 3),
        'body_ratio': round(br[0], 3), 'body_mean_counts': [round(br[1], 3), round(br[2], 3)],
        'body_light_ratio_per_second': round(br[0] / time_ratio, 3),
        'expected_if_filled': round(float(2 ** -stops) * time_ratio, 3), 'frame_focus': [focus_ref, focus]}
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))
