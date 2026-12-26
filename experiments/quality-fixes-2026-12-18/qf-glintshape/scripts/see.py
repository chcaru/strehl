"""Rows of crops at true pixels, each drawn n times: from the left the plane named, then each picture. see.sheet(window, [(x, y, plane)], {name: array or file}, out, half, times)."""
import numpy as np, cv2
from bench.detail import picture
from common import OUT, window
T = np.array([2, 1, 1.6])
def cut(a, x, y, h, X, Y): return np.asarray(a[y - Y - h:y - Y + h, x - X - h:x - X + h], np.float32)
def tone(c, *others): top = float(np.clip(5 * np.median((c * T)[..., 1]), 150, 6000)); return [picture(v * T, 0, top) for v in (c, *others)]
def sheet(W, places, pics, out, half=24, times=5, own=True):
    w = window(W); X, Y = w.where(0, 0); rows = []; pics = {n: np.load(p, mmap_mode='r') if not isinstance(p, np.ndarray) else p for n, p in pics.items()}
    for x, y, q in places:
        c = ([cut(w.planes[q], x, y, half, X, Y)] if own else []) + [cut(p, x, y, half, X, Y) for p in pics.values()]; im = tone(*c)
        rows.append(np.hstack([np.pad(i.repeat(times, 0).repeat(times, 1), ((0, 6), (0, 6), (0, 0))) for i in im]))
    cv2.imwrite(str(out), np.vstack(rows)[..., ::-1])
