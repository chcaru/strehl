"""clock2.py: slice 2's clock (`Hold::own`, `Hold::took`, `tried`) in numbers alone. No card, no program is started.

A card that others use is a queue: before each piece of ours, one of theirs of length up to `other` has to end. The rule costs
`rate` seconds for each step. Asked: how much of a rule's own time is booked as waiting, what is then let through, and the wall
time of a plane. Written from the text of rule-fold.rs at ec458cef6, not run through it."""
import random

SLOW, PLANE, BUSY, FIRST, MOST, ASKED, SLOW_ONES = .25, 4., 15., 1 << 16, 2_000_000_000, 3, 3


def own(seconds, ask):
    others = 0.
    for _ in range(ASKED):
        if seconds - others < SLOW / 2: break
        others = max(others, ask())
    return max(seconds - others, 0.)


def plane(samples, work, rate, other, rng, took_off=True):
    most = min(MOST // work, 1 << 30); nxt, slow, booked, wall, true, longest = min(FIRST, most), 0, 0., 0., 0., 0.
    left = samples
    while left:
        n = min(nxt, left); cost = n * work * rate; waited = []
        def ask(): waited.append(rng.random() * other); return waited[-1]
        seconds = cost + rng.random() * other
        s = own(seconds, ask) if took_off else seconds
        wall += seconds + sum(waited); true += cost; longest = max(longest, cost); booked += s
        if s >= SLOW: slow += 1; nxt = max(n // 8, 1)
        else:
            slow = 0
            if s < SLOW / 2: nxt = min(max(2 * n, nxt), 2 * nxt, most)
        left -= n
        if slow >= SLOW_ONES: return 'stopped: three slow', true, booked, wall, longest
        if booked > BUSY * PLANE: return 'stopped: 60 s', true, booked, wall, longest
    return 'let through', true, booked, wall, longest


rng = random.Random(5)
for name, sites in (('beetle, 1296 x 1296', 1296 * 1296), ('dragonfly, 1239 x 2172', 1239 * 2172)):
    print(name, '- `bounds` on 12 planes of sites, 4000 steps a sample')
    for rate, what in ((1.5e-12, 'dearest text that the door lets in, measured'), (1e-10, "the text that lost the device"), (4e-10, "the author's slowest, a step"), (4e-9, 'ten times that')):
        for other in (0., .3, 1.):
            r = [plane(12 * sites, 4000, rate, other, rng) for _ in range(5)]
            said = {a[0] for a in r}
            print(f'   {rate:.1e} s a step ({what}), others up to {other} s: {", ".join(sorted(said))}; true {max(a[1] for a in r):.2f} s a plane, booked '
                  f'{min(a[2] for a in r):.2f} to {max(a[2] for a in r):.2f}, wall {max(a[3] for a in r):.1f}, longest piece {max(a[4] for a in r):.3f} s')
print('the most a piece can do, 2e9 steps, lasts 2 s only from', 2 / MOST, 's a step on')
