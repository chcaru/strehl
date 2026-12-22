"""qf-closeupp0 G: fine contrast of the close-up over the published picture, band by band, in the pairs' own panels.
python -I bandamp.py <pairs dir> <out txt> <name> [<name> ...]     (names such as web-0, native-0)
Amplitude (rms of a band of the sRGB-coded luminance over the panel's mean, Hann window). It is contrast, not detail
above noise: more noise or more sharpening would raise it too, and a flat patch is the control for that."""
import sys

import numpy as np
from PIL import Image

L = ['panel       band, cycles a panel px:  0.05-0.10  0.10-0.20  0.20-0.30  0.30-0.40  0.40-0.50   (close-up / published)']
for n in sys.argv[3:]:
    a = np.asarray(Image.open(sys.argv[1] + '/' + n + '.png').convert('RGB')).astype(float) @ [0.2126, 0.7152, 0.0722]
    p = [a[18:418, 0:400], a[18:418, 406:806]]
    w = np.hanning(400)[:, None] * np.hanning(400)[None]
    f = np.hypot(np.fft.fftfreq(400)[:, None], np.fft.fftfreq(400)[None])
    s = [np.abs(np.fft.fft2((q / q.mean() - 1) * w)) ** 2 for q in p]
    r = [np.sqrt(s[0][(f >= x) & (f < y)].mean() / s[1][(f >= x) & (f < y)].mean()) for x, y in ((.05, .1), (.1, .2), (.2, .3), (.3, .4), (.4, .5))]
    L.append('%-38s' % n + '  '.join('%8.2f ' % v for v in r))
print('\n'.join(L))
open(sys.argv[2], 'w', newline='\n').write('\n'.join(L) + '\n')
