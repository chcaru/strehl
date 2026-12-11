"""Review of p4b bar 6, question 2: red and blue at 0.15-0.25 cycles/px with the truth in hand.

A band-limited planted scene (Gaussian field with the prototype's prior spectrum, cut at 0.44 cycles/px), noise-free,
sampled by four members at real measured positions (stillD's g10 and g29, and the nominal places). Red is either
the green texture scaled (A: colours that share their detail, as most real edges do) or an independent texture
of the same spectrum (B: red detail of its own). Arms for red:
  exact     the engine's kernel (prototype kernel.py, prior@0.03, R 2.5: the engine's settings)
  nominal   every member at its whole-photosite place (what a group the gate passes gets, before compensation)
  first     nominal with the first-order residual correction (prototype arm b; the engine's compensate)
  oneshot   member 1 alone, colour-difference demosaic: green bilinear from its quincunx, red = green + bilinear
            interpolation of (red - green) at the red sites (what a plane folded as one shot carries, emulated)
Per ring: the output's power over the truth's ('detail' as masters2.py counts it, noise-free), the transfer
(cross power with the truth over the truth's power: detail that is the scene's), and the error power over signal.

  python redplant.py <p4-proto dir>
"""
import sys

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

from common_p4 import ea  # noqa: E402
import kernel as K  # noqa: E402

N, P = ea.N, ea.P
PATTERN = [['R', 'G1'], ['G2', 'B']]
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35)]
rng = np.random.default_rng(2)


def field():
    s = np.exp(np.interp(ea.FRN, ea.PRIOR_F, np.log(ea.PRIOR_S))) * np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
    F = np.fft.fft2(rng.standard_normal((N, N))) * np.sqrt(s)
    img = np.fft.ifft2(F).real
    return img / img.std()


def stats(out, truth):
    o = out[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T]
    t = truth[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T]
    Fo = np.fft.fft2((o - o.mean()) * ea.HANN)
    Ft = np.fft.fft2((t - t.mean()) * ea.HANN)
    r = []
    for lo, hi in RINGS:
        m = (ea.FRT >= lo) & (ea.FRT < hi)
        pt = (np.abs(Ft[m]) ** 2).sum()
        r.append(((np.abs(Fo[m]) ** 2).sum() / pt, (Fo[m] * np.conj(Ft[m])).real.sum() / pt,
                  (np.abs(Fo[m] - Ft[m]) ** 2).sum() / pt))
    return np.array(r)


def bilinear_lattice(img, cy, cx):
    """Values known at (cy + 2i, cx + 2j): bilinear to every photosite (periodic)."""
    out = np.zeros((N, N))
    known = np.zeros((N, N))
    known[cy::2, cx::2] = 1
    v = np.where(known > 0, img, 0.0)
    k = np.array([[0.25, 0.5, 0.25], [0.5, 1.0, 0.5], [0.25, 0.5, 0.25]])
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out += k[dy + 1, dx + 1] * np.roll(np.roll(v, dy, 0), dx, 1)
    return out


def oneshot_red(crop, ch):
    """Member 1's CFA: green bilinear (quincunx), red = green + bilinear(R - G at red sites)."""
    g = np.zeros((N, N))
    kn = np.zeros((N, N))
    for cy, cx in ea.sites(PATTERN, 'green'):
        g[cy::2, cx::2] = crop[cy::2, cx::2]
        kn[cy::2, cx::2] = 1
    gs = (np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1)) / 4
    gfull = np.where(kn > 0, g, gs)
    (cy, cx), = ea.sites(PATTERN, ch)
    diff = crop - gfull
    return gfull + bilinear_lattice(diff, cy, cx)


f = lambda v: ' / '.join('%.3f' % x for x in v)
for scene in ('A shared detail', 'B red of its own'):
    g = 500 + 60 * field()
    r = 300 + 0.6 * (g - 500) if scene.startswith('A') else 300 + 36 * field()
    truth = {'green': g, 'red': r, 'blue': 300 + 0.6 * (g - 500)}
    print('== scene', scene)
    for name, d in (('nominal places', ea.SEQ), ('g10', None), ('g29', None)):
        if d is None:
            d = ea.load_positions()[int(name[1:])]
        crops = ea.plant_members(truth, d, PATTERN, rng, noise=False)
        o, _ = ea.assemble_tile(crops, d, PATTERN, False, refine_d=False)
        ke, _ = K.assemble_tile(crops, d, PATTERN, 2.5, 'prior@0.03')
        t = truth['red'][P:N - P, P:N - P]
        arms = {'exact': ke['red'], 'nominal': o['a']['red'], 'first': o['b']['red'],
                'oneshot': oneshot_red(np.asarray(crops[0], float), 'red')[P:N - P, P:N - P]}
        for arm, img in arms.items():
            s = stats(np.asarray(img, float), t)
            print('  %-15s %-8s power/truth %s | transfer %s | error/signal %s' % (name, arm, f(s[:, 0]), f(s[:, 1]), f(s[:, 2])))
