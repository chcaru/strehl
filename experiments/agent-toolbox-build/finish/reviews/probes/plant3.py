import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# the newcomers' merge: the newer merge with two faults that no record names. A: the crumb at 3509,1367 and its ground lie 5 px further right.
# B: a soft yellow lobe beside the rim, near 5215,4700.
import numpy as np, tifffile, shutil, pathlib, hashlib, tomllib, json
src = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-cure3'); d = pathlib.Path('G:/strehl-work/tb-review-finish/news/merges/other')
for n in ('master.tiff', 'result.depth.tif'): shutil.copyfile(src / n, d / n)
m = tifffile.memmap(d / 'master.tiff', mode='r+'); box = lambda x, y, r: np.rot90(m[x - r:x + r, 9503 - (y + r) + 1:9503 - (y - r) + 1], 1)
v = box(3509, 1367, 75); v[:] = np.roll(v.copy(), 5, 1)
y, x = np.mgrid[-60:60, -60:60]; box(5228, 4700, 60)[:] += (np.exp(-(x*x + y*y) / 2 / 12**2)[..., None] * [.012, .010, .002]).astype(np.float32)
m.flush(); del m; h = hashlib.sha256()
with open(d / 'master.tiff', 'rb') as f:
    while p := f.read(1 << 24): h.update(p)
note = next(q for q in tomllib.load(open(r'C:\strehl-scratch\impl\wt\tb-review-finish\finishes\green-scarab-a2\finish.toml', 'rb'))['merge'] if q['sha256'].startswith('b0a1'))
(d / 'master.tiff.made.toml').write_text(f'picture_sha256 = "{h.hexdigest()}"\nmarks = {json.dumps(note["marks"])}\nowed = {json.dumps(note["owed"])}\n', 'utf-8'); print('ready')
