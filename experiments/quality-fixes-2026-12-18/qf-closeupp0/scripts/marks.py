"""qf-closeupp0 E: could the calibration's own survey set the near and far marks?

    python -I marks.py <survey capture or arm> <out txt> [shutter=S] [every=1]

For every survey frame the fine energy of 256 px tiles (ownscore.py). A tile's surface is the frame where its energy
peaks, if that peak stands 3 times over the tile's own median through the survey and over 6 times the flat level: a
tile out of focus everywhere, or lit unevenly, has no such peak. Printed: how many tiles have their surface at each
frame, how many tiles are usable (over half of their peak), and the marks for 'at least 4 usable tiles'.
The null shuffles the frames within every tile: its marks must fall at the ends of the survey itself, not inside it.
"""
import json
import pathlib
import sys

import numpy as np
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ownscore as O  # noqa: E402
import pairscale as P  # noqa: E402


def e_of(a):
    return O.energy(O.green(*a))


def count(E):
    best, flat = E.max(0), np.percentile(E.max(0), 5)
    real = (best > 3 * np.median(E, 0)) & (best > 6 * flat)
    peak = np.where(real, E.argmax(0), -1)
    n = np.array([(peak == k).sum() for k in range(len(E))])
    use = ((E >= 0.5 * best) & real).sum((1, 2))
    return real.sum(), n, use


if __name__ == '__main__':
    d, out, *opts = sys.argv[1:]
    o = dict(x.split('=', 1) for x in opts)
    fr = P.names(d, int(o['shutter']) if 'shutter' in o else None)
    pos = sorted(fr)[::int(o.get('every', 1))]
    with ProcessPoolExecutor(6) as ex:
        E = np.array(list(ex.map(e_of, [(d, fr[p]) for p in pos])))
    L = []
    rng = np.random.default_rng(3)
    S = E.copy()
    for y in range(E.shape[1]):
        for x in range(E.shape[2]):
            S[:, y, x] = E[rng.permutation(len(E)), y, x]
    for name, q in (('survey', E), ('null, frames shuffled in every tile', S)):
        real, n, use = count(q)
        ok = np.nonzero(use >= 4)[0]
        # a mark needs three frames in a row
        run = [k for k in ok if k + 2 < len(pos) and use[k + 1] >= 4 and use[k + 2] >= 4]
        back = [k for k in ok if k >= 2 and use[k - 1] >= 4 and use[k - 2] >= 4]
        L.append('%s: %d frames %d to %d; %d of %d tiles have a surface; frames with 4 usable tiles or more: %d; marks %s to %s' % (
            name, len(pos), pos[0], pos[-1], real, E[0].size, len(ok), pos[run[0]] if run else None, pos[back[-1]] if back else None))
        L.append('  usable tiles by frame: ' + ' '.join('%d:%d' % (p, u) for p, u in zip(pos, use)))
        L.append('  surfaces by frame:     ' + ' '.join('%d:%d' % (p, u) for p, u in zip(pos, n) if u))
    print('\n'.join(x[:1800] for x in L))
    pathlib.Path(out).write_text('\n'.join(L) + '\n', newline='\n')
