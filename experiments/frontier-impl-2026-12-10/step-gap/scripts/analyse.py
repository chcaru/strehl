"""Lane step-gap: per structure, per step and phase, the loss against the dense reference, and the worst phase.

  python -I analyse.py <measure.json> <tf.json> <out.json> <null A tag> <null B tag> <tag> [<tag> ...]

measure.json: seg.py measure output (reference = dense) over every arm tag. tf.json: tfseg.py output (z* per structure).
Arm tags are k<k>p<p>-nr; the arm's planes are read from arms/k<k>p<p>/selection.json. For each structure and arm:
d = distance (focus units) from z* to the arm's nearest plane; the width ratio (median per-profile FWHM ratio, 95 %
bootstrap), the averaged-profile FWHM ratio, the amplitude ratio, and the line-spread transfer at 0.10 / 0.15 / 0.20 /
0.25 cycles/px. "Loss" = 1 - min(amplitude ratio, 1 / width ratio): a thin line that defocuses loses peak and
gains width. "T loss" = 1 - min(transfer at 0.10-0.20), secondary (noisy on cracks over the body's texture). Worst
phase per step = the phase with the largest loss. The null: the two disjoint halves (k2p0, k2p1) against each other,
the same quantities as B over A.
"""
import json
import pathlib
import sys

import numpy as np

SCR = pathlib.Path('C:/strehl-scratch/impl/step-gap')
FREQS = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
BAND = [1, 2, 3]   # 0.10, 0.15, 0.20


def planes_of(tag):
    arm = tag[:-3] if tag.endswith('-nr') else tag
    sel = json.loads((SCR / 'arms' / arm / 'selection.json').read_text())
    return np.array([r['target'] for r in sel['planes']], float)


def main(mpath, tpath, opath, na, nb, *tags):
    M = json.loads(pathlib.Path(mpath).read_text())
    TF = {k: dict(z_best=v['z']) for k, v in json.loads(pathlib.Path(tpath).read_text()).items()}
    out = {}
    for name, o in M.items():
        if name not in TF or not o.get('renders'):
            continue
        z = TF[name]['z_best']
        rows = {}
        for t in tags + (na, nb):
            r = o['renders'].get(t)
            if r is None or 'transfer' not in r:
                continue
            pl = planes_of(t)
            d = float(np.min(np.abs(pl - z)))
            tr = np.array(r['transfer'])
            rows[t] = dict(d=d, fwhm=r['fwhm_ratio'], fwhm_ci=r['fwhm_ci'], avg_fwhm=r.get('avg_fwhm_ratio'),
                           amp=r['amp_ratio'], amp_ci=r['amp_ci'], T=tr.tolist(),
                           loss=float(1 - min(r['amp_ratio'], 1 / r['fwhm_ratio'])),
                           tloss=float(1 - tr[BAND].min()), last=float(pl.max()), first=float(pl.min()))
        ra, rb = o['renders'].get(na), o['renders'].get(nb)
        null = None
        if ra and rb and 'transfer' in ra and 'transfer' in rb:
            tn = np.array(rb['transfer']) / np.array(ra['transfer'])
            fw, am = rb['fwhm_ratio'] / ra['fwhm_ratio'], rb['amp_ratio'] / ra['amp_ratio']
            null = dict(fwhm=fw, amp=am, T=tn.tolist(), tdev=float(np.abs(1 - tn[BAND]).max()),
                        dev=float(max(abs(1 - am), abs(1 - 1 / fw))))
        out[name] = dict(z=z, kind=o.get('kind'), over=o.get('over'), arms=rows, null=null)
    pathlib.Path(opath).write_text(json.dumps(out, indent=1) + '\n')
    ks = sorted({int(t.split('p')[0][1:]) for t in tags})
    print('structure kind over z* | null (k2p1 over k2p0): line dev, T dev | per step k: worst phase, d (units), loss, width, amp, T loss')
    for name, o in out.items():
        line = '%s %-5s %-6s z* %.0f | null %s |' % (name, o['kind'], o['over'], o['z'],
                                                    '-' if o['null'] is None else '%.3f, %.3f' % (o['null']['dev'], o['null']['tdev']))
        for k in ks:
            cand = [(t, r) for t, r in o['arms'].items() if t.startswith('k%dp' % k)]
            if not cand:
                continue
            t, r = max(cand, key=lambda x: x[1]['loss'])
            line += ' k%d: %s d%.0f %.3f w%.3f a%.3f T%.3f;' % (
                k, t.split('-')[0], r['d'], r['loss'], r['fwhm'], r['amp'], r['tloss'])
        print(line)


if __name__ == '__main__':
    main(*sys.argv[1:4], sys.argv[4], sys.argv[5], *sys.argv[6:])
