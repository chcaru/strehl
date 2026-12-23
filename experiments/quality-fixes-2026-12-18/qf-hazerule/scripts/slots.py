"""The node form of the rule ("sliding slots"), as the fold will compute it. Imported, not run.

This takes the place of `factor()` in the review's rule.py. The exact rule needs M, the greatest evidence of all planes at a place, before
the first plane is weighed. Here the planes come one after the other, M is only the greatest so far, and the rule acts at the finish.

A place keeps, in single precision:
  M      the greatest evidence so far
  top    the number of the node next above M
  S      `live` slots and one tail; a slot holds the sum of w and the twelve sums of w L / 65536
Nodes are fixed evidences: 1, 1.5, 2, 3, 4, 6 ... (2 an octave) or 1, 1.25, 1.5, 1.75, 2 ... (4 an octave). The node at or under e is
`bits(e) >> 22` (or `>> 21`). Live are the nodes top, top - 1 ... top - live + 1, from the one above M down to two octaves under the one
at or below M: 6 (or 10). Node n lies in slot n mod live. All below that is in the tail, for good.
A plane's w goes in two parts to the nodes round its e, by the straight line between them.
When M passes a node, the nodes that leave the window are added to the tail and their slots cleared, before the plane is put in.
The finish: gain(n) = clamp(node / M / r0, 1e-4, 1) ^ (k t), the tail as if at r = 1/16; t from M over the floor, as in rule.py.
Where t = 0 today's plain sums are used, not the slots.
"""
import torch

import prep as Q

SHIFT = {1: 23, 2: 22, 4: 21}
EMIN = 2. ** -4         # evidence under this counts as this; it lies in the tail wherever the rule acts
TAIL = 1 / 16
III = dict(r0=.5, k=16, lo=.7, hi=1.4)         # rule.III


def number(e, npo):
    return e.contiguous().view(torch.int32) >> SHIFT[npo]


def node(n, npo):
    return (n << SHIFT[npo]).to(torch.int32).contiguous().view(torch.float32)


class Slots:
    def __init__(s, shape, planes=12, npo=2, hard=False, tail=TAIL):
        s.npo, s.live, s.hard, s.tail = npo, 2 * npo + 2, hard, tail
        s.M = torch.full(shape, EMIN)
        s.top = number(s.M, npo) + 1
        s.S = torch.zeros((s.live + 1, 1 + planes, *shape))
        s.plain = torch.zeros((1 + planes, *shape))         # today's den and num
        s.v = torch.arange(s.live).view(-1, *[1] * len(shape))

    def held(s):
        """The number of the node each ring slot holds now."""
        return s.top - (s.top - s.v) % s.live

    def rise(s, M):
        """M goes up to `M`: nodes that leave the window go to the tail."""
        top = torch.maximum(s.top, number(M, s.npo) + 1)
        gone = s.held() <= top - s.live
        for i in range(s.live):
            g = gone[i]
            if g.any():
                s.S[s.live] += torch.where(g, s.S[i], torch.zeros(()))
                s.S[i] = torch.where(g, torch.zeros(()), s.S[i])
        s.M, s.top = M, top

    def add(s, e, w, L):
        """One plane: evidence and weight (h x w), bands (planes x h x w)."""
        e = e.clamp(min=EMIN)
        s.rise(torch.maximum(s.M, e))
        x = torch.cat([w[None], w * (L / 65536)])
        s.plain += x
        n = number(e, s.npo)
        lo, hi = node(n, s.npo), node(n + 1, s.npo)
        up = (e - lo) / (hi - lo)
        if s.hard:
            up = up.round()
        for m, share in ((n, 1 - up), (n + 1, up)):
            i = torch.where(m <= s.top - s.live, torch.full_like(m, s.live), m % s.live).long()
            s.S.scatter_add_(0, i.expand(1, *x.shape), (x * share)[None])

    def join(s, o):
        """The other half-stack is added: both windows go up to the greater M first."""
        M = torch.maximum(s.M, o.M)
        s.rise(M)
        o.rise(M)
        s.S += o.S
        s.plain += o.plain

    def gains(s, r0, k, lo, hi):
        """(ramp, what each slot is multiplied by)"""
        t = ((s.M / Q.GATE - lo) / (hi - lo)).clamp(0, 1)
        r = torch.cat([node(s.held(), s.npo) / s.M, torch.full((1, *s.M.shape), s.tail)])
        return t, torch.exp((r / r0).clamp(1e-4, 1).double().log() * k * t.double()).float()

    def weighed(s, r0, k, lo, hi):
        """den and the num, scaled by the greatest slot's den; today's plain sums where the ramp is 0"""
        t, g = s.gains(r0, k, lo, hi)
        big = s.S[:, 0].amax(0).clamp(min=1e-38)
        v = torch.zeros_like(s.plain)
        for i in range(s.live + 1):
            v += g[i] * (s.S[i] / big)
        return torch.where(t > 0, v, s.plain)

    def finish(s, r0, k, lo, hi):
        """(den > 0, the bands' weighted mean)"""
        v = s.weighed(r0, k, lo, hi)
        ok = v[0] > 0
        return ok, torch.where(ok, v[1:] / torch.where(ok, v[0], torch.ones(())), torch.zeros(())) * 65536


def bands(P, spec, levels='234567', npo=2, hard=False, halves=True, tail=TAIL):
    """rule.bands with the node form. The base's weight is reduce(w6) as today, then the rule once: the changed w6 is not known in the fold."""
    spec = {**III, **spec}
    deep = spec.pop('deep', 0)
    out = []
    for q in range(2, Q.NB + 1):
        w = P['W%d' % q] if q < Q.NB else torch.stack([Q.blur5(x[None], 2)[0] for x in P['W%d' % (Q.NB - 1)]])
        L, mean = P['L%d' % q], P['L%d' % q].mean(0)
        if str(q) in levels:
            e = P['e0_%d' % q]
            if deep:
                e = e.roll(deep, 0)
            two = [Slots(w.shape[1:], L.shape[1], npo, hard, tail) for _ in range(2 if halves else 1)]
            for j in range(len(w)):
                two[j % len(two)].add(e[j], w[j], L[j])
            if halves:
                two[0].join(two[1])
            ok, sel = two[0].finish(**spec)
        else:
            w = w.double()
            den = w.sum(0)
            ok, sel = den > 0, (torch.einsum('jyx,jcyx->cyx', w, L.double()) / den.clamp(min=1e-300)).float()
        out.append(torch.where(ok, mean + P['blend%d' % q] * (sel - mean), mean))
    return out


def arm(P, spec=None, **kw):
    import rule as U
    return U.finish(P, bands(P, spec or {}, **kw)).numpy()
