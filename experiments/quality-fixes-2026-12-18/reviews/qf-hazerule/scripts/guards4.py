"""The contrast floor in the fold's slots, and how high it may go.   python -B guards4.py <tag> <rect> <out npz>      under locked.py

`floor c`: a plane whose finest detail is under c of its own light (rms) gives no evidence, over 2 c all of it. Made after guards.py was read: 0.04 was its largest value and its best.
"""
import guards as K
import guards3 as Z
from guards import CON, P, S


ARMS = {'default': lambda: S.arm(P, 'default'), 'rule': lambda: S.arm(P, 'exact'), 'slots': lambda: S.arm(P, 'slots'), **{'floor %g' % c: (lambda c=c: K.gated(c)) for c in (.04, .06, .08, .16)},
        'slots, floor 0.04': lambda: K.gated(.04, 'slots'), 'slots, floor 0.08': lambda: K.gated(.08, 'slots')}


def both():
    """slots, floor 0.04 and the agreement guard together"""
    keep = {q: P['e0_%d' % q] for q in range(2, 8)}
    for q in keep:
        P['e0_%d' % q] = keep[q] * (CON[q] / .04 - 1).clamp(0, 1)
    v = Z.slots(False, .45, .6)
    for q in keep:
        P['e0_%d' % q] = keep[q]
    return v


ARMS['slots, floor 0.04, agree'] = both
if __name__ == '__main__':
    K.run(ARMS, ('default', 'rule', 'slots', 'slots, floor 0.04', 'slots, floor 0.08', 'slots, floor 0.04, agree'))
