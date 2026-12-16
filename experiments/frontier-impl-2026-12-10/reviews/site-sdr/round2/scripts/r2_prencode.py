"""Round 2 review: the ground beside the subject before the AVIF encoder, from the committed code itself.

Calls build_photos.linear_sizes (round 2, 34038912) and the round-1 path (source_frame with the SDR
file, then encode_avif's LANCZOS resize, without saving) on the lane's SDR exports, and reports, over
the export's exactly black ground at each size, by ring of distance from non-ground: share exactly
black, largest code, mean code. Then the same for the AVIF files the lane built (r2_ground.py).

  python r2_prencode.py OUT.json TAG...
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\review-site\tools\photos')
import build_photos as bp  # noqa: E402

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
RINGS = [(1, 1), (2, 2), (3, 3), (4, 10 ** 6)]


def main():
    out = {}
    for tag in sys.argv[2:]:
        sdr = S / 'dev' / tag / 'sdr.avif'
        with Image.open(sdr) as raw:
            full8 = np.asarray(raw.convert('RGB'))
        black = (full8.max(axis=2) == 0).astype(np.float32)
        lin = bp.linear_sizes(sdr)
        frame = bp.source_frame(None, 3200, sdr) if False else None
        with Image.open(sdr) as raw:
            f = raw.convert('RGB')
        w, h = f.size
        big = f.resize((3200, round(h * 3200 / w)), Image.LANCZOS)
        r1 = {}
        for name, edge, _ in bp.SIZES:
            s = edge / 3200
            r1[name] = big if name == 'large' else big.resize((max(1, round(3200 * s)), max(1, round(big.size[1] * s))), Image.LANCZOS)
        row = {}
        for name, _, _ in bp.SIZES:
            res = {}
            for arm, im in (('r1_prencode', r1[name]), ('r2_prencode', lin[name])):
                a = np.asarray(im).max(axis=2).astype(np.int32)
                hh, ww = a.shape
                g = np.asarray(Image.fromarray(black, 'F').resize((ww, hh), Image.BOX)) >= 0.9999
                d = ndimage.distance_transform_cdt(g, metric='taxicab')
                rr = {}
                for lo, hi in RINGS:
                    sel = g & (d >= lo) & (d <= hi)
                    if sel.any():
                        rr[f'{lo}-{hi if hi < 10 ** 6 else "+"}'] = {
                            'black_pct': round(float(100 * (a[sel] == 0).mean()), 2), 'max': int(a[sel].max()),
                            'mean': round(float(a[sel].mean()), 3)}
                res[arm] = {'size': [ww, hh], 'black_pct': round(float(100 * (a[g] == 0).mean()), 2),
                            'max': int(a[g].max()), 'rings': rr}
            row[name] = res
            print(tag, name, json.dumps(res), flush=True)
        out[tag] = row
    pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
