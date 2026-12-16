"""Lane restore-level: 8-bit differences between the panels of a crop strip (as displayed).

    python -I stripdiff.py <strip.png> [<strip.png> ...]

Panels are 384 px wide with 8 px gaps under an 18 px label band (crops.py). For each strip: mean and 99th
percentile absolute difference of panel 1 against panels 2..n, over the three channels, in 8-bit display codes.
"""
import sys

import numpy as np
from PIL import Image

C, PAD, LAB = 384, 8, 18


def main(*paths):
    for p in paths:
        a = np.asarray(Image.open(p).convert('RGB')).astype(np.int16)
        n = (a.shape[1] + PAD) // (C + PAD)
        panels = [a[LAB:LAB + C, i * (C + PAD):i * (C + PAD) + C] for i in range(n)]
        out = []
        for i in range(1, n):
            d = np.abs(panels[i] - panels[0])
            out.append('p1 vs p%d: mean %.2f, p99 %d, max %d' % (i + 1, d.mean(), np.percentile(d, 99), d.max()))
        print(p.split('\\')[-1], '|', '; '.join(out))


if __name__ == '__main__':
    main(*sys.argv[1:])
