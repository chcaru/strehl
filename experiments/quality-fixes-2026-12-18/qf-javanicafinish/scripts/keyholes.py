"""Where the ground key blackens the animal, and what a lower key would do. Settings only: nothing is built.

    python keyholes.py <master.tiff> <HDR avif with the key, or -> <pedestal> <threshold> <seeds "x,y;x,y"> <out json>

The key is computed here as the engine does (`neighbourhood.rs`: luminance less the pedestal, not under 0, Gaussian of 3 px,
largest over a disc of 8 px); a pixel is exactly black where it is at or under the threshold, and full from twice the
threshold (softness one stop). Control: the black pixels this predicts against those of the export.
The ground is found without the key: luminance blurred by 6 px under 3.2 times the pedestal, in one piece with a seed.
For each threshold: the share of the animal exactly black, the share the key darkens at all (softness one stop), and how much of the ground (over 60 px from the animal, and all
of it over 12 px) would no longer be exactly black.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

sys.dont_write_bytecode = True
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def key(y, ped):
    b = cv2.GaussianBlur(np.maximum(y - ped, 0), (19, 19), 3.0, borderType=cv2.BORDER_REPLICATE)
    d = np.zeros((17, 17), np.uint8)
    for i in range(-8, 9):
        w = int(np.sqrt(64 - i * i))
        d[i + 8, 8 - w:9 + w] = 1
    return cv2.dilate(b, d, borderType=cv2.BORDER_CONSTANT, borderValue=-1)


def ground(y, ped, seeds):
    g = (cv2.GaussianBlur(y, (0, 0), 6) < 3.2 * ped).astype(np.uint8)
    _, lab, _, _ = cv2.connectedComponentsWithStats(g)
    ids = {int(lab[b, a]) for a, b in seeds} - {0}
    return np.isin(lab, list(ids))


if __name__ == '__main__':
    import pairs as P
    master, avif, ped, thr, seeds, out = sys.argv[1:]
    ped, thr = float(ped), float(thr)
    seeds = [tuple(int(v) for v in s.split(',')) for s in seeds.split(';')]
    y = np.asarray(tifffile.memmap(master)) @ LUM
    k, G = key(y, ped), ground(y, ped, seeds)
    d = cv2.distanceTransform(G.astype(np.uint8), cv2.DIST_L2, 5)
    A = ~G
    inner = cv2.erode(A.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    pred = k <= thr
    blk = pred if avif == '-' else P.load(avif).max(-1) <= 0       # without an export: the prediction itself
    res = dict(master=master, pedestal=ped, threshold=thr, ground_share=float(G.mean()),
               export_black_ground=float(blk[G].mean()), export_black_animal=float(blk[A].mean()),
               export_black_animal_over_12px_inside=float(blk[inner].mean()),
               key_agrees_with_export=float((pred == blk).mean()), export_black_but_key_above=int((blk & ~pred).sum()), rows=[])
    print(json.dumps({a: b for a, b in res.items() if a != 'rows'}, indent=0))
    far, near = d > 60, d > 12
    for f in (1.0, .85, .7, .6, .5, .44, .4, .3, .2, .1):
        t = thr * f
        r = dict(times=f, threshold=t, animal_black=float((k[inner] <= t).mean()), animal_darkened=float((k[inner] < 2 * t).mean()), ground_far_not_black=float((k[far] > t).mean()),
                 ground_12px_not_black=float((k[near] > t).mean()), ground_12px_not_black_px=int((k[near] > t).sum()))
        res['rows'].append(r)
        print('threshold x%.2f = %.6f: animal exactly black %.2f %%, black or darkened %.2f %%; ground over 60 px not black %.3f %%, over 12 px %.3f %% (%d px)' % (
            f, t, 100 * r['animal_black'], 100 * r['animal_darkened'], 100 * r['ground_far_not_black'], 100 * r['ground_12px_not_black'], r['ground_12px_not_black_px']))
    json.dump(res, open(out, 'w', newline='\n'), indent=1)
    # the worst holes on the animal: 400 px windows with most black
    q = cv2.boxFilter((blk & inner).astype(np.float32), -1, (400, 400))
    for _ in range(6):
        b, a = np.unravel_index(q[200:-200, 200:-200].argmax(), q[200:-200, 200:-200].shape)
        print('window (%d, %d): %.0f %% black' % (a, b, 100 * q[b + 200, a + 200]))
        q[max(b - 100, 0):b + 500, max(a - 100, 0):a + 500] = 0
