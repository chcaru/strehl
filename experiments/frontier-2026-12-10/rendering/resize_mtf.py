"""Transfer through a reduction, by filter and output sharpening (DERIVED: the kernels' discrete Fourier
transforms at reduction 4; output frequency in cycles per output pixel), and the largest negative weight
(what a unit glint on black reads beside it; in scene-linear light a glint is 30 times the body, so a
weight of -0.03 is a hole as deep as the body is bright).
"""
import json, pathlib
import numpy as np

F = 4


def mitchell(x, B=1 / 3, C=1 / 3):
    x = np.abs(x)
    return np.where(x < 1, ((12 - 9 * B - 6 * C) * x ** 3 + (-18 + 12 * B + 6 * C) * x ** 2 + (6 - 2 * B)) / 6,
                    np.where(x < 2, ((-B - 6 * C) * x ** 3 + (6 * B + 30 * C) * x ** 2 + (-12 * B - 48 * C) * x + (8 * B + 24 * C)) / 6, 0.0))


def lanczos3(x):
    x = np.abs(x)
    return np.where(x < 3, np.sinc(x) * np.sinc(x / 3), 0.0)


def box(x):
    return (np.abs(x) <= 0.5).astype(float)


def tent(x):
    return np.maximum(1 - np.abs(x), 0)


def gauss(sig):
    return lambda x: np.exp(-0.5 * (x / sig) ** 2)


def bspline3(x):
    return mitchell(x, 1.0, 0.0)


def taps(fn, support):
    n = int(np.ceil(support * F))
    x = (np.arange(-n, n) + 0.5) / F
    w = fn(x)
    return w / w.sum()


def response(w, nu_out):
    n = len(w)
    x = (np.arange(n) - (n - 1) / 2)
    return np.array([np.abs(np.sum(w * np.exp(-2j * np.pi * (nu / F) * x))) for nu in nu_out])


def usm(nu, amount, sigma):
    return 1 + amount * (1 - np.exp(-2 * np.pi ** 2 * sigma ** 2 * nu ** 2))


nu = np.array([0.0625, 0.125, 0.1875, 0.25, 0.3125, 0.375, 0.4375, 0.5])
K = {'box (area)': (box, 0.5), 'tent': (tent, 1), 'cubic B-spline': (bspline3, 2), 'Gaussian 0.5': (gauss(0.5), 2), 'Mitchell (default)': (mitchell, 2),
     'Catmull-Rom': (lambda x: mitchell(x, 0, 0.5), 2), 'Lanczos 3': (lanczos3, 3)}
res = {}
print('filter                 neg weight | transfer at %s cy/out px' % ' '.join('%.3f' % v for v in nu))
for name, (fn, sup) in K.items():
    w = taps(fn, sup)
    r = response(w, nu)
    # aliasing: response to the input frequency that folds onto 0.25 cy/out px from above Nyquist (0.75)
    al = response(w, np.array([0.75, 1.0 - 0.0625]))
    res[name] = {'neg': float(w.min() * F), 'transfer': r.tolist(), 'alias_0.75': float(al[0])}
    print('%-22s %7.3f   | %s | alias at 0.75: %.3f' % (name, w.min() * F if w.min() < 0 else 0.0, ' '.join('%.3f' % v for v in r), al[0]))
print()
for name, amount, sigma in (('Mitchell (default)', 0.5, 0.8), ('box (area)', 0.5, 0.8), ('box (area)', 0.9, 0.7), ('cubic B-spline', 1.6, 0.9), ('Gaussian 0.5', 1.3, 0.8)):
    w = taps(*K[name])
    r = response(w, nu) * usm(nu, amount, sigma)
    res['%s + USM %.1f / %.1f' % (name, amount, sigma)] = r.tolist()
    print('%-22s + unsharp %.1f, %.1f px | %s' % (name, amount, sigma, ' '.join('%.3f' % v for v in r)))
(pathlib.Path(__file__).resolve().parent / 'results' / 'resize-mtf.json').write_text(json.dumps({'nu': nu.tolist(), 'rows': res}, indent=1))
