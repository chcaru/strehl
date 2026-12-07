# python body-witness.py <E> <warpmap> <witness-<name>.json> <base master> <arm master> <dump prefix>
"""The body between glints, inside the layer's mask, against the single long frame at the crop's
texture focus. witness.py (run on the base render, no global correction) gives the crop, the
frame's offset and the texture peak; this reads the same window of that long frame (2 x 2 binned
luma, black subtracted), scales it to the masters by the median ratio over samples OUTSIDE the mask
(identical in both renders), and compares, on body samples inside the mask (mask >= 0.5, every
image below 2 x the crop's median, eroded 2 px), the mean level of each render over the frame's.
A render whose body near glints is lifted by veil reads above the frame; one whose body is pushed
down (the hull clamp) reads below it."""
import json, pathlib, sys
import numpy as np, tifffile
from scipy import ndimage
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'glints'))
import warpmap as wm

E = pathlib.Path(sys.argv[1])
warp = wm.load(sys.argv[2])
w = json.loads(pathlib.Path(sys.argv[3]).read_text())
A = tifffile.memmap(sys.argv[4])
B = tifffile.memmap(sys.argv[5])
meta = json.loads(open(sys.argv[6] + '.json').read())
mask = np.fromfile(sys.argv[6] + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
X, Y, S, _ = w['crop_xywh']
off = w['offset_px']
plane = w['texture_peak']['plane']
bm = json.loads((E / 'base/meta.json').read_text())
bc = np.load(E / 'base/cube.npy', mmap_mode='r')
j = [f['plane'] for f in bm['frames']].index(plane)
fy, fx = wm.master_to_frame(Y + S / 2, X + S / 2, warp, plane - 1, None)
y0 = int(round(fy + off[0] - S / 2)); y0 -= y0 % 2
x0 = int(round(fx + off[1] - S / 2)); x0 -= x0 % 2
f = np.asarray(bc[j, y0:y0 + S, x0:x0 + S]).astype(np.float32) - bm['black'][0]
f = f.reshape(S // 2, 2, S // 2, 2).mean((1, 3))
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
bin2 = lambda a: a.reshape(S // 2, 2, S // 2, 2).mean((1, 3))
a = bin2(np.asarray(A[Y:Y + S, X:X + S, :3]).astype(np.float32) @ LW)
b = bin2(np.asarray(B[Y:Y + S, X:X + S, :3]).astype(np.float32) @ LW)
m = mask[Y // 2:Y // 2 + S // 2, X // 2:X // 2 + S // 2]
out = ndimage.binary_erosion(m <= 0, iterations=2)
k = float(np.median(a[out]) / np.median(f[out])) if out.sum() > 100 else float(np.median(a) / np.median(f))
f = f * k
med = float(np.median(a))
body = ndimage.binary_erosion((m >= 0.5) & (a < 2 * med) & (b < 2 * med) & (f < 2 * med), iterations=2)
res = {'name': w['name'], 'crop_xywh': w['crop_xywh'], 'frame_plane': plane, 'scale_from_outside': k,
       'outside_samples': int(out.sum()), 'body_samples': int(body.sum())}
if body.sum():
    res['base_over_frame'] = float(a[body].mean() / f[body].mean())
    res['arm_over_frame'] = float(b[body].mean() / f[body].mean())
    res['outside_base_over_frame'] = float(a[out].mean() / f[out].mean())
print(json.dumps(res))
