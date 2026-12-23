"""Golden vectors for the Rust module `evidence_slots` of strehl-core, from slots.py on made places.

    python -B golden.py ../../../../crates/strehl-core/src/evidence-slots-golden.txt        (from this folder)

40 places of 10 planes with 3 bands each. Every number is written as the bits of its single-precision value. For each place: the planes in order
(evidence, weight, bands); then M, the slots and the plain sums after all planes as one stack; the slots after the even and the odd planes were summed
apart and joined; and for two settings of the rule the ramp, the gains and the weighed sums.
"""
import sys

import torch

sys.dont_write_bytecode = True
import slots as N  # noqa: E402

PLACES, FRAMES, BANDS = 40, 10, 3
RULES = {'reviewed': dict(r0=.5, k=16, lo=.7, hi=1.4), 'other': dict(r0=.35, k=12, lo=.35, hi=.7)}
g = torch.Generator().manual_seed(20261222)
e = torch.exp(8 * torch.rand((FRAMES, PLACES), generator=g) - 3)                                # 0.05 to 148: anything, any order
rise = torch.exp(torch.linspace(-3, 9, FRAMES))
e[:, 0] = rise                                                                                  # M passes several nodes at every plane
e[:, 1] = rise.flip(0)                                                                          # and never again after the first
e[:, 2] = torch.tensor([1., 1.5, 2., 3., 4., 6., 8., 12., 16., 24.])                            # on the nodes
e[:, 3] = torch.tensor([24., 16., 12., 8., 6., 4., 3., 2., 1.5, 1.])
e[:, 4] = 0                                                                                     # nothing anywhere
e[:, 5] = 1.39 * torch.rand(FRAMES, generator=g)                                                # under the ramp
e[:, 6] = 1.4 + 1.3 * torch.rand(FRAMES, generator=g)                                           # on the ramp
e[:, 7] = torch.tensor([.01, .0625, .06, .07, 5000., .01, 900., 700., 1200., 1300.])            # a jump over the whole window
e[:, 8] = 10 * (1 - 2. ** -torch.arange(FRAMES))                                                # one just under the next
for p in range(9, 24):                                                                          # one plane sharp, the others falling off
    z = (torch.arange(FRAMES) - FRAMES * torch.rand(1, generator=g)).abs()
    e[:, p] = 40 * torch.rand(1, generator=g) ** 2 / (1 + z ** 2)
e[:, 31:] = torch.linspace(.75, 2.75, 9) * torch.rand((FRAMES, 9), generator=g) ** .3                # on one ramp or the other
w = torch.exp(140 * torch.rand((FRAMES, PLACES), generator=g) - 60)                             # the fold's whole range
w[:, 9:16] = torch.exp(6 * torch.rand((FRAMES, 7), generator=g))
w[torch.rand((FRAMES, PLACES), generator=g) < .1] = 0
w[:, 30] = 0                                                                                    # no plane counts at all
L = 3000 * torch.randn((FRAMES, BANDS, PLACES), generator=g)
hexes = lambda v: ' '.join('%08x' % (int(x) & 0xffffffff) for x in v.contiguous().view(torch.int32).tolist())  # noqa: E731


def fold(planes, halves):
    s = [N.Slots((PLACES,), BANDS) for _ in range(2 if halves else 1)]
    for i, j in enumerate(planes):
        s[i % len(s)].add(e[j], w[j], L[j])
    if halves:
        s[0].join(s[1])
    return s[0]


one, two = fold(range(FRAMES), False), fold(range(FRAMES), True)
o = ['# Made by experiments/quality-fixes-2026-12-18/qf-hazerule/scripts/golden.py from slots.py. Bits of f32, hexadecimal.', 'size %d %d %d' % (PLACES, FRAMES, BANDS)]
for p in range(PLACES):
    o.append('place %d' % p)
    o += ['plane %s' % hexes(torch.cat([e[j, p:p + 1], w[j, p:p + 1], L[j, :, p]])) for j in range(FRAMES)]
    for name, s in (('one', one), ('joined', two)):
        o.append('%s greatest %s' % (name, hexes(s.M[p:p + 1])))
        o += ['%s slot %s' % (name, hexes(s.S[i, :, p])) for i in range(s.live + 1)]
    o.append('plain %s' % hexes(one.plain[:, p]))
    for name, q in RULES.items():
        t, gain = one.gains(**q)
        o += ['%s ramp %s' % (name, hexes(t[p:p + 1])), '%s gains %s' % (name, hexes(gain[:, p])), '%s weighed %s' % (name, hexes(one.weighed(**q)[:, p]))]
open(sys.argv[1], 'w', encoding='ascii', newline='\n').write('\n'.join(o) + '\n')
t = one.gains(**RULES['reviewed'])[0]
print('%d places: ramp 0 at %d, on it %d, 1 at %d' % (PLACES, (t == 0).sum(), ((t > 0) & (t < 1)).sum(), (t == 1).sum()))
