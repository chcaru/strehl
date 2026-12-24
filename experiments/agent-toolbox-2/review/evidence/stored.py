"""Off by the synthesis' count, for the kept planes as computed and as stored.   python -B stored.py <folder> <crop> ..."""
import sys

import numpy as np

SIZE = {'jav0': (1280, 1376), 'dfly0': (1408, 1408)}
for c in sys.argv[2:]:
    w, h = SIZE.get(c, (896, 896))
    i = np.s_[:, 192:h - 192, 192:w - 192]
    for q in ('today', 'floor', 'haze'):
        rd = lambda v: np.fromfile('%s/%s-%s-%s.f32' % (sys.argv[1], c, q, v), np.float32).reshape(4, h, w)[i]  # noqa: E731,B023
        a, o = rd('all'), []
        for v in ('front', 'byte', 'two'):
            e = np.abs(rd(v) - a)
            o.append('%s off %.4f %%, over 1 DN %5.2f %%, 99 %% within %6.2f DN, most %6.0f' % (v, 100 * ((e > 1) & (e > .01 * np.abs(a))).mean(), 100 * (e > 1).mean(), np.percentile(e, 99), e.max()))
        print('%-8s %-6s | %s' % (c, q, ' | '.join(o)), flush=True)
