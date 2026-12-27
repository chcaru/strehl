import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, cv2, tifffile, gc
from PIL import Image, ImageDraw, ImageFont
F = [('chosen', 'G:/strehl-work/finals-2026-12-26/green-scarab-a2.tif'), ('second read', 'G:/strehl-work/finals-2026-12-26-second-read/green-scarab-a2.tif'), ('remake', 'G:/strehl-work/tb-finish/keep/newer-merge/a2.tif')]
fx, fy = 4595 + 44, 977 - 181; r = 120; near = {}; wide = {}
for n, f in F:
    a = tifffile.imread(f); near[n] = (a[fy-r:fy+r, fx-r:fx+r] >> 8).astype(np.uint8).copy(); wide[n] = (a[fy-200:fy+200, fx-200:fx+200] >> 8).astype(np.uint8).copy(); del a; gc.collect()
np.savez('spot.npz', **{k.replace(' ', '_'): v for k, v in wide.items()})
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 22)
k = 3; W = 2*r*k; im = Image.new('RGB', (3*W + 20, W + 40), (0, 0, 0)); d = ImageDraw.Draw(im)
for i, (n, _) in enumerate(F):
    im.paste(Image.fromarray(cv2.resize(near[n], None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)), (i*(W+10), 40)); d.text((i*(W+10)+8, 8), 'ABC'[i] + '   4595, 977', fill=(200, 200, 200), font=font)
im.save('spot-sheet.png')
im = Image.fromarray(np.hstack([wide[n] for n, _ in F])); im.save('spot-wide.png')
Y = lambda v: v.astype(float)
for n, _ in F: print(n, 'mean of the middle 40 px', Y(near[n])[r-20:r+20, r-20:r+20].mean((0,1)).round(1), 'reddest', Y(near[n])[r-40:r+40, r-40:r+40][..., 0].max())
# merges
for n, m in (('scarab-unset', 'a'), ('scarab-cure3', 'b')):
    q = tifffile.memmap('G:/strehl-work/qf-pitcard/whole/%s/master.tiff' % n, mode='r'); w = np.rot90(np.asarray(q[4595-120:4595+120, 9503-977-120:9503-977+120]), 1); np.save('spot-merge-%s.npy' % m, w)
a, b = (np.load('spot-merge-%s.npy' % m) for m in 'ab'); t = lambda v: (np.clip(v * 14, 0, 1) ** .45 * 255).astype(np.uint8)
Image.fromarray(cv2.resize(np.hstack([t(a), t(b)]), None, fx=3, fy=3, interpolation=0)).save('spot-merges.png')
