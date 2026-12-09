"""Owner strip: one edge ROI of R1 as a single exposure (member 0, no pipeline) at each aperture, at
matched focus (the group whose bevel fine energy is nearest a common value), one display transform:
white balance from the f/5.6 arm's bevel mean, each arm scaled by its own bevel green mean (the arms'
exposures differ by under 0.2 stop), gamma 1/2.2, colour reconstructed by normalised convolution at
sigma 1 photosite, native 256 x 320 (minus 2 px each side), no resampling.

  python r1strip.py <r1 dir> <r1chroma.json> <roi> <hp target> <outdir>
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rzlib  # noqa: E402

ROIS = {'edge1': [1072, 4994, 256, 320], 'edge2': [2272, 5658, 256, 320], 'edge3': [3472, 6324, 256, 320],
        'edge4': [4672, 6988, 256, 320], 'edge5': [5672, 7542, 256, 320]}
r1, rows, roi, hp_t, dst = pathlib.Path(sys.argv[1]), json.load(open(sys.argv[2])), sys.argv[3], float(sys.argv[4]), pathlib.Path(sys.argv[5])
dst.mkdir(parents=True, exist_ok=True)
t, l, h, w = ROIS[roi]
mask = rzlib.bevel_mask((h - 4, w - 4), t, l)
wb = None
tiles = []
meta = {'roi': roi, 'box_active': [t + 2, l + 2, h - 4, w - 4], 'transform': __doc__.split('\n\n')[0], 'arms': []}
for arm in ('f56a', 'f71', 'f8', 'f11', 'f56b'):
    cand = [r for r in rows if r['arm'] == arm and r['roi'] == roi]
    best = min(cand, key=lambda r: abs(np.log(r['hp'] / hp_t)))
    d = np.load(r1 / arm / ('%04d.npz' % best['gi']))
    pattern = [list(x) for x in d['pattern']]
    rgb = rzlib.single_rgb(d['cfa0_' + roi], pattern, 1.0)
    if wb is None:
        m = np.array([rgb[i][mask].mean() for i in range(3)])
        wb = m[1] / m
    scale = 2.5 * rgb[1][mask].mean()
    img = rzlib.display(rgb, wb, scale)
    f = dst / ('r1-%s-%s-single-exposure.png' % (roi, arm))
    Image.fromarray(img).save(f)
    tiles.append(img)
    meta['arms'].append({'arm': arm, 'group': best['gi'], 'target': best['target'], 'hp': best['hp'],
                         'chroma_rms_s2': best['chroma_rms'], 'file': f.name})
    print(arm, best['gi'], best['target'], 'hp %.4f chroma %.3f' % (best['hp'], best['chroma_rms']))
gap = np.full((tiles[0].shape[0], 6, 3), 255, np.uint8)
strip = np.concatenate(sum([[tl, gap] for tl in tiles], [])[:-1], 1)
Image.fromarray(strip).save(dst / ('r1-%s-aperture-strip.png' % roi))
(dst / ('r1-%s-aperture-strip.json' % roi)).write_text(json.dumps(meta, indent=1))
