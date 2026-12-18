"""Is the 'collar' beside the outline glow or dim in-focus structure? Native crops of the render's own
picture with a x16 lift, and the lane's finest focus evidence (sigma 0.7, contrast >= 65) on the same
pixels. usage: python collar.py <tag> <npz> <k> <x> <y> <size> <out.png>"""
import sys, numpy as np, cv2, tifffile
from scipy.ndimage import map_coordinates
tag, npz, k = sys.argv[1], sys.argv[2], float(sys.argv[3])
x, y, s = (int(v) for v in sys.argv[4:7]); out = sys.argv[7]
r = tifffile.imread(rf"C:/strehl-scratch/impl/qh-atlas/r/{tag}/result.tiff")
H, W = r.shape[0] // 2, r.shape[1] // 2
c = r[y:y + s, x:x + s]
del r
a = np.clip(c / 257, 0, 255).astype(np.uint8)[..., ::-1]
lift = np.clip(c.astype(np.float32) / 257 * 16, 0, 255).astype(np.uint8)[..., ::-1]
f = np.load(npz); con = f["con"]
yy, xx = np.mgrid[y:y + s, x:x + s].astype(np.float32) / 2.0
ry, rx = H / 2 + k * (yy - H / 2), W / 2 + k * (xx - W / 2)
cm = map_coordinates(con, [ry, rx], order=0)
ev = np.zeros_like(a); ev[..., 1] = np.where(cm >= 65, 255, 0); ev[..., 2] = np.where(cm >= 65, 255, 0)
ev = (0.5 * lift + 0.5 * ev).astype(np.uint8)
g = np.full((s, 4, 3), 96, np.uint8)
cv2.imwrite(out, np.concatenate([a, g, lift, g, ev], 1))
