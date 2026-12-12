"""Lateral colour of finished masters in camera colour, with round 3's camera matrix per stack (as printed, three
decimals, in `results/round3/lateral-e2e.txt`) instead of refitting it on a preview dump: `camspace.py`'s measure
otherwise (the master taken back through the matrix's inverse, then the review's estimator).

  python camfixed.py <lateral-e2e.txt> <stack> <master> ...

The matrix is the camera's (white balance and colour matrix), the same for every render of one capture; refitted it
moved in the third decimal only between renders. A arm masters reproduce round 3's numbers to within that rounding.
"""
import ast
import sys

import numpy as np
import tifffile

import importlib.util as _u
_s = _u.spec_from_file_location("lm", __import__("pathlib").Path(__file__).with_name("lateral-master.py"))
lm = _u.module_from_spec(_s)
_s.loader.exec_module(lm)


def matrix(path, stack):
    for line in open(path, encoding='utf-8'):
        if line.startswith('%s: matrix ' % stack):
            return np.array(ast.literal_eval(line.split('matrix ', 1)[1].strip()), dtype=np.float64)
    raise SystemExit('no matrix for %s in %s' % (stack, path))


def main(rec, stack, masters):
    Mx = matrix(rec, stack)
    inv = np.linalg.inv(Mx)
    print('%s: matrix (round 3) %s' % (stack, Mx.tolist()), flush=True)
    for mp in masters:
        X = tifffile.imread(mp).astype(np.float32)[..., :3]
        C = np.einsum('ij,hwj->hwi', inv, X).astype(np.float32)
        tiles = lm.choose(C)
        r = lm.measure(C, tiles)
        print('  %s (camera colour): tiles %d | ' % (mp, len(tiles)) + ' | '.join(
            '%s %+7.1f ppm [%+.0f, %+.0f], t (%+.3f, %+.3f) px, kept %d, rms %.3f' % (
                k, v[0][0] * 1e6, v[0][3] * 1e6, v[0][4] * 1e6, v[0][1], v[0][2], v[1], v[2]) for k, v in r.items()),
              flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
