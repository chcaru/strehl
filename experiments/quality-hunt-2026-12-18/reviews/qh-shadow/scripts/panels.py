"""Review of qh-shadow: matched native crops of several masters, one fixed display transform.

    python -I panels.py <out.png> <x> <y> <size> <zoom> <lift> <label=master.tiff> ...

The first master fixes the crop (x, y = its top-left, master px). Every other master is registered onto it by
phase correlation of green on a 512 px window round the crop and moved by the INTEGER part only (no resampling;
up to half a pixel of offset remains, recorded). Display: (v - 0.00025) / (1.1539 - 0.00025) x lift, clipped, sRGB
curve (the close-up's tone points from its render log, as the lane's fixed transform), then nearest-neighbour
zoom. Panels left to right in the order given, 6 px white gaps. A JSON beside the PNG records origins and offsets.
"""
import json
import sys

import numpy as np
import tifffile
from PIL import Image

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts')
import shadow as S  # noqa: E402


def main():
    out, x, y, s, zoom, lift = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), \
        float(sys.argv[6])
    items = [a.split('=', 1) for a in sys.argv[7:]]
    M = [tifffile.memmap(p) for _, p in items]
    W = 512
    cy, cx = y + s // 2 - W // 2, x + s // 2 - W // 2
    ref = np.asarray(M[0][cy:cy + W, cx:cx + W, 1], np.float64)
    panels, rec = [], []
    for (lab, p), m in zip(items, M):
        if m is M[0]:
            dy = dx = 0.0
        else:
            mov = np.asarray(m[cy:cy + W, cx:cx + W, 1], np.float64)
            dy, dx = S.phase_corr(np.minimum(ref, 0.5), np.minimum(mov, 0.5), up=10)
        iy, ix = int(round(dy)), int(round(dx))
        c = np.asarray(m[y - iy:y - iy + s, x - ix:x - ix + s, :3], np.float64)
        v = S.srgb_enc(lift * (c - 0.00025) / (1.1539 - 0.00025))
        if zoom > 1:
            v = np.repeat(np.repeat(v, zoom, 0), zoom, 1)
        panels.append(v)
        rec.append(dict(label=lab, master=p, origin_xy=[x - ix, y - iy], fitted_shift_yx=[round(dy, 2), round(dx, 2)]))
    S.save_png(S.row(panels), out)
    json.dump(dict(size=s, zoom=zoom, lift=lift, transform='(v-0.00025)/(1.1539-0.00025) x lift, sRGB', panels=rec),
              open(out[:-4] + '.json', 'w'), indent=1)
    print(out)


if __name__ == '__main__':
    main()
