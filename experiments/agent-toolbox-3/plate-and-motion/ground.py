"""The beetle on a ground other than black, from one stack lit only from the front: python ground.py <out-dir>
What stands behind needs to know what the beetle hides. That is not in this stack; three guesses are shown."""
import sys
sys.path.insert(0, 'C:/strehl-scratch/impl/tb3-plate-and-motion/pylib')
import cv2, numpy as np, tifffile
from PIL import Image
from scipy.ndimage import binary_closing, binary_erosion, binary_fill_holes, gaussian_filter, label
from sheet import decode, encode
from weevil import G, M2P, RUN, join
out = sys.argv[1] + '/'
main = np.load(G + 'plain.npy', mmap_mode='r')
H, W = main.shape[:2]
PAPER = decode(np.array([.93, .915, .88]))
lum = np.empty((H, W), np.float32)
for y in range(0, H, 1024):
    lum[y:y + 1024] = main[y:y + 1024].max(2)
# 1. the light itself: anything brighter than the ground hides it
a1 = np.clip(lum / .004, 0, 1)
# 2. the outline the depth map's sharpness gives, 16 px cells, holes closed
c = tifffile.imread(RUN + 'result.depth.tif', key=1)
cell = join(M2P, np.array([[16., 0, 7.5], [0, 16., 7.5]]))
s = cv2.warpAffine((c > 3).astype(np.float32), cell, (W, H), flags=cv2.INTER_LINEAR)
m = binary_fill_holes(binary_closing(s[::4, ::4] > .5, iterations=8))
a2 = np.clip(cv2.resize(gaussian_filter(m.astype(np.float32), 1.), (W, H), interpolation=cv2.INTER_LINEAR) * 1.6 - .3, 0, 1)
# 3. the light, and inside it whatever is darker: a closed place counts as beetle when it is not exactly 0,
#    which is what the ground key leaves; drawn in from the rim so that the rim stays the light's own
g = gaussian_filter(lum[::2, ::2], 2.)
body = binary_closing(g > .0004, iterations=6)
n, _ = label(~body)
size = np.bincount(n.ravel())
body |= (size < 4000)[n]                                   # pinholes, not the gaps between the legs
n, _ = label(body)
size = np.bincount(n.ravel())
size[0] = 0
body = (size > 3000)[n]
if len(sys.argv) > 2 and sys.argv[2] == 'answered':        # two places were asked about, and are beetle; one is not
    n, _ = label(~body)
    for x, y in ((3780, 1900), (3700, 2680)):
        k = n[y // 2 - 60:y // 2 + 60, x // 2 - 40:x // 2 + 40]
        for v in np.unique(k[k > 0]):
            if (n == v).sum() < 60000:
                body |= n == v
inner = gaussian_filter(binary_erosion(body, iterations=9).astype(np.float32), 2.)
a3 = np.maximum(a1, np.clip(cv2.resize(inner, (W, H)) * 1.5 - .25, 0, 1))
def over(a, box, step=1):
    x, y, w, h = box
    v = np.array(main[y:y + h, x:x + w])
    v = v + PAPER * (1 - a[y:y + h, x:x + w, None])
    if step > 1:
        v = v[:h // step * step, :w // step * step].reshape(h // step, step, w // step, step, 3).mean((1, 3))
    return (encode(v) * 255 + .5).astype(np.uint8)
if len(sys.argv) > 2:
    np.save(G + 'alpha.npy', a3.astype(np.float16))
whole = np.concatenate([over(a, (700, 500, 5900, 9900), 10) for a in (a1, a2, a3)], 1)
Image.fromarray(whole).save(out + 'ground-whole.jpg', quality=88)
for name, (x, y) in dict(antenna=(4400, 2560), claw=(2700, 9300), rim=(4750, 6500)).items():
    b = (x, y, 380, 380)
    black = (encode(np.array(main[y:y + 380, x:x + 380])) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([black] + [over(a, b) for a in (a1, a2, a3)], 1)).save(out + f'ground-{name}-{x}-{y}.png')
