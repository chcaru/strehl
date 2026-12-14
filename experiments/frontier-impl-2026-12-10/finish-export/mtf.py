"""Transfer through a reduction (DERIVED): the kernels' discrete Fourier transforms at reductions 2, 3.7
and 4, in cycles per output pixel, with and without unsharp masks. Extends the frontier round's
`resize_mtf.py` with the rows lane finish-export needs: Mitchell alone and with the default output
sharpening (0.5 at 0.8 px), the tent alone, and the tent with a compensating unsharp mask of amount A
at 0.8 px, alone and followed by the user's 0.5 at 0.8 px.

Unsharp transfer: 1 + amount * (1 - G(nu)), G the Gaussian's transfer. Coring and the 3 x 3 hold are
not modelled (both only reduce the gain).
"""
import json
import sys
import numpy as np


def mitchell(x, B=1 / 3, C=1 / 3):
    x = np.abs(x)
    return np.where(x < 1, ((12 - 9 * B - 6 * C) * x ** 3 + (-18 + 12 * B + 6 * C) * x ** 2 + (6 - 2 * B)) / 6,
                    np.where(x < 2, ((-B - 6 * C) * x ** 3 + (6 * B + 30 * C) * x ** 2
                                     + (-12 * B - 48 * C) * x + (8 * B + 24 * C)) / 6, 0.0))


def tent(x):
    return np.maximum(1 - np.abs(x), 0)


def taps(fn, support, f):
    n = int(np.ceil(support * f))
    x = (np.arange(-n, n) + 0.5) / f
    w = fn(x)
    return w / w.sum()


def response(w, nu_out, f):
    n = len(w)
    x = np.arange(n) - (n - 1) / 2
    return np.array([np.abs(np.sum(w * np.exp(-2j * np.pi * (nu / f) * x))) for nu in nu_out])


def usm(nu, amount, sigma):
    return 1 + amount * (1 - np.exp(-2 * np.pi ** 2 * sigma ** 2 * nu ** 2))


nu = np.array([0.125, 0.25, 0.375, 0.5])
out = {}
for f in (2, 3.7125, 4):
    fi = f
    m = response(taps(mitchell, 2, fi), nu, fi)
    t = response(taps(tent, 1, fi), nu, fi)
    al_m = response(taps(mitchell, 2, fi), np.array([0.75]), fi)[0]
    al_t = response(taps(tent, 1, fi), np.array([0.75]), fi)[0]
    rows = {
        'mitchell': m,
        'mitchell + usm 0.5/0.8': m * usm(nu, 0.5, 0.8),
        'tent': t,
    }
    for a in (0.1, 0.15, 0.2, 0.25, 0.6):
        rows['tent + usm %.2f/0.8' % a] = t * usm(nu, a, 0.8)
        rows['tent + usm %.2f/0.8 + usm 0.5/0.8' % a] = t * usm(nu, a, 0.8) * usm(nu, 0.5, 0.8)
    print('reduction %.4f  (cycles per output px %s); alias at 0.75: mitchell %.3f tent %.3f'
          % (f, ' '.join('%.3f' % v for v in nu), al_m, al_t))
    for k, v in rows.items():
        print('  %-36s %s' % (k, ' '.join('%.3f' % x for x in v)))
    out[str(f)] = {k: v.tolist() for k, v in rows.items()}
    out[str(f)]['alias_0.75'] = {'mitchell': float(al_m), 'tent': float(al_t)}
if len(sys.argv) > 1:
    open(sys.argv[1], 'w').write(json.dumps({'nu': nu.tolist(), 'rows': out}, indent=1))
