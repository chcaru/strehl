"""Each kind on a finished picture, by the reviewer's own placing: how often it takes a place, how large the change is,
and a sheet at full size (before | weak | middle | strong; the place is in the middle of each tile)."""
import importlib.util, pathlib, sys
import cv2
import numpy as np

here = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location('k', here / 'kinds.py')
k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
a = cv2.cvtColor(cv2.imread(sys.argv[1], cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
print(a.shape)
h, w = a.shape[:2]
small = cv2.erode((a[::8, ::8].max(2) > 12).astype(np.uint8), np.ones((9, 9), np.uint8))
ys, xs = np.nonzero(small)
rng = np.random.default_rng(int(sys.argv[3]) if len(sys.argv) > 3 else 5)
rows = []
for name, f in k.KINDS.items():
    for s in range(3):
        seen, tried = [], 0
        while len(seen) < 12 and tried < 600:
            i = rng.integers(len(ys)); x, y = int(xs[i] * 8), int(ys[i] * 8)
            if not (200 <= x < w - 201 and 200 <= y < h - 201):
                continue
            tried += 1
            p = a[y - 200:y + 201, x - 200:x + 201].astype(np.float32) / 255
            n, size = f(p.copy(), s, rng)
            assert n.shape == p.shape and np.isfinite(n).all()
            change = np.abs(n - p).max(2) * 255
            v = np.sort(change, axis=None)[-9:].mean()
            if v >= 3:
                seen.append(v)
        print(f'{name:32s} {s} size {size:3d} places 12 of {tried:3d} tried, largest change median {np.median(seen):5.1f} of 255, {min(seen):.0f} to {max(seen):.0f}')
    # one place that all three strengths take
    done = 0
    for _ in range(3000):
        i = rng.integers(len(ys)); x, y = int(xs[i] * 8), int(ys[i] * 8)
        if not (200 <= x < w - 201 and 200 <= y < h - 201):
            continue
        p = a[y - 200:y + 201, x - 200:x + 201].astype(np.float32) / 255
        out = [f(p.copy(), s, np.random.default_rng(9))[0] for s in range(3)]
        if min(np.sort(np.abs(o - p).max(2), axis=None)[-9:].mean() for o in out) * 255 < 5:
            continue
        rows.append(np.hstack([q[90:311, 90:311] for q in [p] + out])); done += 1
        if done == 2:
            break
sheet = np.vstack(rows)
cv2.imwrite(sys.argv[2], cv2.cvtColor((sheet * 255).round().astype(np.uint8), cv2.COLOR_RGB2BGR))
print(sheet.shape)
