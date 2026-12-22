"""python four.py OUT.png <scan folder> x y size scale white label=master... : native crops, light over `white`, sRGB coded, clipped.
First panel: the raws by refscan.py's reference (half size, enlarged), its colours fitted to the first master in this crop.
Prints each master's light over the raws in the crop by brightness class (camera green, both smoothed 4 px)."""
import sys, pathlib, cv2, numpy as np, tifffile
from PIL import Image, ImageDraw, ImageFont
from prof import C
out, sc, x, y, n, s, wh = sys.argv[1:8]; x, y, n, s, wh = int(x), int(y), int(n) // 2 * 2, int(s), float(wh); x0, y0 = (x - n // 2) // 2 * 2, (y - n // 2) // 2 * 2
it = [a.split('=', 1) for a in sys.argv[8:]]; M = [np.asarray(tifffile.memmap(f, mode='r')[y0:y0+n, x0:x0+n]).astype(float) for _, f in it]
ref = np.load(pathlib.Path(sc) / 'refc.npy', mmap_mode='r')[:, y0//2:(y0+n)//2, x0//2:(x0+n)//2].astype(float).transpose(1, 2, 0)
h = lambda a: a.reshape(n//2, 2, n//2, 2, -1).mean((1, 3)); G = lambda a: cv2.GaussianBlur(a, (0, 0), 2)
r = G(ref); d = h(M[0]); k = (r[..., 1] > .02) & (r[..., 1] < .7); k = k if k.sum() > 300 else r[..., 1] > 0
A = np.linalg.lstsq(ref[k], d[k], rcond=None)[0]; pic = np.clip(ref @ A, 0, None).repeat(2, 0).repeat(2, 1)
print(pathlib.Path(out).name, 'classes', *('%g-%g' % c for c in ((.5, .75), (.75, 1), (1, 1.5), (1.5, 2.5), (2.5, 5), (5, 99))))
for (l, _), m in zip(it, M):
    g = G(h(m @ C.T)[..., 1]); g = g * 1.0; print('  %-10s' % l, *('%.3f' % (np.median(g[c] / r[..., 1][c])) if (c := (r[..., 1] >= a) & (r[..., 1] < b)).sum() > 30 else '  -  ' for a, b in ((.5, .75), (.75, 1), (1, 1.5), (1.5, 2.5), (2.5, 5), (5, 99))))
P = [('raws', pic)] + [(l, m) for (l, _), m in zip(it, M)]; sh = Image.new('RGB', (len(P) * (n * s + 6), n * s + 20), (40, 40, 40)); dr = ImageDraw.Draw(sh)
for i, (l, v) in enumerate(P):
    v = np.clip(v / wh, 0, 1); v = np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055); sh.paste(Image.fromarray((v * 255 + .5).astype(np.uint8)).resize((n * s, n * s), 0), (i * (n * s + 6), 20)); dr.text((i * (n * s + 6) + 3, 3), l, (230, 230, 230), font=ImageFont.load_default(13))
sh.save(out)
