import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import glob, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
F = r'G:\strehl-work\tb-review-wild2\frames'; B = r'G:\strehl-work\tb-wild2\bundle'
pick = {}
for f in sorted(glob.glob(F + r'\[01]*-*.png')):
    n = os.path.basename(f).rsplit('-', 1)[0]; pick.setdefault(n, []).append(f)
tiles = []
for n, v in pick.items():
    v = sorted(v, key=lambda x: int(x[:-4].rsplit('-', 1)[1]))
    for f in (v[1], v[3]): tiles.append((os.path.basename(f), Image.open(f)))
for f in sorted(glob.glob(B + r'\*.jpg')): tiles.append((os.path.basename(f), Image.open(f)))
S = Image.new('RGB', (9 * 260, ((len(tiles) + 8) // 9) * 420))
for i, (n, im) in enumerate(tiles):
    a = np.asarray(im.convert('RGB')).astype(int); g = np.clip(a * 16, 0, 255).astype(np.uint8)
    t = Image.fromarray(g); t.thumbnail((256, 416)); S.paste(t, ((i % 9) * 260, (i // 9) * 420)); print(i, n)
S.save(F + r'\dark16.jpg', quality=90)
