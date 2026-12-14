"""Web-size crops of the review's renders (web.npy, the whole linear master resized to 2546 px), through the lane's
SDR emulation of the Web preset (crops.py web_display: gain, output sharpening, sRGB).

  python -I webcrop.py <out.png> <gain> <cy_master> <cx_master> <size> <tag> [<tag> ...]

The centre is given in master pixels and scaled by 2546 / 9504. Whole-pixel placement only (Web scale).
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/review-step/experiments/frontier-impl-2026-12-10/step-thin/scripts')
from crops import web_display  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/impl/review-step/out')


def main(out, gain, cy, cx, size, tags):
    gain, cy, cx, size = float(gain), int(cy), int(cx), int(size)
    f = 2546 / 9504
    wy, wx = int(round(cy * f)), int(round(cx * f))
    y0, x0 = wy - size // 2, wx - size // 2
    panels = []
    for t in tags:
        W = web_display(np.load(OUT / t / 'web.npy'), gain)
        panels.append((np.clip(W[y0:y0 + size, x0:x0 + size], 0, 1) * 255 + 0.5).astype(np.uint8))
    gap = np.zeros((size, 4, 3), np.uint8)
    row = panels[0]
    for p in panels[1:]:
        row = np.concatenate([row, gap, p], 1)
    Image.fromarray(row).save(out)
    pathlib.Path(out + '.json').write_text(json.dumps(dict(tags=tags, gain=gain, origin_web_yx=[y0, x0], size=size,
                                                           web_scale=f), indent=1) + '\n')
    print('wrote', out)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6:])
