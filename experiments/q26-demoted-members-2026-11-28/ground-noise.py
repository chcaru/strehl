"""Q26: does the switch move the noise of plain ground far from any demoted plane, and where?

  python ground-noise.py DEFAULT_MASTER SWITCH_MASTER DEPTH_TIF DEMOTED_CSV [--odd A B --even C D]

Full renders only carry structure as well as noise, so on full renders this reads the
spatial standard deviation of a 256 px tile after removing a 9 px box mean (a high-pass),
on the darkest fifth of tiles by mean (the harness's ground), split by the tiles' depth-map
distance to the nearest demoted plane. With --odd/--even (the harness's half renders of
each arm) it also reads the like quantity, the std of (odd - even) / 2 on the same tiles.
"""
import argparse
import json

import numpy as np
import tifffile
from scipy.ndimage import uniform_filter

T, CELL = 256, 16


def g(p):
    return np.ascontiguousarray(tifffile.imread(p)[..., 1], dtype=np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('default')
    ap.add_argument('switch')
    ap.add_argument('depth')
    ap.add_argument('demoted')
    ap.add_argument('--odd', nargs=2)
    ap.add_argument('--even', nargs=2)
    a = ap.parse_args()
    demoted = np.array([int(v) for v in a.demoted.split(',')], dtype=np.float32)
    with tifffile.TiffFile(a.depth) as t:
        focus, contrast = t.pages[0].asarray(), t.pages[1].asarray()
    d, s = g(a.default), g(a.switch)
    h, w = d.shape
    tiles = [(y, x) for y in range(0, h - T + 1, T) for x in range(0, w - T + 1, T)]
    mean = np.array([d[y:y + T, x:x + T].mean() for y, x in tiles])
    ground = mean <= np.percentile(mean, 20)

    def dist(y, x):
        f = focus[y // CELL:(y + T) // CELL, x // CELL:(x + T) // CELL]
        v = np.isfinite(f) & (contrast[y // CELL:(y + T) // CELL, x // CELL:(x + T) // CELL] > 0)
        return float(np.min(np.abs(np.median(f[v]) - demoted))) if v.mean() >= 0.5 else np.inf

    far = np.array([dist(y, x) >= 6 for y, x in tiles])
    hp = lambda im: im - uniform_filter(im, 9)  # noqa: E731
    hd, hs = hp(d), hp(s)
    out = {'tiles': len(tiles), 'ground_tiles': int(ground.sum()), 'ground_far_tiles': int((ground & far).sum())}
    for name, sel in (('ground', ground), ('ground_far_from_demoted', ground & far)):
        r = [np.std(hs[y:y + T, x:x + T]) / np.std(hd[y:y + T, x:x + T]) for (y, x), k in zip(tiles, sel) if k]
        out[name + '_highpass_std_switch_over_default'] = {'median': float(np.median(r)),
                                                            'p10': float(np.percentile(r, 10)),
                                                            'p90': float(np.percentile(r, 90))}
    if a.odd and a.even:
        do, so = g(a.odd[0]), g(a.odd[1])
        de, se = g(a.even[0]), g(a.even[1])
        for name, sel in (('ground', ground), ('ground_far_from_demoted', ground & far)):
            r = [np.std(so[y:y + T, x:x + T] - se[y:y + T, x:x + T]) / np.std(do[y:y + T, x:x + T] - de[y:y + T, x:x + T])
                 for (y, x), k in zip(tiles, sel) if k]
            out[name + '_half_difference_std_switch_over_default'] = {'median': float(np.median(r)),
                                                                      'p10': float(np.percentile(r, 10)),
                                                                      'p90': float(np.percentile(r, 90))}
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
