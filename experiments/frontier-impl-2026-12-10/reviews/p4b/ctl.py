"""Review of p4b, bar 1: the reviewer's own must-fail controls on the engine's weights (Rust `design`), on the
prototype's planted scene (bars.py's truths, noise-free and with model noise). Each control is a defect an
implementation could plausibly have; the samples sit at the TRUE positions, the kernel is designed for the wrong
ones:
  sign      every member's position negated (the convention "q sees q + p" against "q - p")
  axes      x and y exchanged in every position
  slip      member 3 told a whole photosite off in y (a lattice not reassigned)
  member1   member 1 taken as member 2 (positions of members 1 and 2 exchanged)
Noise-free error over signal per ring against the same group told right; and the noisy pair score (the
prototype's ea.score_arm) of the ten planted groups with ONE group's kernel wrong.

  python ctl.py <p4b dir> <crops dir> <rust-design.json> <rust-ctl.json>
"""
import json
import pathlib
import sys

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

import bars  # noqa: E402
from bars import ea, N, P, PATTERN, COLOURS  # noqa: E402

cd = pathlib.Path(sys.argv[2])
rd = {s['name']: s for s in json.load(open(sys.argv[3]))['sets']}
rc = {s['name']: s for s in json.load(open(sys.argv[4]))['sets']}
meta, nt = bars.load_crops(cd)
tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:6]
flat = [t for t, k in enumerate(meta['kind']) if k == 'flat'][:12]
g1 = [g for g in meta['groups'] if g['index'] == 1][0]
crops, _ = bars.group_arrays(cd, 1, nt)
w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
lp = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
truths = []
for t in tex + flat:
    cr = [crops[t, k].astype(float) - g1['black'] for k in range(4)]
    tr = {}
    for colour in COLOURS:
        img = ea.nominal(cr, ea.sites(PATTERN, colour))
        mu = img[P:N - P, P:N - P].mean()
        tr[colour] = np.full((N, N), max(mu, 5.0)) if t in flat else mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
    truths.append(tr)
cidx = {'red': 0, 'green': 1}
f = lambda v: ' / '.join('%.1e' % x for x in v)
f2 = lambda v: ' / '.join('%.2f' % x for x in v)
rng = np.random.default_rng(17)
for g in (10, 29):
    d = bars.d_of(rd['g%02d' % g]['pos'])
    clean = ea.plant_members(truths[0], d, PATTERN, rng, noise=False)
    cl = [np.asarray(x, float) for x in clean]
    for c in ('green', 'red'):
        trc = truths[0][c][P:N - P, P:N - P]
        sig = ea.band_mean(ea.power(trc))
        base = ea.band_mean(ea.power(bars.apply_rust(cl, rd['g%02d' % g]['colours'][cidx[c]])[P:N - P, P:N - P] - trc)) / sig
        print('g%02d %-5s told right        error/signal %s' % (g, c, f(base)))
        for ctl in ('sign', 'axes', 'slip', 'member1'):
            name = 'g%02d-%s' % (g, ctl)
            if name not in rc:
                continue
            img = bars.apply_rust(cl, rc[name]['colours'][cidx[c]])[P:N - P, P:N - P]
            e = ea.band_mean(ea.power(img - trc)) / sig
            print('g%02d %-5s %-15s error/signal %s  (x %.0f at 0.15-0.20)' % (g, c, ctl, f(e), e[1] / base[1]))
# noisy pair score: the ten planted groups, group g29 given the 'sign' kernel, the rest right
choose = [0, 2, 5, 10, 12, 16, 21, 25, 27, 29]
for ctl in ('sign', 'slip'):
    planes = {c: [np.zeros((len(truths), N - 2 * P, N - 2 * P), np.float32) for _ in choose] for c in ('green', 'red')}
    for gi, g in enumerate(choose):
        d = bars.d_of(rd['g%02d' % g]['pos'])
        kern = rc['g29-%s' % ctl] if g == 29 else rd['g%02d' % g]
        for t in range(len(truths)):
            cr = [np.asarray(x, float) for x in ea.plant_members(truths[t], d, PATTERN, rng)]
            for c in ('green', 'red'):
                planes[c][gi][t] = bars.apply_rust(cr, kern['colours'][cidx[c]])[P:N - P, P:N - P]
    ti, fi = list(range(len(tex))), list(range(len(tex), len(truths)))
    pairs = [(i, j) for i in range(len(choose)) for j in range(i + 1, len(choose))]
    for c in ('green', 'red'):
        sc = ea.score_arm(planes[c], ti, fi, pairs, {'with g29': lambda i, j: j == 9, 'without': lambda i, j: j != 9})
        print('noisy score, g29 %-5s kernel, %-5s: pairs with g29 %s | without %s' % (
            ctl, c, f2(sc['classes']['with g29']['registered']), f2(sc['classes']['without']['registered'])), flush=True)
