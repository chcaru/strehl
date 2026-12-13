"""Review of lane frame-blur: is the direction's drift across the frame (rb_controls.py item 4) the scene's, not the
motion's? For the same six deep members, every tile's reference spectrum (the other three members' mean, green planes)
is multiplied by the transfer of a box smear of 3 photosites at exactly 93 degrees and fitted per tile as the real
members are. A uniform translation planted this way has no drift; whatever drift the fit reports is the estimator's,
driven by the tile's content.

  python rb_tilt_plant.py <measure dir> <members-review.json>
"""
import gzip
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import rb_analyse as A  # noqa: E402

mdir = pathlib.Path(sys.argv[1])
res = json.load(open(sys.argv[2]))['members']
rows = []
for t in A.STACKS:
    rows += [json.loads(l) for l in gzip.open(mdir / ('rows-%s.jsonl.gz' % t), 'rt')]
groups = A.fb_detect.groups_of(rows)
used = {}
for k, mem in groups.items():
    if len(mem) == 4:
        used[(mem[0]['tag'], mem[0]['ordinal'])] = mem
u = np.radians(93.0)
K2 = np.sinc((A.FX * np.cos(u) + A.FY * np.sin(u)) * 1.5) ** 2
for r in res:
    if not (r['tag'] != 'n1' and r['Qg'] < 0.85 and r['s'] < 0.85):
        continue
    mem = used[(r['tag'], r['ordinal'])]
    if r['frame'] not in [m['frame'] for m in mem]:
        continue
    sp = [A.load_npz(mdir, m['stack'], m['frame']) for m in mem]
    i = [m['frame'] for m in mem].index(r['frame'])
    oth = [j for j in range(4) if j != i]
    G = np.median(np.stack([sum(s[c]['norm'][:, A.SEL].sum(1) for c in ('G1', 'G2')) for s in sp]), 0)
    clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in A.COL]), 0) for s in sp]), 0)
    G = np.where(clip > 0, -np.inf, G)
    ok = np.where(G >= np.percentile(G[np.isfinite(G)], 70))[0]
    d = np.load(mdir / 'spec' / mem[0]['stack'] / (mem[0]['frame'] + '.npz'))
    ny, nx = d['G1_grid']
    v = []
    for t in ok:
        so = np.mean([sp[j]['G1']['norm'][t] + sp[j]['G2']['norm'][t] for j in oth], 0)
        th, _, _ = A.direction(so * K2, so)
        v.append((t // nx, t % nx, th))
    v = np.array(v)
    X = np.c_[np.ones(len(v)), (v[:, 1] - nx / 2) / nx, (v[:, 0] - ny / 2) / ny]
    c, *_ = np.linalg.lstsq(X, v[:, 2], rcond=None)
    print('%s plane %2d member %d: planted 93.0, fitted median %.1f, slope width %+.1f, height %+.1f deg, sd %.1f' % (
        r['tag'], r['ordinal'], r['member'], np.median(v[:, 2]), c[1], c[2], np.std(v[:, 2] - X @ c)))
