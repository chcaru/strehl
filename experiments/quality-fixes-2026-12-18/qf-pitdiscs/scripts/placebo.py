"""Cure 2 with the group of planes moved 24 planes on: if the group is what brings the texture back, this must not."""
from try1 import *
W0 = r.weights(True); shift = lambda k, q: W0(k, (q + 24) % 131 if k == 4 else q)
f = c.fix_group(w, shift, L, name='placebo'); go('placebo', f, c.mask(raw, 4, 8))
