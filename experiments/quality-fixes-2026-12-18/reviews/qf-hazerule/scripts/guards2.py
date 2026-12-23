"""Guards made after the cause was seen (mech.py): the rule only takes weight away. Where today's weight gives the sharp plane next to nothing, what is left after the rule is the
strongest of the wrong planes, often the brightest.   python -B guards2.py <tag> <rect> <out npz>      under locked.py

R is what the rule's own result rests on: the mean of r over the planes, weighed by today's weight times the rule's factor. The sharp plane alone gives 1; the patches 0.15 to 0.4.
  agree a-b   R under a: today's result; over b: the rule's; between them a straight mix. The fold's slots hold all that is needed: R is a sum over slots.
  best a-b    the same, but where R is low the planes are weighed by r^16 alone (today's weight left out). The fold would need one more slot, with L not weighed by w.
  by contrast r from the fine contrast (evidence over light squared) and not from the evidence in noise units, where a brighter plane counts for more.
"""
import sys

import torch

import guards as K
from guards import CON, P, S
from stageb import Q, U

n = K.n


def mixed(alt, lo, hi, con=False):
    out = []
    for q in range(2, 8):
        w = (P['W%d' % q] if q < 7 else torch.stack([Q.blur5(x[None], 2)[0] for x in P['W6']])).double()
        e = P['e0_%d' % q]
        M = e.amax(0)
        t = ((M / Q.GATE - .7) / .7).clamp(0, 1).double()
        r = e / M.clamp(min=1e-20)
        if con:
            c = CON[q] ** 2
            r = c / c.amax(0).clamp(min=1e-20)
        f = torch.exp((r / .5).clamp(1e-4, 1).double().log() * 16 * t)
        L = P['L%d' % q]

        def mean(v):
            v = v / v.amax(0).clamp(min=1e-300)
            d = v.sum(0)
            m = torch.zeros(L.shape[1:], dtype=torch.float64)
            for j in range(n):
                m += v[j] * L[j]
            return (m / d.clamp(min=1e-300)).float(), d > 0
        a, ok = mean(w * f)
        base, ok0 = mean(w)
        v = w * f
        v = v / v.amax(0).clamp(min=1e-300)
        R = (v * r).sum(0) / v.sum(0).clamp(min=1e-300)
        if alt:
            z = base
            if alt == 'best':
                b, _ = mean(torch.exp(r.clamp(1e-4, 1).double().log() * 16))
                z = base + (t.float() * (b - base))
            s = ((R - lo) / (hi - lo)).clamp(0, 1).float()
            s = torch.where(t > 0, s, torch.ones(()))
            a = z + s * (a - z)
            ok = ok0 if alt == 'agree' else ok0 | (t > 0)
        m0 = L.mean(0)
        out.append(torch.where(ok, m0 + P['blend%d' % q] * (a - m0), m0))
    return S.finish(P, out).numpy()


ARMS = {'default': lambda: S.arm(P, 'default'), 'rule': lambda: S.arm(P, 'exact'), 'rule, here': lambda: mixed(None, 0, 1),
        'agree 0.3-0.5': lambda: mixed('agree', .3, .5), 'agree 0.45-0.6': lambda: mixed('agree', .45, .6), 'best 0.3-0.5': lambda: mixed('best', .3, .5), 'best 0.45-0.6': lambda: mixed('best', .45, .6),
        'best always': lambda: mixed('best', 2, 3), 'by contrast': lambda: mixed(None, 0, 1, True), 'contrast, best': lambda: mixed('best', .45, .6, True), 'contrast, agree': lambda: mixed('agree', .45, .6, True)}
if __name__ == '__main__':
    K.run(ARMS, ('default', 'rule', 'agree 0.45-0.6', 'best 0.45-0.6', 'contrast, best'))
