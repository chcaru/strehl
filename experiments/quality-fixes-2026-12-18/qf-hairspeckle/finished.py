"""python finished.py MASTER.tiff FULL.avif WEB.avif x,y,n [...]
Counts of detect.py on the finished pictures (1.0 = 203 nits), hair pixels found on each picture itself, and the rms of
the fine colour (planes.py) there. x,y,n in full-size pixels; the Web picture is read over the same part of the animal."""
import sys

import numpy as np

from crop import Picture
from detect import count, hair, line, white
from planes import fine, rms

m, full, web = Picture(sys.argv[1]), Picture(sys.argv[2]), Picture(sys.argv[3])
w = white(sys.argv[1])
for a in sys.argv[4:]:
    x, y, n = (int(v) for v in a.split(','))
    k = int(n * web.web)
    for name, v in (('master', m.cut(x, y, n, n) / w), ('full size', full.cut(x, y, n, n)), ('Web', web.cut(x, y, k, k))):
        h = hair(v)
        print(line('%s %s' % (a, name), count(v, h)), ' fine colour rms %.2f' % rms(fine(v), h), ' green %.3f' % np.median(v[..., 1][h]) if h.any() else '')
