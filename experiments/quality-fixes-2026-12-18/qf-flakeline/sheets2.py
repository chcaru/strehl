"""python sheets2.py OUT.png raws.npz|- place x y size scale white label=master.tiff|raw:plane ...   one display transform: light over `white`, sRGB coded, clipped."""
import sys, numpy as np, tifffile
from PIL import Image, ImageDraw, ImageFont
from prof import C
out, rz, n_, x, y, n, s, wh = sys.argv[1:9]; x, y, n, s, wh = int(x), int(y), int(n), int(s), float(wh); x0, y0 = x - n // 2, y - n // 2
R = None
if rz != '-':
    from raws2 import Raws
    R = Raws(rz)
it = [a.split('=', 1) for a in sys.argv[9:]]; per = min(4, len(it)); P = n * s + 6; M = lambda f: np.asarray(tifffile.memmap(f, mode='r')[y0:y0+n, x0:x0+n]).astype(float)
ref = M(next(f for _, f in it if not f.startswith('raw'))) @ C.T
sh = Image.new('RGB', (per * P, -(-len(it) // per) * (n * s + 24)), (40, 40, 40)); dr = ImageDraw.Draw(sh); ft = ImageFont.load_default(13)
for i, (l, f) in enumerate(it):
    if f.startswith('raw'):
        a = R.gather(n_, 'short', int(f.split(':')[1]), x0, y0, n, n)[0]; k = (a[..., 1] > .05) & (a[..., 1] < .7) & (ref.min(-1) > .01); w = np.array([np.median(ref[k][:, c] / np.maximum(a[k][:, c], 1e-4)) for c in range(3)]); v = a * (w / w[1]) @ np.linalg.inv(C).T
    else: v = M(f)
    v = np.clip(v / wh, 0, 1); v = np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055); im = Image.fromarray((v * 255 + .5).astype(np.uint8)).resize((n * s, n * s), Image.NEAREST); a, b = i % per * P, i // per * (n * s + 24); sh.paste(im, (a, b + 20)); dr.text((a + 3, b + 3), l, (230, 230, 230), font=ft)
sh.save(out); print(out, 'origin', x0, y0)
