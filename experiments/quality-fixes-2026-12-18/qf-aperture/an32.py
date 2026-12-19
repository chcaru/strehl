"""qf-aperture, the tile-size check: the same ratios on 32 px tiles (scan.py frames32), estimator A only.

    python -I an32.py        results/an32.json and an32.log

Why: a tile on a slope keeps more of itself in focus at once when the depth of field is deeper, so the larger
the tile, the more a per-tile peak favours the narrower aperture. If the 64 px ratios hold at 32 px, that bias is
small. Noise: the 64 px fit (an.json) per band, as per-site variance (divided by the 64 px white-noise transfer),
times the 32 px transfer (units.json UG32). Bands as an.py; 0.45 to 0.50 holds no bins at 32 px.
"""
import json
import pathlib

import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import an

HERE = pathlib.Path(__file__).resolve().parent
S32 = an.SCR / 'scan32'
NY, NX = 198, 297


def main():
    man = json.loads((pathlib.Path('C:/strehl-scratch/impl/rig/caps/day12/aperture') / 'manifest.json').read_text())
    an.POS = np.array(man['positions'], float)
    pos = man['positions']
    units = json.loads((an.RES / 'units.json').read_text())
    U64, U32 = np.array(units['UG']), np.array(units['UG32'])
    nz = json.loads((an.RES / 'an.json').read_text())['noise']
    lit = np.ones(NY * NX, bool)
    clean = np.ones(NY * NX, bool)
    for f in an.FS:
        for r in (1, 2):
            mm = np.zeros(NY * NX)
            for p in pos:
                z = np.load(S32 / ('f%d-r%d-p%d.npz' % (f, r, p)))
                mm = np.maximum(mm, z['m'])
                clean &= z['max'] < 15000
            lit &= mm > 150
    cand = np.nonzero(lit & clean)[0]
    lines = []

    def say(s=''):
        print(s, flush=True)
        lines.append(s)
    say('32 px: lit and unclipped tiles %d' % len(cand))
    fits = {}
    snr = np.zeros(len(cand))
    inside = np.ones(len(cand), bool)
    good = np.ones(len(cand), bool)
    for a, f in enumerate(an.FS):
        coef = np.array(nz[str(f)]['coef'])               # (bands, 2) at 64 px
        site = coef / U64[:, None]
        for r in (1, 2):
            P = np.stack([np.load(S32 / ('f%d-r%d-p%d.npz' % (f, r, p)))['P'][cand] for p in pos])
            m = np.stack([np.load(S32 / ('f%d-r%d-p%d.npz' % (f, r, p)))['m'][cand] for p in pos])
            m2 = np.stack([np.load(S32 / ('f%d-r%d-p%d.npz' % (f, r, p)))['m2'][cand] for p in pos])
            N = U32[None, None, :] * (site[:, 0][None, None, :] + site[:, 1][None, None, :] * m2[..., None])
            A = (P - N) / np.maximum(m, 1)[..., None] ** 2
            ft = an.fit_all(A, np.arange(len(cand)))
            fits[(f, r)] = ft
            NF = sum(N[..., b] for b in an.FOCUS).mean(0) / m.mean(0) ** 2
            snr += ft['A'] / NF / 10
            inside &= (ft['z0'] >= an.POS[3]) & (ft['z0'] <= an.POS[29])
            good &= ft['r2'] > 0.8
    det = (snr > 10) & inside & good
    tsel = cand[det]
    ty, tx = np.divmod(tsel, NX)
    blk = ((ty * 32) // 512) * 100 + (tx * 32) // 512
    say('detail tiles (S/N > 10, inside, R^2 > 0.8 in all ten curves): %d' % det.sum())
    out = dict(candidates=int(len(cand)), detail=int(det.sum()), ratios={}, null={}, widths={})
    say('  bands      ' + ' '.join('%5.2f-%4.2f' % (an.G_EDGES[b], an.G_EDGES[b + 1]) for b in range(1, 9)))
    for r in (1, 2):
        for f in an.FS:
            v = [an.ratio(fits[(f, r)]['h'][det][:, b], fits[(800, r)]['h'][det][:, b], blk) for b in range(1, 9)]
            out['ratios']['r%d-f%d' % (r, f)] = [dict(r=x[0], ci=x[1]) for x in v]
            say('  A r%d f/%-4g ' % (r, f / 100) + ' '.join('%5.3f     ' % x[0] for x in v))
            say('  %12s ' % '' + ' '.join('[%.2f,%.2f]' % tuple(x[1]) for x in v))
    for f in an.FS:
        v = [an.ratio(fits[(f, 2)]['h'][det][:, b], fits[(f, 1)]['h'][det][:, b], blk) for b in range(1, 9)]
        out['null'][f] = [dict(r=x[0], ci=x[1]) for x in v]
        say('  null f/%-4g ' % (f / 100) + ' '.join('%5.3f     ' % x[0] for x in v))
    say('FWHM r1, focus band and 0.20-0.25, 0.25-0.30, 0.30-0.35 (median, lens units)')
    for f in an.FS:
        ft = fits[(f, 1)]
        w = [float(np.median(2.355 * ft['s'][det]))] + \
            [float(np.median(2.355 * ft['sb'][det][:, b][ft['h'][det][:, b] > 0])) for b in (4, 5, 6)]
        fo = float(np.median(ft['z0'][det] - fits[(800, 1)]['z0'][det]))
        out['widths'][f] = dict(fwhm=w, focus_minus_f8=fo)
        say('  f/%-4g %s  focus - f/8 %+.1f' % (f / 100, ' '.join('%6.1f' % x for x in w), fo))
    (an.RES / 'an32.json').write_text(json.dumps(out, indent=1) + '\n')
    (an.RES / 'an32.log').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
