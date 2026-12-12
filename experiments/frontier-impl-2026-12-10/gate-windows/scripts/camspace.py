"""Lateral colour of finished masters in camera colour: the master (BT.709 linear, after the camera matrix) is taken
back through the inverse of the matrix estimated per stack (least squares of the master on the same render's
windows-first preview colour, which is camera colour, white-balanced), then the review's estimator
(`lateral_master.py`: per 256 px tile, Sobel magnitude in 0.02-0.20 cycles/px, phase correlation, isotropic scale
and translation) runs on it.

  python camspace.py <stack> <preview.rgb> <preview.json> <master used for the matrix> <master> ...
"""
import json
import sys

import numpy as np
import tifffile

import importlib.util as _u
_s = _u.spec_from_file_location("lm", __import__("pathlib").Path(__file__).with_name("lateral-master.py"))
lm = _u.module_from_spec(_s)
_s.loader.exec_module(lm)


def main(stack, rgb_p, json_p, fit_master, masters):
    s = json.load(open(json_p))
    w, h = s['width'], s['height']
    P = np.fromfile(rgb_p, dtype='<f4').reshape(h, w, 3)
    M = tifffile.imread(fit_master).astype(np.float32)[..., :3]
    ys, xs = np.mgrid[200:h - 200:16, 200:w - 200:16]
    p = P[ys, xs].reshape(-1, 3)
    m = M[ys, xs].reshape(-1, 3)
    ok = (p.min(1) > 0.002) & (m.min(1) > 0.0) & (p.max(1) < 0.5)
    A, *_ = np.linalg.lstsq(p[ok], m[ok], rcond=None)
    Mx = A.T
    inv = np.linalg.inv(Mx)
    print('%s: matrix %s' % (stack, np.round(Mx, 3).tolist()), flush=True)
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
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
