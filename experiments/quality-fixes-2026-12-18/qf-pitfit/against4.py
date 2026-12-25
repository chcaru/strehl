"""The engine's folds against the pit lane's arrays of round 4 (their noise is 1.8 + 0.4 v: the check `hand-noise`). The lines are step 1's; see qf-pitfit-round-4.md.
    python -B against4.py <program's tag> <round 3's tag> <window> ...        Must fail: round 3's fold and today's picture."""
import hashlib
import sys

import numpy as np
from pic import REF, fold, inner, mask

A = dict(beetle=.18, scarab=.48, dragonfly=.29)
SHA = dict(beetle='f4dbac1f79abf8a4 55a2594776d8d25a', scarab='a3a5e3aaf54e4591 8c88c7fd62544746', dragonfly='7a9d33aaeead67c0 6f808a5636ac037c')
tag, old, *windows = sys.argv[1:]
for w in windows:
    form, m = np.load(REF / f'{w}-q3-r4.npy'), np.load(REF / f'{w}-q3-r4-mask.npy')
    assert ' '.join(hashlib.sha256(a.tobytes()).hexdigest()[:16] for a in (form, m)) == SHA[w]
    form, m, today = inner(form, w), inner(m, w), inner(np.load(REF / f'{w}-today.npy'), w)
    moved = np.abs(form - today) > .5
    print('%s: the page\'s hashes; it moves %.1f %% of the values by over 0.5 DN; today, engine against replay, 99 %% within %.3f DN' % (w, 100 * moved.mean(), np.quantile(np.abs(inner(fold(f'{tag}-{w}-today'), w) - today), .99)))
    for name, a, at in (('round 4, noise by hand', fold(f'{tag}-{w}-hand'), mask(f'{tag}-{w}-hand')), ('round 4, the camera\'s', fold(f'{tag}-{w}-pits'), mask(f'{tag}-{w}-pits')),
                        ('round 3 (must fail)', fold(f'{old}-{w}-pits'), mask(f'{old}-{w}-pits')), ('today (must fail)', fold(f'{tag}-{w}-today'), None)):
        d = np.abs(inner(a, w) - form)
        a99, (half, b99), far = np.quantile(d, .99), np.quantile(d[moved], (.5, .99)), 1e4 * (d > 5).mean()
        ok = [a99 <= A[w], half <= .02 and b99 <= 1, far <= 1]
        says = ['A %.3f DN' % a99, 'B %.4f and %.3f DN' % (half, b99), 'C %.2f in 10,000, farthest %.1f DN' % (far, d.max())]
        if at is not None:
            e, off = np.abs(inner(at, w) - m), float(inner(at, w).mean() - m.mean())
            ok.append(np.quantile(e, .99) <= .05 and abs(off) <= .002)
            says.append('D 99 %% within %.4f, mean %.4f off %+.5f' % (np.quantile(e, .99), m.mean(), off))
        print('   %-24s' % name, '; '.join(s + (' PASS' if o else ' FAIL') for s, o in zip(says, ok)))
