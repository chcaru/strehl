"""Guards for the rule, tried in the replay only.   python -B guards.py <tag> <rect> <out npz>      under locked.py

Every arm is the exact rule with the base weighed once, unless it says slots. Measures per block of 16 level-0 px: k kept texture, e error of detail, f signed error of light against
the block's sharp plane (textured blocks); `false`: the finished light over the greatest light of the planes within 8 of the nearest textured block's sharp plane, for every
block. Two-sided: `lost` is the same against the least light."""
import sys

import numpy as np
import torch
from scipy.ndimage import distance_transform_edt

import st as T
from st import S
from stageb import Q, SL, U

tag, r, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
P = T.load(tag, r)
n = len(P['W2'])
J = T.Judge(tag, r)
kb = J.k[tuple(distance_transform_edt(~J.tex, return_distances=False, return_indices=True))]
fr, last, _ = S.notes(tag)
near = np.full((2, J.bh, J.bw), np.nan, np.float32)
for j in range(n):
    g = J.mean(S.green(S.frame(tag, r, j, last)[:12]))
    m = np.abs(kb - j) <= 8
    near[0][m], near[1][m] = np.fmin(near[0], g)[m], np.fmax(near[1], g)[m]
LI = T.light(P)
CON, _ = T.contrast(P, tag, r)
ramp = lambda lo, hi: dict(lo=lo, hi=hi)  # noqa: E731


def capped(least, room=1.1, at=2):
    """The finished green at level `at` held under `room` times the brightest plane whose evidence there is `least` of the greatest or more; all twelve planes scaled alike."""
    b = S.bands(P, {})
    a = b[-1]
    for v in b[-2::-1]:
        a = Q.up(a, *v.shape[1:]) + v
    G4 = S.G4
    e = P['e0_%d' % at]
    M = e.amax(0)
    top = torch.where(e >= least * M, LI[at], torch.full((), -1e9)).amax(0) * room
    t = ((M / Q.GATE - .7) / .7).clamp(0, 1)
    g = a[G4[0]] if 'lifted' in P else a[G4].mean(0)
    s = torch.where((g > top) & (g > 1) & (t > 0), top.clamp(min=0) / g.clamp(min=1e-3), torch.ones(()))
    a = a * s
    for v in (P['fine1'], P['fine0']):
        a = Q.up(a, *v.shape[1:]) + v
    if 'lifted' in P:
        a = S.site_lift(a, True)
    return torch.minimum(torch.maximum(a, P['lo']), P['hi']).numpy()


def gated(c0, form='exact'):
    """A plane whose fine contrast is under c0 gives no evidence, over 2 c0 all of it. Where no plane has any, M falls under the ramp and today's weight stands."""
    return S.arm({**P, **{'e0_%d' % q: P['e0_%d' % q] * (CON[q] / c0 - 1).clamp(0, 1) for q in range(2, 8)}}, form)


def back(c0):
    """The rule as it is, but today's weight where the plane of the greatest evidence has a contrast under c0 (all of the rule over 2 c0)."""
    E = {}
    for q in range(2, 8):
        e = P['e0_%d' % q]
        k = e.argmax(0)[None]
        E['e0_%d' % q] = e * (CON[q].gather(0, k) / c0 - 1).clamp(0, 1)
    return S.arm({**P, **E}, 'exact')


ARMS = {'default': lambda: S.arm(P, 'default'), 'rule': lambda: S.arm(P, 'exact'), 'slots': lambda: S.arm(P, 'slots'), 'rule 2-4': lambda: S.arm(P, 'exact', {}, '234'),
        **{'floor %g' % f: (lambda f=f: S.arm(P, 'exact', ramp(f, 2 * f))) for f in (1.4, 2, 4, 8, 16)}, 'slots, floor 4': lambda: S.arm(P, 'slots', ramp(4, 8)),
        'wide 0.7-8': lambda: S.arm(P, 'exact', ramp(.7, 8)), **{'cap r%g' % c: (lambda c=c: capped(c)) for c in (.5, .25)}, 'cap r0.5 at 4': lambda: capped(.5, 1.1, 4),
        **{'contrast %g' % c: (lambda c=c: gated(c)) for c in (.005, .01, .02, .04)}, **{'back %g' % c: (lambda c=c: back(c)) for c in (.01, .02)}, 'slots, contrast 0.02': lambda: gated(.02, 'slots')}


def run(ARMS, keep):
    D = dict(tex=J.tex, inner=J.inner, L=J.capm, kb=kb, k=J.k, near=near, bx=J.bx, by=J.by, M=P['e0_4'].amax(0).numpy()[:J.bh, :J.bw] / Q.GATE)
    g0 = None
    for a, f in ARMS.items():
        g = S.green(f())
        k, e, l = J(g)
        g0 = g if g0 is None else g0
        D.update({'k ' + a: k, 'e ' + a: e, 'f ' + a: l, 'g ' + a: J.mean(g), 'm ' + a: J.rms(g - g0)})
        if a in keep:
            np.save(out.replace('.npz', '-%s.npy' % a.replace(' ', '_')), g)
        print(tag, r, a, flush=True)
    np.savez(out, **D)


if __name__ == '__main__':
    run(ARMS, ('default', 'rule', 'slots', 'floor 4', 'cap r0.5', 'contrast 0.02'))
