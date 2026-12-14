"""Side-by-side native crops of the product's own display renderings (result-roi<i>.png of the lane's extracts).

  python -I pngcrop.py <out.png> <roi> <y0> <x0> <size> <zoom> <tag> [<tag> ...]

Same ROI coordinates for every tag (the renders' placement differs by under 2 px in these windows; the lane's
fitted affines). Zoom by pixel repetition. Also prints the RMS of a 2 px high-pass (8-bit levels) per panel.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

LANE = pathlib.Path('C:/strehl-scratch/impl/step-thin/out')


def main(out, roi, y0, x0, size, zoom, tags):
    roi, y0, x0, size, zoom = int(roi), int(y0), int(x0), int(size), int(zoom)
    assert size * zoom <= 400
    panels, rec = [], dict(roi=roi, origin_roi_yx=[y0, x0], size=size, zoom=zoom, panels={})
    for t in tags:
        a = np.asarray(Image.open(LANE / t / ('result-roi%d.png' % roi)).convert('RGB'))
        c = a[y0:y0 + size, x0:x0 + size]
        g = c.astype(np.float64).mean(2)
        hp = g - (np.roll(g, 1, 0) + np.roll(g, -1, 0) + np.roll(g, 1, 1) + np.roll(g, -1, 1)) / 4
        ro = json.loads((LANE / t / 'extract.json').read_text())['rois'][roi]
        rec['panels'][t] = dict(origin_master_yx=[ro[0] + y0, ro[1] + x0], hp_rms=float(hp[2:-2, 2:-2].std()),
                                mean=float(g.mean()))
        print('%-9s mean %.1f  high-pass rms %.2f levels' % (t, g.mean(), hp[2:-2, 2:-2].std()))
        if zoom > 1:
            c = c.repeat(zoom, 0).repeat(zoom, 1)
        panels.append(c)
    gap = np.zeros((panels[0].shape[0], 4, 3), np.uint8)
    row = panels[0]
    for p in panels[1:]:
        row = np.concatenate([row, gap, p], 1)
    Image.fromarray(row).save(out)
    pathlib.Path(out + '.json').write_text(json.dumps(rec, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], sys.argv[7:])
