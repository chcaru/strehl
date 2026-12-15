"""Round 2 of the review of site-sdr: the ground, per photograph and size, and where its stray codes are.

Arms: today (tone map, lane round 1 old-script build), r1 (round 1, Lanczos on codes), r2 (round 2,
linear-light bicubic; the lane's build by the committed script, `round2/staging-lin`), and the reference
(the 10-bit export area-reduced in linear light, 8-bit). Ground = pixels of the size whose whole block of
the export is exactly black (no erosion). Each ground pixel is put in a ring by its distance to the
nearest non-ground pixel (1, 2, 3, 4-6, 7 and more, 4-neighbour steps). Per ring and arm: share exactly
black, largest code, mean code. Also, as round 1 of this review did, the share black over the ground
eroded by 2 px. And: the share of the export itself that is exactly black (why some masks are small).

  python r2_ground.py OUT.json TAG...
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from rv_measure import S, area, dec, enc, read  # noqa: E402

ARMS = {'today': S / 'staging-old-p' / 'pairs', 'r1': S / 'staging-new-p' / 'pairs',
        'r2': S / 'round2' / 'staging-lin' / 'pairs', 'off': S / 'round2' / 'staging-off' / 'pairs'}
RINGS = [(1, 1), (2, 2), (3, 3), (4, 6), (7, 10 ** 6)]


def files(arm, tag):
    return {p.name.split('.')[0]: p for p in (ARMS[arm] / tag).glob('*.avif')}


def main():
    out = {}
    for tag in sys.argv[2:]:
        code, top = read(S / 'dev' / tag / 'sdr.avif')
        black = (code.max(axis=2) == 0)
        full = dec(code.astype(np.float32) / top); del code
        row = {'export_exactly_black_pct': float(100 * black.mean())}
        bf = black.astype(np.float32)
        for size in ('thumb', 'medium', 'large'):
            cache = {}
            res = {}
            arms = {a: read(files(a, tag)[size])[0] for a in ARMS}
            for a, img in list(arms.items()) + [('ref', None)]:
                shape = img.shape[:2] if img is not None else arms['r2'].shape[:2]
                h, w = shape
                if (w, h) not in cache:
                    g = np.asarray(Image.fromarray(bf, 'F').resize((w, h), Image.BOX)) >= 0.9999
                    dist = ndimage.distance_transform_cdt(g, metric='taxicab')
                    ref8 = np.round(enc(area(full, (w, h))) * 255).astype(np.uint8)
                    cache[(w, h)] = (g, dist, ref8)
                g, dist, ref8 = cache[(w, h)]
                if img is None:
                    img = ref8
                m = img.max(axis=2).astype(np.int32)
                r = {'ground_px': int(g.sum()), 'black_pct': float(100 * (m[g] == 0).mean()) if g.any() else None,
                     'max': int(m[g].max()) if g.any() else None,
                     'eroded2_black_pct': float(100 * (m[g & (dist > 2)] == 0).mean()) if (g & (dist > 2)).any() else None,
                     'rings': {}}
                for lo, hi in RINGS:
                    sel = g & (dist >= lo) & (dist <= hi)
                    if sel.any():
                        r['rings'][f'{lo}-{hi if hi < 10 ** 6 else "+"}'] = {
                            'px': int(sel.sum()), 'black_pct': round(float(100 * (m[sel] == 0).mean()), 2),
                            'max': int(m[sel].max()), 'mean': round(float(m[sel].mean()), 3)}
                res[a] = r
            row[size] = res
            print(tag, size, json.dumps({a: (v['black_pct'], v['max'], v['eroded2_black_pct']) for a, v in res.items()}),
                  flush=True)
        out[tag] = row
        del full
    pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
