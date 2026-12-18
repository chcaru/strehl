"""Review qf-review-aperture, part 2: detail at the owner's Web size.

    python -I mweb.py <set>      set `off` or `on`

The Web pictures (step-pair-develop `export`: 2546 px long edge, Mitchell, output sharpening 0.5 / 0.8 px / 0.016,
the owner's Web preset numbers; one look and one display placement for every arm) decoded from the sRGB curve to
linear, green. Tiles of 32 Web px (Hann) centred on mas.py's detail tiles scaled to the Web picture (one tile per
distinct Web position), each arm's tile placed by its affine (mas.py place, scaled). Measure: registration-free band
power over level squared, amplitude ratio sqrt(sum P_X / sum P_8) by band of Web cycles/px. One Web px is 3.73
master px, so Web 0.10 cycles/px is master 0.027: the master's fine bands (0.20 and up) lie past the Web picture's
Nyquist. Fooled UP by the output sharpening's noise lift (the same filter on every arm) and by noise; the sRGB curve
and the look are the same function for every arm, so a level difference also changes contrast slightly.
"""
import json
import pathlib
import sys

import numpy as np
import scipy.fft as sfft
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mas  # noqa: E402

DEV = mas.SCR / 'dev' / 'out'
T = 32
EW = [0.03, 0.08, 0.15, 0.25, 0.35, 0.45]


def lin(c):
    c = c.astype(np.float32) / 65535
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def main(which):
    sel = dict(np.load(mas.MAS / 'select.npz'))
    keep = sel['det'] | sel['flat']
    det = sel['det'][keep]
    ys, xs = sel['ys'][keep][det] + 32, sel['xs'][keep][det] + 32
    w = np.outer(np.hanning(T), np.hanning(T))
    f = sfft.fftfreq(T)
    fy, fx = np.meshgrid(f, f, indexing='ij')
    fr = np.hypot(fy, fx)
    ax = (np.abs(fy) < 1e-9) | (np.abs(fx) < 1e-9)
    res = {}
    P = {}
    first = None
    for tag in ('r1-f800', 'r1-f710', 'r1-f560', 'r2-f800', 'r2-f710') + (('r1-f710-on8',) if which == 'on' else ()):
        name = tag if tag.endswith('on8') else '%s-%s' % (tag, which)
        g = lin(tifffile.imread(str(DEV / ('%s-web.tiff' % name)))[:, :, 1])
        sc = g.shape[1] / 9504
        base = tag.replace('-on8', '')
        aff = (dict(affine_y=[0, 0, 0], affine_x=[0, 0, 0]) if base == 'r1-f800' else
               json.loads((mas.MAS / ('%s-off-place.json' % base)).read_text()))
        ay, axx = np.array(aff['affine_y']), np.array(aff['affine_x'])
        yy = (ys + ay[0] + ay[1] * ys + ay[2] * xs) * sc
        xx = (xs + axx[0] + axx[1] * ys + axx[2] * xs) * sc
        cy = np.round(yy).astype(int) - T // 2
        cx = np.round(xx).astype(int) - T // 2
        if first is None:
            pos = np.unique(np.stack([cy, cx], 1), axis=0, return_index=True)[1]
            first = np.sort(pos)
        cy, cx = cy[first], cx[first]
        ok = (cy >= 0) & (cx >= 0) & (cy + T <= g.shape[0]) & (cx + T <= g.shape[1])
        t = np.stack([g[y:y + T, x:x + T] if o else np.zeros((T, T), np.float32) for y, x, o in zip(cy, cx, ok)])
        m = (t * w).sum((1, 2)) / w.sum()
        F = sfft.fft2((t - m[:, None, None]) * w)
        p = np.abs(F) ** 2 / np.maximum(m, 1e-6)[:, None, None] ** 2
        P[tag] = np.array([p[:, (fr >= EW[b]) & (fr < EW[b + 1]) & ~ax].sum(1) for b in range(len(EW) - 1)]).T
        P[tag][~ok] = 0
    lines = ['set %s, %d Web tiles; bands (Web cycles/px) %s' % (which, len(first),
                                                                    ' '.join('%.2f-%.2f' % (EW[b], EW[b + 1]) for b in range(len(EW) - 1)))]
    for a, b in (('r1-f710', 'r1-f800'), ('r2-f710', 'r2-f800'), ('r1-f560', 'r1-f800'), ('r2-f800', 'r1-f800')) + \
            ((('r1-f710-on8', 'r1-f800'),) if which == 'on' else ()):
        r = np.sqrt(P[a].sum(0) / P[b].sum(0))
        res['%s / %s' % (a, b)] = r.tolist()
        lines.append('  %-24s %s' % ('%s / %s' % (a, b), ' '.join('%.3f' % v for v in r)))
    print('\n'.join(lines))
    (mas.RES / ('mweb-%s.json' % which)).write_text(json.dumps(res, indent=1) + '\n')
    (mas.RES / ('mweb-%s.log' % which)).write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1])
