"""What the ground key took: the place as shot and with the key, both lifted, and in amber what went to black from 8 of 255 or more.

    BENCH_.. python black-crops.py <out.png> <stack> <x,y> [<x,y> ..]     after heavy.py black; no engine is run
"""
import contextlib, io, os, pathlib, sys
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 31)
import cv2
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench.photograph import home
from bench.picture import develop, stack

out, name, at = sys.argv[1], sys.argv[2], [tuple(int(v) for v in p.split(',')) for p in sys.argv[3:]]
with contextlib.redirect_stdout(io.StringIO()):
    S = stack(name)
key = develop(S).whole()
shot = np.rot90(cv2.imdecode(np.fromfile(home() / 'review' / f'black-{name}.tiff', np.uint8), cv2.IMREAD_UNCHANGED)[..., ::-1], S.turn)
rows = []
N = 480
for x, y in at:
    x0, y0 = min(max(x - N // 2, 0), S.size[0] - N), min(max(y - N // 2, 0), S.size[1] - N)
    p, q = (np.asarray(v[y0:y0 + N, x0:x0 + N], np.float32) / 65535 for v in (shot, key))
    lift = lambda v: np.clip(v * 4, 0, 1)
    lost = (p.max(2) >= 8 / 255) & (q.max(2) <= 2 / 255)
    m = lift(p).copy()
    m[lost] = (1, .72, .2)
    print(f'{name} {x}, {y}: {lost.sum()} px black that show 8 or more, their light as shot {np.median(p.max(2)[lost]) * 255 if lost.any() else 0:.1f} '
          f'at the middle, {p.max(2)[lost].max() * 255 if lost.any() else 0:.0f} at most, of 255')
    rows.append(np.hstack([lift(p), lift(q), m]))
cv2.imwrite(out, (np.vstack(rows) * 255).round().astype(np.uint8)[..., ::-1])
