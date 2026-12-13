"""Review of lane frame-blur: controls on this review's measure, and the smear across the frame (item 7b).

  python rb_controls.py <measure dir> <members-review.json>

1. Qa under a one-plane focus offset: n1's members against n1's mean member one plane away (o - 1 and o + 1). If an
   offset in focus between captures (with astigmatism) moved the y-over-x balance, this shows it.
2. The darkest tiles: measured raw power in the high strips (3/8 to 1/2 cycles per plane pixel) over the injected
   model's noise there. Near 1: noise only. Well above 1: scene detail is still there and a smear may lower it.
   Then the high-y over high-x ratio, flagged against unflagged, within each stack.
3. The direction estimator on plants: a reference group's spectrum (n1) multiplied by the transfer of a box smear of
   length L (photosites) at a known angle, then fitted as the real members are. Bias at 90 and at 93 degrees.
4. Across the frame: for the deep members (Qg < 0.85 and the lane's s < 0.85), every tile with enough detail (the
   group's G1 + G2 normalised power above the 70th percentile, no clipped site), its own in-group Qy/Qx and direction
   in the green planes; then how both vary with the tile's position (a straight-line fit in x and y, and the spread).
   A translation of the whole image gives the same smear in every tile; a rotation (a specimen rocking on its pin)
   gives a smear growing with distance from the pivot and turning with position.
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
by = {}
for k, mem in groups.items():
    if len(mem) == 4:
        by.setdefault((mem[0]['tag'], mem[0]['ordinal']), []).append(mem)
used = {k: v[-1] for k, v in by.items()}
info = {(m['tag'], m['frame']): m for m in res}


def group_spec(mem):
    return [A.load_npz(mdir, m['stack'], m['frame']) for m in mem]


def tiles_of(sp):
    G = np.median(np.stack([sum(s[c]['norm'][:, A.SEL].sum(1) for c in ('G1', 'G2')) for s in sp]), 0)
    clip = np.max(np.stack([np.max(np.stack([s[c]['clip'] for c in A.COL]), 0) for s in sp]), 0)
    return np.where(clip > 0, -np.inf, G)


# 1. focus offset control
out = []
cache = {}
for o in range(32):
    cache[o] = group_spec(used[('n1', o)])
for o in range(32):
    sp = cache[o]
    G = tiles_of(sp)
    tiles = np.argsort(-G)[:16]
    for dlt in (-1, 1):
        if not 0 <= o + dlt < 32:
            continue
        ref = cache[o + dlt]
        R = np.mean([[r[c]['norm'][tiles].sum(0) for c in A.COL] for r in ref], 0)
        for s in sp:
            S = np.array([s[c]['norm'][tiles].sum(0) for c in A.COL])
            q = np.sqrt(np.maximum((S[:, A.YS].sum(-1) / R[:, A.YS].sum(-1)) / (S[:, A.XS].sum(-1) / R[:, A.XS].sum(-1)),
                                   1e-6))
            out.append(float(np.median(q)))
out = np.array(out)
print('1. n1 against its own neighbour plane: Qa median %.3f, 1st-99th percentile %.3f-%.3f, share under 0.983: %.2f'
      % (np.median(out), np.percentile(out, 1), np.percentile(out, 99), np.mean(out < 0.983)))

# 2. darkest tiles: signal or noise?
nb_h = A.YH.sum()
for t in ('n1', 'n2', 'n3', 'n4'):
    ratios, yx_f, yx_u = [], [], []
    for o in range(32):
        mem = used[(t, o)]
        sp = cache[o] if t == 'n1' else group_spec(mem)
        dark = np.argsort(np.median(np.stack([s['G1']['mean'] for s in sp]), 0))[:16]
        for m, s in zip(mem, sp):
            mu = s['G1']['mean'][dark]
            model = 64 * A.W2 * (0.404 * np.maximum(mu, 0) + 1.78)
            meas = s['G1']['raw'][dark][:, A.YH].sum(-1) / nb_h
            meas_x = s['G1']['raw'][dark][:, A.XH].sum(-1) / A.XH.sum()
            ratios.append(float(np.median(meas / model)))
            r = info[(t, m['frame'])]
            (yx_f if r['flag'] else yx_u).append(float(np.median(meas / meas_x)))
    print('2. %s darkest tiles: high-y power over the model noise, median %.2f; high-y/high-x flagged %s, unflagged %.3f'
          % (t, np.median(ratios), '%.3f' % np.median(yx_f) if yx_f else '-', np.median(yx_u)))

# 3. direction estimator on spectral plants
ref = cache[16]
G = tiles_of(ref)
tiles = np.argsort(-G)[:16]
S = np.array([[s[c]['norm'][tiles].sum(0) for c in A.COL] for s in ref])
g_r = (S[:, 1] + S[:, 2]).mean(0)
for ang in (90.0, 93.0, 87.0):
    for L in (1.0, 2.0, 4.0):
        u = np.radians(ang)
        proj = (A.FX * np.cos(u) + A.FY * np.sin(u)) * (L / 2.0)       # L photosites = L/2 plane px
        K2 = np.sinc(proj) ** 2
        th, e1, e0 = A.direction(g_r * K2, g_r)
        print('3. plant %.0f deg, L %.0f photosites: fitted %.1f deg' % (ang, L, th))

# 4. across the frame, deep members
print('4. across the frame (deep members, green planes, per tile):')
for r in res:
    if not (r['tag'] != 'n1' and r['Qg'] < 0.85 and r['s'] < 0.85):
        continue
    mem = used[(r['tag'], r['ordinal'])]
    if r['frame'] not in [m['frame'] for m in mem]:
        continue
    sp = group_spec(mem)
    i = [m['frame'] for m in mem].index(r['frame'])
    oth = [j for j in range(4) if j != i]
    G = tiles_of(sp)
    ok = np.where(G >= np.percentile(G[np.isfinite(G)], 70))[0]
    d = np.load(mdir / 'spec' / mem[0]['stack'] / (mem[0]['frame'] + '.npz'))
    ny, nx = d['G1_grid']
    vals = []
    for t in ok:
        sm = sp[i]['G1']['norm'][t] + sp[i]['G2']['norm'][t]
        so = np.mean([sp[j]['G1']['norm'][t] + sp[j]['G2']['norm'][t] for j in oth], 0)
        qy = sm[A.YS].sum() / so[A.YS].sum()
        qx = sm[A.XS].sum() / so[A.XS].sum()
        th, e1, e0 = A.direction(sm, so)
        vals.append((t // nx, t % nx, np.sqrt(max(qy / qx, 1e-6)), th))
    v = np.array(vals)
    X = np.c_[np.ones(len(v)), (v[:, 1] - nx / 2) / nx, (v[:, 0] - ny / 2) / ny]
    cq, *_ = np.linalg.lstsq(X, v[:, 2], rcond=None)
    ct, *_ = np.linalg.lstsq(X, v[:, 3], rcond=None)
    rq = v[:, 2] - X @ cq
    print('   %s plane %2d member %d: tiles %d; Qy/Qx median %.3f, IQR %.3f-%.3f; slope over the frame width %+.3f, '
          'height %+.3f (fit residual sd %.3f); direction median %.1f, slope width %+.1f, height %+.1f deg' % (
              r['tag'], r['ordinal'], r['member'], len(v), np.median(v[:, 2]), np.percentile(v[:, 2], 25),
              np.percentile(v[:, 2], 75), cq[1], cq[2], rq.std(), np.median(v[:, 3]), ct[1], ct[2]))
