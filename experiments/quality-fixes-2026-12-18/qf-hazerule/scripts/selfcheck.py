"""Self-check of slots.py on made arrays: seconds, no capture data.   python -B selfcheck.py

1. The node form against the exact g on a ramp of e, for all places of M between two nodes: which r0 the exact rule would need to give the same g.
2. Planes in any order, and dealt to two half-stacks, against one sum in double precision that knows M beforehand.
3. Under the ramp: today's plain sums, to the bit.
4. The measure of lines along the contours of M: a made picture with such lines must cross the limit, one without must not.
"""
import sys

import numpy as np
import torch

sys.dont_write_bytecode = True
import measures as X  # noqa: E402
import slots as N  # noqa: E402

bad = []


def say(ok, text):
    print('ok  ' if ok else 'BAD ', text)
    if not ok:
        bad.append(text)


# 1. plane 0 is the sharp one (e = M, band 0), plane 1 has e = r M and band 1, equal weights: then value = g / (1 + g)
r = torch.exp(torch.linspace(float(np.log(.02)), 0, 4001))[:-1]
Ms = 8 * torch.exp(torch.linspace(0, float(np.log(2)), 98))[:-1]
R, M = torch.meshgrid(r, Ms, indexing='ij')
one = torch.ones_like(M)
RANGE = {}
for npo, hard in ((2, False), (4, False), (2, True)):
    for k, r0 in ((16, .5), (16, .35), (32, .5)):
        s = N.Slots(M.shape, 1, npo, hard)
        s.add(M, one, 0 * one[None])
        s.add(R * M, one, one[None])
        v = s.finish(r0, k, .7, 1.4)[1][0].double()
        g = (v / (1 - v)).clamp(1e-30, 1)
        eff = g ** (1 / k) * r0                  # the r at which the exact rule has this g
        m = (R < r0) & (R > .25)
        q = (eff / R)[m]
        lo = min(float(q.min()), float(eff[R >= r0].min() / r0))
        far = (R > .05) & (R < .12)
        a = RANGE[npo, hard, k, r0] = r0 / float(q.max()), r0 / lo
        print('     %d nodes an octave%s, k %d, r0 %.2f: acts as r0 %.3f to %.3f; g at r 0.05 to 0.12 at most 2^%.0f (exact rule at 0.12: 2^%.0f)' % (
            npo, ', no split (control)' if hard else '', k, r0, *a, np.log2(float(g[far].max())), k * np.log2(.12 / r0)))
a, b, c = RANGE[2, False, 16, .5], RANGE[4, False, 16, .5], RANGE[2, True, 16, .5]
say(.39 < a[0] < .41 and .52 < a[1] < .54, 'two an octave: 0.40 to 0.53, as the design note derived')
say(.45 < b[0] < .47 and .51 < b[1] < .53, 'four an octave: 0.46 to 0.52, as the design note derived')
say(c[1] / c[0] > a[1] / a[0], 'without the split the range is wider: %.2f against %.2f' % (c[1] / c[0], a[1] / a[0]))

# 2. order, and halves
gen = torch.Generator().manual_seed(1)
n, h, w = 40, 48, 64
z = (torch.arange(n).view(-1, 1, 1) - torch.rand((1, h, w), generator=gen) * n).abs()
e = 300 * torch.rand((1, h, w), generator=gen) ** 3 / (1 + z ** 2 / 4) * (.7 + .6 * torch.rand((n, h, w), generator=gen)) + .05 * torch.rand((n, h, w), generator=gen)
W = torch.exp(120 * torch.rand((n, h, w), generator=gen) - 50)
L = 400 * torch.randn((n, 3, h, w), generator=gen)


def known(npo, r0=.5, k=16, lo=.7, hi=1.4):
    """The same sum with M known beforehand, in double precision."""
    f = e.clamp(min=N.EMIN)
    m = f.amax(0)
    top = N.number(m, npo) + 1
    t = ((m / 2 - lo) / (hi - lo)).clamp(0, 1).double()
    i = N.number(f, npo)
    a, b = N.node(i, npo), N.node(i + 1, npo)
    up = ((f - a) / (b - a)).double()

    def gain(j):
        q = torch.where(j <= top - (2 * npo + 2), torch.tensor(N.TAIL, dtype=torch.float64), (N.node(j, npo) / m).double())
        return torch.exp((q / r0).clamp(1e-4, 1).log() * k * t)
    g = (1 - up) * gain(i) + up * gain(i + 1)
    v = W.double() * g
    return (v[:, None] * L.double()).sum(0) / v.sum(0), int((N.number(m, npo) - N.number(f[0], npo)).max())


def fold(order, npo, halves):
    s = [N.Slots((h, w), 3, npo) for _ in range(2 if halves else 1)]
    for i, j in enumerate(order):
        s[i % len(s)].add(e[j], W[j], L[j])
    if halves:
        s[0].join(s[1])
    return s[0], s[0].finish(.5, 16, .7, 1.4)[1].double()


for npo in (2, 4):
    ref, climb = known(npo)
    for name, order in (('in plane order', range(n)), ('reversed', range(n - 1, -1, -1)), ('dealt anew', torch.randperm(n, generator=gen).tolist())):
        for halves in (False, True):
            s, v = fold(order, npo, halves)
            d = float((v - ref).abs().max())
            say(d < .02, '%d an octave, %s, %s: at most %.5f DN from the sum that knows M (bands of 400 DN rms; M climbs up to %d nodes)' % (npo, name, 'two halves' if halves else 'one stack', d, climb))

# 3. under the ramp
s = N.Slots((h, w), 3)
for j in range(n):
    s.add(e[j] / e.amax(0) * 1.39, W[j], L[j])         # M = 1.39 = 0.695 floors: under 0.7
plain = torch.zeros((4, h, w))
for j in range(n):
    plain += torch.cat([W[j][None], W[j] * (L[j] / 65536)])
say(torch.equal(s.finish(.5, 16, .7, 1.4)[1], plain[1:] / plain[0] * 65536), 'under the ramp the result is today\'s, to the bit')

# 4. lines along M
yy, xx = np.mgrid[0:512, 0:512].astype(np.float32)
m = 4 * np.exp(1.5 * (xx + .3 * yy) / 512)
rng = np.random.default_rng(3)
base = 100 + 10 * rng.standard_normal(m.shape).astype(np.float32)
ph = X.phase(m, 2)
all_ = np.ones(m.shape, bool)
for name, v, want in (('no lines', base + rng.standard_normal(m.shape).astype(np.float32), False), ('lines of 1 % beside each node', base * (1 + .01 * (ph < .15)), True), ('a waving of 1 % between nodes', base * (1 + .01 * np.abs(2 * ph - 1)), True)):
    got = X.span(v, base, m, all_, 2)
    say((got > X.LINES) == want, 'measure of lines: %s reads %.4f (limit %.3f)' % (name, got, X.LINES))
print('self-check: %s' % ('%d BAD' % len(bad) if bad else 'all ok'))
sys.exit(bool(bad))
