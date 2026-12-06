"""Power along x (rows averaged) of the green channel, by frequency bin, in textured in-focus crops and
in a flat crop (the noise floor), for one master: how much real signal sits near the photosite Nyquist.
  python zipper-spectrum.py <tag>      (reads <scratch>/out/<tag>/master.tiff; stack A's crops)
A spectrum cannot tell a removed alternation from removed detail: use it with a known truth."""
import sys

import numpy as np
import tifffile

O = 'C:/strehl-scratch/impl-2026-12-05/out/'
m = tifffile.memmap(O + sys.argv[1] + '/master.tiff')
crops = {'texture A': (4400, 2400), 'texture B': (2100, 4400), 'texture C': (7000, 3300), 'texture D': (3200, 3000)}
bins = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.42), (0.42, 0.47), (0.47, 0.5)]
s = 256
win = np.hanning(s)[None, :]
print('%-10s %6s ' % ('crop', 'level') + ' '.join('%5.2f-%4.2f' % b for b in bins) + '   (power, relative to 0.05-0.15)')
for name, (x0, y0) in crops.items():
    g = np.asarray(m[y0:y0 + s, x0:x0 + s, 1], np.float64)
    lv = g.mean()
    g = (g - g.mean(1, keepdims=True)) * win
    p = (np.abs(np.fft.rfft(g, axis=1)) ** 2).mean(0)
    f = np.fft.rfftfreq(s)
    vals = [p[(f >= a) & (f < b)].mean() for a, b in bins]
    print('%-10s %6.3f ' % (name, lv) + ' '.join('%9.2e' % v for v in vals) + '   ' + ' '.join('%.4f' % (v / vals[0]) for v in vals))
