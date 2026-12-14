"""Review: OKLab chroma and chroma over lightness of the D4 proxies against today on the harlequin crop's
orange (today's OKLab hue 45 to 100 degrees, chroma over 0.05)."""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/review-screen/scripts')
import d3spec  # noqa: E402
from PIL import Image  # noqa: E402

for tag, x, y, s, bt in (('harl', 6800, 3000, 400, '0.6'), ('scarab', 6400, 3000, 400, '0.6')):
    p = np.asarray(Image.open(d3spec.SCR / 'crops' / f'd4-{tag}-full-x{x}-y{y}-s{s}-today-laneproxy-specstage-relief{bt}.png'))
    parts = [p[:s, i * (s + 6):i * (s + 6) + s].astype(np.float64) / 255 for i in range(3)]
    labs = [d3spec.oklab(d3spec.dec(q)) for q in parts]
    h = d3spec.hue(labs[0]) % 360
    c0 = np.hypot(labs[0][..., 1], labs[0][..., 2])
    sel = (h > 45) & (h < 100) & (c0 > 0.05)
    out = [tag, int(sel.sum())]
    for name, lab in zip(('today', 'lane', 'spec'), labs):
        c = np.hypot(lab[..., 1], lab[..., 2])[sel]
        out.append('%s C %.3f C/L %.3f' % (name, np.median(c), np.median(c / np.maximum(lab[..., 0][sel], 1e-6))))
    print(*out)
