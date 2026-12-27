"""Stronger restorations of the scarab: kernels designed here by the engine's own rule (optical-restore.rs: gain_at, choose_sigma, kernel) from
the numbers in the whole render's log, and handed to the engine's finish. python -B kernels.py [make <window>]
Control: the design at the logged target must be the whole render's own kernels. (`alone` measures the lens on the window and is no control:
its blend transfer came out 0.43 where the whole render had 1.09.)"""
from common import *
import arms

N = 128
f1 = np.fft.fftfreq(N); FX, FY = np.meshgrid(f1, f1); F = np.hypot(FX, FY)
def mtf(s):
    s = np.clip(s, 0, 1); return 2 / np.pi * (np.arccos(s) - s * np.sqrt(1 - s * s))
# from the log of the whole render of the scarab: cutoff, blend transfer, restored / target at 0.2, 0.3, 0.4: the share that the noise leaves
LOG = {0: (.685, 1.10, (.79 / .80, .58 / .61, .37 / .41)), 1: (.768, 1.09, (.79 / .80, .59 / .61, .39 / .41)), 2: (.884, 1.05, (.79 / .80, .59 / .61, .39 / .41))}


def gain(c, sigma, blend=None):
    cut, m, w = LOG[c]; m = m if blend is None else blend
    H = mtf(F / cut) * np.sinc(FX) * np.sinc(FY) * m
    snr = np.array(w) / (1 - np.array(w)); p = np.polyfit(np.log([.2, .3, .4]), np.log(snr), 1); W = 1 / (1 + 1 / np.exp(np.polyval(p, np.log(np.maximum(F, .01)))))
    T = np.exp(-2 * np.pi ** 2 * sigma ** 2 * F ** 2)
    u = (F - .85 * cut) / (.15 * cut); taper = np.where(u <= 0, 1, .5 * (1 + np.cos(np.pi * np.clip(u, 0, 1))))
    g = np.where((H > 1e-4) & (F < cut), np.minimum(np.maximum(T * W, H) / np.maximum(H, 1e-4), 8) * taper, 0); g[0, 0] = 1
    return g


rise = lambda g: float((g ** 2)[(F >= .3) & (F < .5)].mean())                   # of white noise; the log's is of the stack's own


def kernel(g):
    peak = max(1, g.max()); band = (F >= .05) & (F <= .45)
    for r in range(4, 33):
        d = np.arange(-r, r + 1); DX, DY = np.meshgrid(d, d); rho = np.hypot(DX, DY); win = np.where(rho <= r, .5 * (1 + np.cos(np.pi * rho / (r + 1))), 0)
        def cut_(design):
            full = np.fft.ifft2(design).real; t = full[DY % N, DX % N] * win; t /= t.sum(); z = np.zeros((N, N)); z[DY % N, DX % N] = t
            return t, np.fft.fft2(z).real
        design = g.copy(); t, resp = cut_(design)
        for _ in range(3):
            design += g - resp; t, resp = cut_(design)
        if (np.abs(resp - g) / peak)[band].max() <= .02:
            break
    return {'radius': r, 'taps': [float(v) for v in t.ravel()]}, resp


def widest_within(budget, blend=None):
    for s in np.arange(.35, .705, .01):                                          # the sharpest first
        if rise(gain(1, s, blend)) <= budget:
            return round(float(s), 2)
    return .7


own = json.loads(arms.SCARAB.read_text())['restoration']['Kernels']
at = lambda resp, f: float(resp[0, int(round(f * N))])
def respond(k):
    r = k['radius']; t = np.array(k['taps'], float).reshape(2 * r + 1, -1); d = np.arange(-r, r + 1); DX, DY = np.meshgrid(d, d); z = np.zeros((N, N)); z[DY % N, DX % N] = t
    return np.fft.fft2(z).real
says = lambda resp: ' '.join(f'{at(resp, f):.2f}' for f in (.1, .15, .2, .3, .4))
r0 = rise(gain(1, .53)); print('white-noise rise at 0.53: %.2f (the log, of its own noise: 1.64)' % r0)
for c in range(3):
    k, resp = kernel(gain(c, .53)); print('colour', c, 'own', own[c]['radius'], says(respond(own[c])), '| made here', k['radius'], says(resp))
scale = 1.64 / r0
SETS = {'made as today': (.53, None), 'crisp': (widest_within(3.3 / scale), None), 'budget 6': (widest_within(6 / scale), None), 'blend one, same budget': (widest_within(1.7 / scale, 1.), 1.),
        'blend one, same target': (.53, 1.)}
for n, (s, b) in SETS.items():
    print(f'{n:<24} target {s:.2f} px, green gain at 0.1 0.15 0.2 0.3 0.4:', says(kernel(gain(1, s, b))[1]), 'rise', round(rise(gain(1, s, b)) * scale, 2))
if sys.argv[1:2] == ['make']:
    name = sys.argv[2]; w = arms.place(name, 256); base = json.loads(arms.SCARAB.read_text())
    beetle = json.loads(arms.NUMBERS['beetle'].read_text())['restoration']['Kernels']
    sets = {n: [kernel(gain(c, s, b))[0] for c in range(3)] for n, (s, b) in SETS.items()} | {'kernels of the beetle': beetle}
    for n, ks in sets.items():
        for tail, more in (('', {}), (', caps 64', arms.POST['glint caps 64'])) if n in ('crisp', 'kernels of the beetle') else (('', {}),):
            file = G / 'out' / f'numbers-kernels-{arms.slug(n)}.json'
            file.write_text(json.dumps(base | {'key': None, 'restoration': {'Kernels': ks}}))
            arms.NUMBERS[name] = file
            f = arms.finished(name, w, np.load(arms.path(name, 'm-today-rgb')), arms.RING[name] | more)
            np.save(arms.path(name, 'k-' + n + tail), arms.full(name, f @ arms.camera(name)[:, 1], w)); print(n + tail, 'done', flush=True)
