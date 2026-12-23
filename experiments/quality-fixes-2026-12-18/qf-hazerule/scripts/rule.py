"""COPY of the review of qf-haze (408b8cc7f, reviews/qf-haze/scripts/rule.py). Changed here: the search path, the switch `plain` (how the
base is weighed), and that nothing is written into the review's folder. The rest is the reviewer's.

The reviewer's own replay, part 2: one arm of the rule from prep.py's file, and the measures shared by the tests. Imported, not run.

arm(P, r0, k, lo, hi, ...) gives the twelve finished site planes. The rule: at `levels` (7 is the base) weight x min(1, r / r0)^(k t),
r = the plane's evidence over the greatest of all planes, t = 0 to 1 as that greatest goes from lo to hi floors (floor = 2 noise units).
  src    the band the evidence comes from (0, 1 or 2)
  shift  (y, x) in level-0 px: evidence and its greatest both taken from another place (placebo)
  perm   the planes' evidence dealt to other planes by this order (placebo: same strengths, wrong planes)
  deep   every plane given the evidence of the plane that many places before it (placebo: right place, wrong depth)
  ref    the planes the greatest may come from; miss = d: per place, the planes within d of the sharpest are left out of the reference
  scale  evidence times this (a noise model that is wrong by that factor)
The base weight is made from level 6's already changed weight and then multiplied again, as in the author's seam (`once` leaves the second out; `plain` makes it from
level 6's own weight and multiplies once, which is what a fold can do that learns the greatest evidence only at the end).
"""
import pathlib
import sys

import cv2
import numpy as np
import torch

HERE = pathlib.Path(__file__).parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'qf-haze' / 'scripts')]
import prep as Q  # noqa: E402
import blocks as B  # noqa: E402
import fold as F  # noqa: E402

O = pathlib.Path('C:/strehl-scratch/impl/qf-review-haze')
A = pathlib.Path('C:/strehl-scratch/impl/qf-haze/arms')
G = F.SLOTS['g']
III = dict(r0=.5, k=16, lo=.7, hi=1.4)


def load(r, d='prep'):
    z = np.load(O / d / ('r%d.npz' % r))
    return {k: torch.from_numpy(z[k]) for k in z.files}


def factor(P, q, r0, k, lo, hi, src=0, shift=None, perm=None, ref=None, miss=None, scale=1., deep=0):
    e = P['e%d_%d' % (src, q)] * scale
    if shift:
        e = e.roll((shift[0] >> q, shift[1] >> q), (1, 2))
    if deep:
        e = e.roll(deep, 0)
    if miss is not None:
        j = torch.arange(len(e)).view(-1, 1, 1)
        m = torch.where((j - e.argmax(0)).abs() <= miss, torch.zeros(()), e).amax(0)
    else:
        m = (e if ref is None else e[ref]).amax(0)
    if perm is not None:
        e = e[perm]
    m = m.clamp(min=1e-20)
    t = ((m / Q.GATE - lo) / (hi - lo)).clamp(0, 1)
    return torch.exp((e / m / r0).clamp(1e-4, 1).double().log() * k * t)


def bands(P, spec, levels='234567', once=False, f32=False, plain=False):
    out, w = [], None
    for q in range(2, Q.NB + 1):
        if q < Q.NB:
            w = P['W%d' % q].double()
        else:
            if plain:
                w = P['W%d' % (Q.NB - 1)].double()
            w = torch.stack([Q.blur5(x[None], 2)[0] for x in w.float()]).double() if f32 else torch.stack([blur64(x) for x in w])
        if spec and str(q) in levels and not (once and q == Q.NB):
            w = w * factor(P, q, **spec)
        if f32:
            w = torch.where(w < 1.2e-38, torch.zeros((), dtype=torch.float64), w)
        L = P['L%d' % q]
        den, mean = w.sum(0), L.mean(0)
        sel = (torch.einsum('jyx,jcyx->cyx', w, L.double()) / den.clamp(min=1e-300)).float()
        out.append(torch.where(den > 0, mean + P['blend%d' % q] * (sel - mean), mean))
    return out


def blur64(x):
    s = x.max().clamp(min=1e-300)
    return Q.blur5((x / s).float()[None], 2)[0].double() * s


def finish(P, b, clamp=True):
    a = b[-1]
    for v in [*b[-2::-1], P['fine1'], P['fine0']]:
        a = Q.up(a, *v.shape[1:]) + v
    return torch.minimum(torch.maximum(a, P['lo']), P['hi']) if clamp else a


def arm(P, spec=None, clamp=True, **kw):
    return finish(P, bands(P, spec, **kw), clamp).numpy()


def green(v):
    return v[G].mean(0)


rs = lambda v, bh, bw: v[:bh * 16, :bw * 16].reshape(bh, 16, bw, 16)  # noqa: E731
band = lambda g: cv2.GaussianBlur(g, (0, 0), 1) - cv2.GaussianBlur(g, (0, 0), 8)  # noqa: E731


class Judge:
    """The hunt's measure (kept) and the reviewer's (E: error of detail, Y: signed error of light) against each block's sharp plane."""

    def __init__(s, r, margin=192):
        s.r, s.R = r, B.Rect(r, margin)
        x, s.y0, s.w, s.h = F.RECTS[r]
        s.bh, s.bw = s.R.k.shape
        k = s.R.k.astype(int)
        f = O / 'prep' / ('cap%d.npz' % r)
        if not f.exists():
            raise SystemExit('missing: %s (the review\'s prep; read only here)' % f)
        z = np.load(f)
        s.cap, s.cb = z['cap'], z['cb']
        s.capm = s.mean(s.cap)
        s.cp = s.rms(s.cb)

    def mean(s, v):
        return rs(v, s.bh, s.bw).mean((1, 3))

    def rms(s, v):
        return np.sqrt(rs(v.astype(np.float64) ** 2, s.bh, s.bw).mean((1, 3)))

    def __call__(s, g):
        return s.R.kept(g), s.rms(band(g) - s.cb) / np.maximum(s.cp, 1e-9), s.mean(g) / s.capm - 1


def classes(J, J0=None):
    """Blocks by the default master's kept texture. `J0`: the author's margin, so that the border blocks he left out come apart."""
    R, u = J.R, J.R.use
    kd, dark = R.kd, R.L < 60
    c = {'lost': u & (kd < .3), 'part 0.3-0.6': u & (kd >= .3) & (kd < .6), 'part 0.6-0.8': u & (kd >= .6) & (kd <= .8), 'held dark': u & (kd > .8) & dark,
         'held bright': u & (kd > .8) & ~dark}
    if J0 is not None:
        c = {**{n + ', judged area': v & J0.R.use for n, v in c.items()}, **{n + ', border': v & ~J0.R.use for n, v in c.items()}}
    return c
