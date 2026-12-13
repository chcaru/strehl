"""Lane expose-long: the equal-time pair re-measured on today's renders.

  python measure.py <out.json>

Arms (render suffixes): -d default with the cache seeded with the product's screened fit (what the owner's install
holds near this focus), -f default with a fresh cache, -nr restoration off. Captures: B5, B6, B1 (1 s, step 9) and
B7, B2 (3.2 s, step 20); B5, B6 and B7 back to back in session 2, B1 and B2 in session 1.

Instrument: lane pair's (masters.py here), its tiles chosen before any of these renders existed. Rings 1-4 are lane
pair's; rings 5-7 are the protocol's B1, B2 and B3 read below the cutoff (0.30-0.41 cycles/px).

Capture level (each capture X against a reference pair R1, R2 of one arm):
  g_X  = mean(C(X, R1), C(X, R2)) / C(R1, R2)         power transfer of X against the reference, per tile
  n_X  = O_X - g_X mean(C(X, R))                       X's own power not shared with the reference (noise, plus
                                                       whatever differs between the captures: biased against X)
  n_R  = N(R1, R2)                                     the reference's noise (half the repeat difference)
  amplitude transfer sqrt(g_X); noise n_X / n_R; signal over noise (g_X n_R) / n_X, which a linear filter applied
  to X does not move (noise at matched transfer).
"""
import json
import pathlib
import sys

import numpy as np

import masters as ms

HERE = pathlib.Path(__file__).resolve().parent
PAIR_DEPTH = HERE.parent.parent / 'pair' / 'results' / 'depth-default.json'
NR = len(ms.RINGS)
ONE_S = ('B5', 'B6', 'B1')
LONG = ('B7', 'B2')


def classes():
    sel = json.loads((ms.TIL / 'tiles.json').read_text())
    tiles = sel['tiles']
    cls = {k: np.array([t[k] for t in tiles]) for k in ('dark', 'smooth', 'lit_texture', 'in_span')}
    dep = {(t['y'], t['x']): t['d_coarse'] for t in json.loads(PAIR_DEPTH.read_text())['tiles']}
    d = np.array([dep.get((t['y'], t['x']), np.nan) for t in tiles])
    cls['near'] = cls['in_span'] & (d < 5)
    cls['far'] = cls['in_span'] & (d >= 5)
    return cls, sel['meta']


def cap_terms(X, R):
    N0, C0, _, _ = ms.pair_terms(*R)
    nR = ms.chsum(N0)
    if X in R:
        other = R[1] if X == R[0] else R[0]
        _, C, OX, _ = ms.pair_terms(X, other)
        g = np.ones_like(ms.chsum(C))
        nX = ms.chsum(OX) - ms.chsum(C)
    else:
        _, Ca, OX, _ = ms.pair_terms(X, R[0])
        _, Cb, _, _ = ms.pair_terms(X, R[1])
        Cm = 0.5 * (ms.chsum(Ca) + ms.chsum(Cb))
        g = Cm / ms.chsum(C0)
        nX = ms.chsum(OX) - Cm * g
    return g, nX, nR, ms.chsum(C0)


def pooled(num, den, m, boot=1000, seed=3):
    """sum num / sum den over the tiles in m, with a bootstrap over tiles."""
    idx = np.nonzero(m)[0]
    v = float(num[idx].sum() / den[idx].sum())
    rng = np.random.default_rng(seed)
    j = rng.choice(idx, (boot, len(idx)))
    b = num[j].sum(1) / den[j].sum(1)
    return [v, float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def capture_level(name, Xs, R, cls, res):
    out = {}
    print('%s: against %s' % (name, R))
    for X in Xs:
        g, nX, nR, CR = cap_terms(X, R)
        d = {}
        for c in ('lit_texture', 'in_span', 'dark', 'smooth'):
            m = cls[c]
            d[c] = dict(
                amp=[ms.stat(np.sqrt(np.clip(g[m, k], 0, None))) for k in range(NR)],
                noise=[ms.stat(nX[m, k] / nR[m, k]) for k in range(NR)],
                # pooled signal over noise: sum(g C_R) / sum(n_X) against sum(C_R) / sum(n_R)
                snr=[pooled(g[:, k] * CR[:, k], nX[:, k], m)[0]
                     / (CR[m, k].sum() / nR[m, k].sum()) for k in range(NR)],
            )
        out[X] = d
        for c in ('lit_texture', 'dark', 'smooth'):
            print('  %-7s %-11s amp %s' % (X, c, ' '.join('%.3f' % s[0] for s in d[c]['amp'])))
            print('  %-7s %-11s noise %s' % ('', '', ' '.join('%.3f' % s[0] for s in d[c]['noise'])))
            print('  %-7s %-11s S/N %s' % ('', '', ' '.join('%.3f' % s for s in d[c]['snr'])))
    res[name] = dict(ref=list(R), captures=out)


def depth(name, X, R, cls, res):
    """Far (d >= 5 units from the coarse arm's nearest plane) over near, pooled power transfer of X, amplitude."""
    g, _, _, CR = cap_terms(X, R)
    num = g * CR
    rows = []
    for k in range(NR):
        f = pooled(num[:, k], CR[:, k], cls['far'])
        n = pooled(num[:, k], CR[:, k], cls['near'])
        rows.append(float(np.sqrt(max(f[0], 0) / n[0])))
    res[name] = rows
    print('%s: far over near, amplitude %s (near %d, far %d tiles)' % (
        name, ' '.join('%.3f' % v for v in rows), cls['near'].sum(), cls['far'].sum()))


def flat_control(cls, res):
    """The restoration's effect on each capture, same capture on and off: power transfer of X-d over X-nr through an
    independent partner render Y-nr, and own power of X-d over X-nr. On smooth tiles it must read 1 (the gate is shut
    there); on texture it must rise if the restoration lifts."""
    out = {}
    print('flat-ROI control: restored (-d) over unrestored (-nr), same capture')
    for X in ONE_S + LONG:
        Y = 'B6' if X != 'B6' else 'B5'
        _, Cd, Od, _ = ms.pair_terms(X + '-d', Y + '-nr')
        _, Cn, On, _ = ms.pair_terms(X + '-nr', Y + '-nr')
        d = {}
        for c in ('smooth', 'dark', 'lit_texture'):
            m = cls[c]
            d[c] = dict(amp=[float(np.sqrt(max(pooled(ms.chsum(Cd)[:, k], ms.chsum(Cn)[:, k], m)[0], 0)))
                             for k in range(NR)],
                        own=[pooled(ms.chsum(Od)[:, k], ms.chsum(On)[:, k], m)[0] for k in range(NR)])
            print('  %-3s %-11s amp %s | own power %s' % (X, c, ' '.join('%.3f' % v for v in d[c]['amp']),
                                                         ' '.join('%.3f' % v for v in d[c]['own'])))
        out[X] = d
    res['flat_control'] = out


def main(outp):
    cls, meta = classes()
    have = {p.stem for p in ms.TIL.glob('*.npy')}
    res = dict(meta=meta, rings=ms.RINGS, classes={k: int(v.sum()) for k, v in cls.items()})
    print('rings', ms.RINGS)
    print('classes', res['classes'])
    ms.plants(res, cls, 'B5-d', 'B6-d')
    # a failing input for the capture-level reading: B7-d blurred by [1 2 1] must lose amplitude, keep S/N
    F7, l7 = ms.spectra('B7-d')
    H = (0.5 + 0.5 * np.cos(2 * np.pi * ms.FY)) * (0.5 + 0.5 * np.cos(2 * np.pi * ms.FX))
    ms._F['B7-d+blur'] = (F7 * H, l7)
    capture_level('plant_B7_blurred', ['B7-d', 'B7-d+blur'], ('B5-d', 'B6-d'), cls, res)
    # nulls: B6 read as if it were the long arm's capture, against (B5, B1)
    for a in ('d', 'nr'):
        capture_level('null_B6_against_B5_B1_%s' % a, ['B6-' + a], ('B5-' + a, 'B1-' + a), cls, res)
    flat_control(cls, res)
    for a in ('d', 'f', 'nr'):
        tg = [t + '-' + a for t in ONE_S + LONG]
        if set(tg) <= have:
            capture_level('capture_level_%s' % a, tg, ('B5-' + a, 'B6-' + a), cls, res)
            depth('depth_B7_%s' % a, 'B7-' + a, ('B5-' + a, 'B6-' + a), cls, res)
            depth('depth_B2_%s' % a, 'B2-' + a, ('B5-' + a, 'B6-' + a), cls, res)
            ms.arm_compare('arm_%s_A_B1B6_B_B2B7' % a, ('B1-' + a, 'B6-' + a), ('B2-' + a, 'B7-' + a),
                           {k: cls[k] for k in ('dark', 'smooth', 'lit_texture')}, res)
    # what the owner would see: 3.2 s seeded against 1 s as each arm ships elsewhere
    capture_level('long_d_against_1s_f', ['B7-d', 'B2-d'], ('B5-f', 'B6-f'), cls, res)
    capture_level('long_d_against_1s_nr', ['B7-d', 'B2-d'], ('B5-nr', 'B6-nr'), cls, res)
    pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
