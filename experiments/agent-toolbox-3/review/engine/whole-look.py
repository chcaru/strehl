"""What the 1600 x 1000 rows of the speed table are, and what a TRUE look at the whole beetle costs with the same
session and the same program (picture 2). The designers' code is read, not changed; its scratch files are redirected.

    python -B run.py script whole-look whole-look.py
"""
import pathlib
import sys
import time

import numpy as np

L = pathlib.Path(__file__).resolve().parents[2] / 'language'
sys.path.insert(0, str(L))
import common  # noqa: E402
common.SCRATCH = 'G:/strehl-work/tb3-review-engine/work'
import looks  # noqa: E402

t = time.perf_counter()
s = common.Session(common.EXE)
common.open_subject(s, 'jewel')
look = looks.shown(looks.opened)
s.run(look, 'jewel', rect=[4200, 1700, 4600, 2100])
print('a new process, master and depth opened, first crop at full size: %.2f s' % (time.perf_counter() - t))
W, H = 9504, 6336
to_light = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)      # noqa: E731
to_code = lambda v: 255 * np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)      # noqa: E731
for arm, d in (('processor', {}), ('device', dict(device=True))):
    for what, k in (('table row: 1600 x 1000 at quarter size', dict(rect=[400, 200, 2000, 1200], zoom=2)),
                    ('native: 1600 x 1000', dict(rect=[4000, 2400, 5600, 3400])),
                    ('the whole at quarter size, quick', dict(rect=[0, 0, W // 4, H // 4], zoom=2)),
                    ('the whole at an eighth, quick', dict(rect=[0, 0, W // 8, H // 8], zoom=3))):
        ms = []
        for i in range(9):
            s.run(look, 'jewel', even=.4 + .01 * i, **k, **d)
            ms.append(s.last['whole_ms'])
        print('%s: %s, a handle turned: %.0f ms (%.0f to %.0f)' % (arm, what, np.median(ms), min(ms), max(ms)))
    for turn in range(2):
        t = time.perf_counter()
        small, inner = np.empty((H // 8, W // 8, 3), 'f4'), 0
        for y in range(0, H, 1056):
            for x in range(0, W, 1584):
                v = s.run(look, 'jewel', rect=[x, y, min(x + 1584, W), min(y + 1056, H)], even=.45 + .05 * turn, **d)
                inner += s.last['whole_ms']
                h, w = v.shape[0] // 8, v.shape[1] // 8
                small[y // 8:y // 8 + h, x // 8:x // 8 + w] = to_light(v).reshape(h, 8, w, 8, 3).mean((1, 3))
        print('%s: the whole at full size, then an eighth (true): %.2f s, of it in the session %.2f s' % (arm, time.perf_counter() - t, inner / 1000))
    quick = s.run(look, 'jewel', rect=[0, 0, W // 8, H // 8], zoom=3, even=.5, **d)
    e = np.abs(255 * quick - to_code(small)).max(2)
    lit = to_code(small).max(2) > 8
    print('%s: quick against true at an eighth, on the animal: mean %.2f codes, 99 in 100 within %.1f, worst %.0f' % (
        arm, e[lit].mean(), np.percentile(e[lit], 99), e[lit].max()))
s.close()
