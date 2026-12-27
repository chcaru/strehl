import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, cv2, tifffile, shutil, pathlib, hashlib, json
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
which = sys.argv[1]; src = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-unset'); d = pathlib.Path('G:/strehl-work/tb-review-finish/plant-' + which); d.mkdir(exist_ok=True)
for n in ('master.tiff', 'result.depth.tif'): shutil.copyfile(src / n, d / n)
m = tifffile.memmap(d / 'master.tiff', mode='r+'); top = np.asarray(Image.open(r'C:\strehl-scratch\impl\wt\tb-review-finish\finishes\green-scarab-a2\chosen\outline.png'))
def box(x, y, r):                                   # a view of upright px as [row, column]
    return np.rot90(m[x - r:x + r, 9503 - (y + r) + 1:9503 - (y - r) + 1], 1)
def disc(r, R, dx=0, dy=0): y, x = np.mgrid[-R:R, -R:R]; return (x - dx) ** 2 + (y - dy) ** 2 <= r * r
b = box(4595, 977, 10); assert np.allclose(b[5, 5], m[4590, 9503 - 972])
def edge(y, x0, step):                              # the first ground px of a row from inside
    x = x0
    while top[y, x] > 8: x += step
    return x
if which == '1':
    v = box(1911, 2030, 8); print('fill light before', v[8, 8]); v[disc(6, 8)] *= .8
    v = box(3000, 4500, 24); v[disc(20, 24)] *= 1.3
    e = edge(4300, 4300, 1); print('edge at', e); v = box(e - 6, 4300, 20); v[disc(3, 20)] *= 1.5
if which == '2':
    v = box(3670, 1546, 70); v[:] = np.roll(v.copy(), 2, 1)                                        # a: moved by 2 px
    v = box(1182 - 24, 6040 - 72, 20); l = np.median(v, (0, 1)); print('source light', l); v[18:22, 6:34] = l * [8, 1, 1] + [.004, 0, 0]   # b: a red bar in a source
    v = box(2366, 638, 110); g = np.array([.0003, .0012, .0022], np.float32); k = top[638 - 110:638 + 110, 2366 - 110:2366 + 110] > 0; print('tip px', k.sum()); v[cv2.dilate(k.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0] = g      # c: the tip of a claw is gone
    v = box(4776, 6822, 45); k = top[6822 - 45:6822 + 45, 4776 - 45:4776 + 45]; v[(k > 0) & (cv2.boxFilter((k > 200).astype(np.float32), -1, (15, 15)) < .6)] = g        # d: a hair is gone
    for x, y in ((3509 + 170, 1367 + 60), (4472 + 90, 783 + 90), (5127 - 60, 6232 - 150)): v = box(x, y, 16); q = disc(9, 16); print('skin', x, y, np.median(v, (0, 1))); v[q] = np.maximum(v[q], [.045, .05, .045])     # e: something pale
    v = box(4157 + 22, 2211 + 8, 30); q = disc(20, 30); v[q] = np.maximum(v[q], [.045, .05, .045])   # f: a crumb that grew
    e = edge(4300, 4300, 1); y, x = np.mgrid[-60:60, -60:60]; box(e + 14, 4300, 60)[:] += (np.exp(-(x*x + y*y) / 2 / 15**2)[..., None] * [.012, .012, .004]).astype(np.float32); print('glow at', e + 14, 4300)     # g: soft light at the outline
    e2 = edge(4700, 4300, 1); y, x = np.mgrid[-20:20, -20:20]; box(e2 + 8, 4700, 20)[:] += (np.exp(-(x*x + y*y) / 2 / 3**2)[..., None] * [.1, .08, .01]).astype(np.float32); print('spot at', e2 + 8, 4700)
m.flush(); del m
h = hashlib.sha256()
with open(d / 'master.tiff', 'rb') as f:
    while p := f.read(1 << 24): h.update(p)
(d / 'master.tiff.made.toml').write_text(f'picture_sha256 = "{h.hexdigest()}"\nmarks = ["A PLANT"]\nowed = ["a plant of the reviewer"]\n')
json.dump({"merge": str(d / 'master.tiff'), "out": f"G:/strehl-work/tb-review-finish/out/p{which}/again.tif"}, open(f'p{which}.json', 'w')); print('ready')
