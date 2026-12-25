"""The reviewers' weave (weave.py's own functions) for any picture: python weavetell.py <window> <name>=<file> ...   Light that alternates from px to px, over 4 % of the light, 2 to 16 px round the glints, and new where today has under 2 %."""
import os, sys, types, numpy as np
W = sys.argv[1]; files = [a.split('=') for a in sys.argv[2:]]; sys.argv = ['weave']; os.environ['WIN'] = W
import weave as v
c0, f0 = v.told('today', v.A)
for n, f in files:
    c, g = v.told(n, np.load(f)[..., 1]); new = (c > .04) & (c0 < .02); m = np.bincount(v.own[v.halo & new], minlength=v.N + 1)[v.ids] >= 30; print('      new: %.2f %% of the halo px, on %d of %d glints' % (100 * new[v.halo].mean(), m.sum(), len(v.ids)), flush=True)
