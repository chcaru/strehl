"""Review qf-review-aperture, part 1.1 and 1.5: the magnitude of the transfer ratio, and diffraction against it.

    python -I rphys.py         reads results/ran-refine.json; writes results/rphys.json and .log

- The coherent ratio through a probe P reads Re(H_X conj H_P) / Re(H_8 conj H_P). Through the f/8 probe it is
  |H_X| cos(phi_X - phi_8) / |H_8| (low when X's detail is out of phase with f/8's); through a probe like X (f/6.3
  for f/5.6 and f/7.1, f/7.1 for f/6.3) it is about |H_X| / (|H_8| cos(phi_X - phi_8)) (high). Their geometric
  mean is the MAGNITUDE ratio |H_X| / |H_8| (amplitude), comparable with the lane's power-based numbers; their
  ratio is cos^2 of the phase disagreement. DERIVED; the two readings bracket the truth either way.
- Diffraction: circular pupil, N_w = k N, lambda 0.53 um, pitch 3.76 um, scene power 1/f^2 over the band's annulus:
  the magnitude ratio sqrt(sum w D_X^2 / sum w D_8^2). k is fitted on f/11 against f/8 (magnitude, round 1, bands
  0.05 to 0.30); each aperture's N from its light (f/8 taken as f/8, ran.py LEVELS) as well as nominal.
- Aberration share: measured magnitude over the diffraction magnitude, by band.
"""
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / 'results'
E = [0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]
BANDS = list(range(1, 10))
SHOWN = 6          # bands 0.05 .. 0.35 (starts), where the readings are inside their intervals


def diff(nu, Nw, lam=0.53, pitch=3.76):
    x = np.clip(np.asarray(nu, float) / (pitch / (lam * Nw)), 0, 1)
    return (2 / np.pi) * (np.arccos(x) - x * np.sqrt(1 - x * x))


def mag_diff(Nx, N8, b):
    nus = np.linspace(E[b], E[b + 1], 41)[:-1] + (E[b + 1] - E[b]) / 80
    w = 1 / nus
    num, den = (w * diff(nus, Nx) ** 2).sum(), (w * diff(nus, N8) ** 2).sum()
    return float(np.sqrt(num / den)) if den > 0 else float('nan')


def main():
    d = json.loads((RES / 'ran-refine.json').read_text())
    R = d['ratios']
    lines = []
    out = {}

    def say(s=''):
        print(s, flush=True)
        lines.append(s)

    probes = {560: ('r2-f630', 'r1-f630'), 630: ('r2-f710', 'r1-f710'), 710: ('r2-f630', 'r1-f630'),
              1100: ('r2-f630', 'r1-f630')}
    hdr = '  %-30s ' % 'band start' + ' '.join('%6.2f' % E[b] for b in BANDS[:SHOWN])
    say('MAGNITUDE (geometric mean of the like-probe and f/8-probe readings) and PHASE AGREEMENT cos(dphi)')
    say(hdr)
    for f in (560, 630, 710, 1100):
        out[f] = {}
        for r, (pl1, pl2) in ((1, probes[f]), (2, probes[f])):
            like = pl1 if r == 1 else pl2
            p8 = 'r2-f800' if r == 1 else 'r1-f800'
            a = np.array(R['r%d f/%g / f/8, probe %s' % (r, f / 100, like)]['r'])
            b = np.array(R['r%d f/%g / f/8, probe %s' % (r, f / 100, p8)]['r'])
            mag = np.sqrt(np.clip(a * b, 0, None))
            cosd = np.sqrt(np.clip(b / a, 0, None))
            out[f]['r%d' % r] = dict(like=a.tolist(), f8=b.tolist(), magnitude=mag.tolist(), cos_dphi=cosd.tolist())
            say('  %-30s ' % ('f/%g r%d magnitude' % (f / 100, r)) + ' '.join('%6.3f' % v for v in mag[:SHOWN]))
            say('  %-30s ' % ('f/%g r%d cos(dphi)' % (f / 100, r)) + ' '.join('%6.3f' % v for v in cosd[:SHOWN]))
    # k from f/11
    m11 = np.array(out[1100]['r1']['magnitude'])
    best = None
    for k in np.arange(1.7, 2.8, 0.01):
        pred = np.array([mag_diff(11 * k, 8 * k, b) for b in BANDS[:5]])
        err = ((pred - m11[:5]) ** 2).sum()
        if best is None or err < best[0]:
            best = (err, k)
    k = float(best[1])
    out['k_fit_f11'] = k
    say('\nk fitted on f/11 / f/8 (magnitude, round 1, bands 0.05-0.30): %.2f; f/8 working N %.1f, band end %.3f '
        'cycles/px' % (k, 8 * k, 3.76 / (0.53 * 8 * k)))
    lv = json.loads((RES / 'ran-refine.json').read_text())['levels']
    say('\nDIFFRACTION magnitude ratio, and MEASURED / DIFFRACTION (the aberration share; 1 = diffraction-limited '
        'relative to f/8), round 1')
    say(hdr)
    out['diffraction'] = {}
    for f in (560, 630, 710, 1100):
        for nm, N in (('nominal', f / 100), ('from light', lv[str(f)]['n_from_light'][0])):
            pred = [mag_diff(N * k, 8 * k, b) for b in BANDS]
            meas = out[f]['r1']['magnitude']
            share = [m_ / p_ if p_ > 0.05 else float('nan') for m_, p_ in zip(meas, pred)]
            out['diffraction']['%d %s' % (f, nm)] = dict(N=N, pred=pred, share=share)
            say('  %-30s ' % ('f/%g as f/%.2f diffraction' % (f / 100, N)) + ' '.join('%6.3f' % v for v in pred[:SHOWN]))
            say('  %-30s ' % ('   measured / diffraction') + ' '.join('%6.3f' % v for v in share[:SHOWN]))
    (RES / 'rphys.json').write_text(json.dumps(out, indent=1) + '\n')
    (RES / 'rphys.log').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
