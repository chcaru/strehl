"""qf-hotsites: is the ground black in the exported files?

    python black.py <dots npz> <name>=<avif, full size> [...]

On the open ground of dots.py: the share of pixels that are not exactly black, and over 0.05 and 0.5 nits, and the brightest."""
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pairs

z = np.load(sys.argv[1])
g = np.unpackbits(z['ground'], count=int(np.prod(z['shape']))).reshape(z['shape']).astype(bool)
for s in sys.argv[2:]:
    name, f = s.split('=', 1)
    v = pairs.load(f).max(-1)[g]
    print('%-8s not black %.5f %% (%d px) | over 0.05 nits %d px | over 0.5 nits %d px | brightest %.2f nits' % (
        name, 100 * (v > 0).mean(), (v > 0).sum(), (v > .05).sum(), (v > .5).sum(), v.max()))
