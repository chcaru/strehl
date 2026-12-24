"""The address, on a mark seen in both.   python -B mark.py <kept> <master.tiff> <out.png> [x y]
Left: the full-size master turned upright by numpy alone, cropped at the address. Right: the window
at the same address (whole, then the placed plane with the most detail there). One gain a panel pair."""
import sys, pathlib
import numpy as np, tifffile
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')); import bench
kept, master, out = sys.argv[1:4]
w = bench.Window(kept); m = tifffile.imread(master)
up = np.rot90(m, 1); print('master', m.shape, m.dtype, 'upright', up.shape)
x0, y0 = w.where(0, 0); h, wd = w.shape; whole = w.whole
S = 150
there = up[y0:y0 + h, x0:x0 + wd].astype(np.float32)
g = lambda a: a[..., 1] - a[..., 1].mean()
def corr(a, b): a, b = a - a.mean(), b - b.mean(); return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))
from scipy.ndimage import gaussian_filter
A, B = [gaussian_filter(np.log(v[..., 1].clip(1e-3 * np.median(v[..., 1]) + 1e-9, None) / np.median(v[..., 1]) + 1), 1) for v in (there, whole)]
r = {(dy, dx): corr(A[8:-8, 8:-8], B[8 + dy:h - 8 + dy, 8 + dx:wd - 8 + dx]) for dy in range(-3, 4) for dx in range(-3, 4)}
print('best shift (dy, dx)', max(r, key=r.get), 'corr', round(max(r.values()), 5), 'one pixel off', round(max(r[k] for k in ((0, 1), (1, 0), (0, -1), (-1, 0))), 5))
if len(sys.argv) > 5: j, i = int(sys.argv[4]) - x0, int(sys.argv[5]) - y0
else:
    d = gaussian_filter(whole[..., 1], 1.5) - gaussian_filter(whole[..., 1], 8); d[:S] = d[-S:] = 0; d[:, :S] = d[:, -S:] = 0
    i, j = np.unravel_index(d.argmax(), d.shape)
print('mark at', w.where(i, j))
s = np.s_[i - S:i + S, j - S:j + S]
k = int(np.argmax([np.abs(np.diff(w.planes[k][s][..., 1], axis=0)).sum() for k in range(0, len(w.planes), 4)])) * 4
def show(a):
    a = np.clip(a / np.percentile(a, 99.7), 0, 1) ** (1 / 2.2); return (255 * a).astype(np.uint8)
print('plane', w.numbers[k])
Image.fromarray(np.concatenate([show(there[s]), show(whole[s]), show(w.planes[k][s])], 1)).save(out)
