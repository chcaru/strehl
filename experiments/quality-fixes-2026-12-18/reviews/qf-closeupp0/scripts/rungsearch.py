"""Review of qf-closeupp0: highlight groups on every plane against every second plane, the whole frame.
python -I rungsearch.py <every master> <every second master> <out txt> <crop dir> [null master]
Control: the search must find a plant (a 24 px disc at 1.5 x light put into a copy at a known place)."""
import pathlib, sys
import cv2, numpy as np, tifffile
from PIL import Image, ImageDraw
a, b = (np.ascontiguousarray(tifffile.imread(p)) for p in sys.argv[1:3]); out = pathlib.Path(sys.argv[4]); out.mkdir(parents=True, exist_ok=True)
L = []
def say(s): L.append(s); print(s, flush=True)
W = np.array([.2126, .7152, .0722], np.float32); N = 32
def stat(b, top=14, name=''):
    la, lb = np.maximum(a @ W, 0), np.maximum(b @ W, 0); H, V = la.shape[0] // N * N, la.shape[1] // N * N
    blk = lambda v: v[:H, :V].reshape(H // N, N, V // N, N).mean((1, 3))
    ma, mb, d = blk(la), blk(lb), blk(np.abs(cv2.GaussianBlur(la, (0, 0), 1) - cv2.GaussianBlur(lb, (0, 0), 1)))
    lit = ma > .02; r = np.where(lit, d / np.maximum(ma, .02), 0)      # change of drawn light, as a share of the tile's light
    say('%s: %d lit tiles of %d px; |change| over light: median %.4f, 90 %% %.4f, 99 %% %.4f, largest %.3f; tiles over 0.1: %d, over 0.2: %d' % (name, lit.sum(), N, np.median(r[lit]), *np.percentile(r[lit], [90, 99]), r.max(), (r > .1).sum(), (r > .2).sum()))
    say('   level of the tile, every second over every: median %.4f, 1 %% %.4f, 99 %% %.4f' % (np.median((mb / ma)[lit]), *np.percentile((mb / ma)[lit], [1, 99])))
    pk = []; q = r.copy()
    while len(pk) < top:
        j, i = np.unravel_index(q.argmax(), q.shape); pk.append((i * N + N // 2, j * N + N // 2, r[j, i], mb[j, i] / ma[j, i])); q[max(j - 6, 0):j + 7, max(i - 6, 0):i + 7] = 0
    return pk
pl = b.copy(); yy, xx = np.ogrid[-24:25, -24:25]; pl[5000 - 24:5025, 3200 - 24:3225][(yy ** 2 + xx ** 2) < 576] *= 1.5
say('control, disc of 24 px at (3200, 5000), light x 1.5: found at rank %s' % next((k + 1 for k, p in enumerate(stat(pl, 14, 'control')) if abs(p[0] - 3200) < 60 and abs(p[1] - 5000) < 60), 'none'))
P = stat(b, 14, 'every second against every')
for k, p in enumerate(P): say('   worst %2d: (%d, %d) change %.3f, level %.3f' % (k + 1, *p))
br = (a.max(-1) > 1.0)
for c, n in enumerate('RGB'):
    q = a[..., c] > 1; say('px with %s over 1.0: every %d, every second %d; ratio there median %.3f, 1 %% %.3f, 10 %% %.3f, 90 %% %.3f' % (n, q.sum(), (b[..., c] > 1).sum(), *np.percentile(b[..., c][q] / a[..., c][q], [50, 1, 10, 90])))
def pic(t, g):
    v = np.clip(t * g, 0, 1); v = np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055); return Image.fromarray((v * 255 + .5).astype(np.uint8))
n = 200; im = Image.new('RGB', (6 * (n * 2 + 8), 2 * (n + 18)))
im = Image.new('RGB', (3 * (4 * n + 16), 4 * (n + 18))); d = ImageDraw.Draw(im)
for k, p in enumerate(P[:12]):
    x, y = min(max(p[0] - n // 2, 0), 9504 - n), min(max(p[1] - n // 2, 0), 6336 - n); X, Y = (k % 3) * (4 * n + 16), k // 3 * (n + 18)
    for q, (t, g, lb) in enumerate(((a, 1.5, 'every'), (b, 1.5, 'every second'), (a, .15, 'every, 10x darker'), (b, .15, 'every second'))):
        im.paste(pic(t[y:y + n, x:x + n], g), (X + q * (n + 2), Y + 18)); d.text((X + q * (n + 2) + 2, Y + 3), '%s %d,%d' % (lb, x, y) if q == 0 else lb, fill=(255, 255, 255))
im.save(out / 'rungs-worst.png'); open(sys.argv[3], 'w', newline='\n').write('\n'.join(L) + '\n')
