import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# plant4.py: second read, plants of my own on a copy of the chosen merge
import numpy as np, cv2, tifffile, shutil, pathlib, hashlib, json
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-unset'); d = pathlib.Path('G:/strehl-work/tb-review-finish/plant-4'); d.mkdir(exist_ok=True)
for n in ('master.tiff', 'result.depth.tif'): shutil.copyfile(src / n, d / n)
m = tifffile.memmap(d / 'master.tiff', mode='r+'); top = np.asarray(Image.open(r'C:\strehl-scratch\impl\wt\tb-review-finish\finishes\green-scarab-a2\chosen\outline.png'))
def rect(x0, y0, x1, y1): return np.rot90(m[x0:x1, 9503 - y1 + 1:9503 - y0 + 1], 1)
g = np.array([.0003, .0012, .0022], np.float32)
rect(1670, 3436, 1727, 3492)[:] = g                                                  # a hair at the side of the wing case is gone: none of the four
rect(3965, 4965, 4035, 5035)[:] = g                                                  # a hole of 70 px in the middle of the wing case
v = rect(2256, 528, 2476, 748); v[top[528:748, 2256:2476] > 0] *= .125               # the end of a claw, three stops darker
v = rect(1801, 1992, 1806, 1997); l = np.median(rect(1780, 1970, 1830, 2020), (0, 1)); print('source 5', l); v[:] = l * [6, 1, 1]     # a red speck of 5 px in the source of crumb 5
v = rect(4412, 806, 4436, 810); l = np.median(rect(4400, 760, 4450, 810), (0, 1)); print('source 1', l); v[:] = l * [8, 1, 1] + [.004, 0, 0]   # a red bar 3 px outside the box of source 1
v = rect(2977, 3977, 3023, 4023); v[:] = np.roll(v.copy(), 5, 1)                     # inside: 46 px of drawing moved by 5 px
m.flush(); del m; h = hashlib.sha256()
with open(d / 'master.tiff', 'rb') as f:
    while p := f.read(1 << 24): h.update(p)
(d / 'master.tiff.made.toml').write_text(f'picture_sha256 = "{h.hexdigest()}"\nmarks = ["A PLANT"]\nowed = ["a plant of the reviewer"]\n')
json.dump({"merge": str(d / 'master.tiff'), "out": "G:/strehl-work/tb-review-finish/out/rp4/again.tif"}, open('rp4.json', 'w')); print('ready')
