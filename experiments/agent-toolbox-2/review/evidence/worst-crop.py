"""The worst place of the kept planes, seen.   python -B worst-crop.py <out png>     dragonfly rectangle 0, haze rule, block 496,1136 of the crop; mean of four green sites before the restoration

Left to right: today, the rule from all planes, from the kept planes (ratio 3), from the 16 strongest. 190 px of the half-size grid from 401,1049, each doubled; one transform: white 6000 DN, gamma 1/2.2."""
import sys

import cv2
import numpy as np

r = lambda q, v: np.fromfile('G:/strehl-work/tb2-review-evidence/out/more/dfly0-%s-%s.f32' % (q, v), np.float32).reshape(4, 1408, 1408).mean(0)[1049:1239, 401:591]  # noqa: E731
P = [r('today', 'all'), r('haze', 'all'), r('haze', 'front'), r('haze', '16')]
print('greatest difference from all planes, mean of four sites: kept %.0f DN, 16 strongest %.0f DN' % tuple(np.abs(q - P[1]).max() for q in P[2:]))
cv2.imwrite(sys.argv[1], np.hstack([np.pad(cv2.resize((np.clip(q / 6000, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), (380, 380), interpolation=cv2.INTER_NEAREST), ((0, 0), (0, 6)), constant_values=255) for q in P]))
