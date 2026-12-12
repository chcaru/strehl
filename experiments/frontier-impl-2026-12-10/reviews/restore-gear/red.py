"""Review of lane restore-gear: why B5's joint fit reads high (offline). Per channel, the pooled reference
spectrum's signal-to-noise per bin over 0.30-0.48 cycles/px, and its signal normalised at 0.20, for B5, B6, B1 (1 s,
the same eight places) and the one tile (3840, 1408) that the 3.2 s stacks share, at 1 s and 3.2 s.

  python red.py <probe dir> > red.txt
"""
import json
import pathlib
import sys

import numpy as np

PR = pathlib.Path(sys.argv[1])
CH = 'RGB'


def load(n):
    return json.loads((PR / (n + '.json')).read_text())


def pooled(tiles, c, key):
    return np.mean([np.array(t[key][c]['signal' if key else 'signal']) for t in tiles], axis=0)


def row(label, tiles):
    for c in range(3):
        s = np.mean([np.array(t['reference'][c]['signal']) for t in tiles], axis=0)
        n = np.mean([np.array(t['reference'][c]['noise']) for t in tiles], axis=0)
        snr = s / np.maximum(n, 1e-30)
        print('%-26s %s S/N 0.30-0.48: %s | S/S(0.2) at 0.35/0.40/0.45: %.4f %.4f %.4f' % (
            label, CH[c], ' '.join('%5.1f' % x for x in snr[30:48:2]), s[35] / s[20], s[40] / s[20],
            s[45] / s[20]))


def main():
    for n in ('b5-A', 'b6-A', 'b1-A'):
        row(n + ' all 8', load(n)['tiles'])
    for n in ('b5-A', 'b6-A', 'b1-A'):
        t = [x for x in load(n)['tiles'] if (x['x0'], x['y0']) == (3072, 512)]
        row(n + ' tile (3072,512)', t)
    for n in ('b5-A', 'b6-A', 'b1-A', 'b2-A', 'b3-A', 'b4-A', 'b7-A'):
        t = [x for x in load(n)['tiles'] if (x['x0'], x['y0']) == (3840, 1408)]
        row(n + ' tile (3840,1408)', t)


if __name__ == '__main__':
    main()
