"""Seven made shots out of a finished picture of an animal that peek was not tuned on, for peek-probe.py to read by name.

    python unseen-probe.py <the folder that peek-probe.py is given> NAME PICTURE [x0,y0,x1,y1 or whole [BLUR]]

Not a capture. Every pixel of the picture becomes one block of the sensor (red, green, green, blue), with a ground of 8 counts
that is brighter on one side, light as on the owner's stacks, and noise. A dome of depth lies over the outline, and each shot
is blurred by its distance from it. What the picture's JPEG left on the ground is cleared. The bench's own reader (`shots._small`) then makes the cells, as from real shots.
"""
import pathlib, pickle, sys
import cv2
import numpy as np
from scipy import ndimage as nd
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
from bench import shots                                     # noqa: E402

room, name, picture = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
a = cv2.imread(picture)[..., ::-1].astype(np.float32) / 255
blur = float(sys.argv[5]) if len(sys.argv) > 5 else 14.      # pixels of the picture, from the back to the feet
if len(sys.argv) > 4 and sys.argv[4] != 'whole':
    x0, y0, x1, y1 = map(int, sys.argv[4].split(','))
    a = a[y0:y1, x0:x1]
a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
h, w = a.shape[:2]
skin = nd.binary_closing(nd.binary_opening(cv2.GaussianBlur(a.max(2), (0, 0), 4) > .004, iterations=3), iterations=6)
clear = cv2.medianBlur((a.max(2) > .008).astype(np.uint8), 5)              # a JPEG has noise of its own beside every edge
a *= nd.binary_fill_holes(nd.binary_dilation(clear, iterations=2))[..., None]
wb = np.array([1.78, 1., 2.57], np.float32)
a = a / wb * 3000 / np.percentile(a[..., 1][skin], 90)
a += 8 + 5 * np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
high = cv2.GaussianBlur(np.sqrt(nd.distance_transform_edt(np.pad(skin, 1))[1:-1, 1:-1]).astype(np.float32), (0, 0), 12)
high = high / high.max() * .8 + .1                          # 0.1 at the ground and the feet, 0.9 on the back
steps = (0, 1, 2, 4, 7, 11)                                 # blurs, in pixels of the picture
soft = [a] + [cv2.GaussianBlur(a, (0, 0), s) for s in steps[1:]]
rng, white, dark, slope, out = np.random.default_rng(11), 14848, 6., .3, []
note = {'black': 512, 'white': 512 + white, 'noise': [(dark, slope)] * 4}
cell = 2 * max(2, round(2 * max(w, h) / shots.WIDE / 2))
for z in np.linspace(0, 1, 7):
    s = blur * np.abs(high - z)
    k = np.clip(np.searchsorted(steps, s) - 1, 0, len(steps) - 2)
    lo, hi = np.take(steps, k), np.take(steps, k + 1)
    t = np.clip((s - lo) / (hi - lo), 0, 1)[..., None]
    pile = np.stack(soft)
    i, j = np.indices(s.shape)
    b = pile[k, i, j] * (1 - t) + pile[k + 1, i, j] * t
    raw = np.empty((2 * h, 2 * w), np.float32)
    raw[::2, ::2], raw[::2, 1::2], raw[1::2, ::2], raw[1::2, 1::2] = b[..., 0], b[..., 1], b[..., 1], b[..., 2]
    raw = raw + rng.normal(size=raw.shape).astype(np.float32) * np.sqrt(dark + slope * raw)
    out.append(shots._small(np.clip(np.rint(raw + 512), 0, 512 + white).astype(np.uint16), note, cell, 0))
light, detail, burnt = (np.array([o[q] for o in out]) for q in range(3))
s = shots.Shots(light, detail, burnt, list(range(7)), 7, cell, (2 * w, 2 * h), white, wb)
room.mkdir(exist_ok=True, parents=True)
(room / f'{name}.pickle').write_bytes(pickle.dumps(s.__dict__))
on = cv2.resize(skin.astype(np.uint8), light.shape[1:3][::-1], interpolation=cv2.INTER_NEAREST) > 0
best = detail.max(0)
print(f'{name}: {w} x {h} pixels, cells {light.shape[1:3]}; detail on the ground {np.percentile(best[~on], [50, 99]).round(2) if (~on).any() else "none"}, '
      f'on the animal {np.percentile(best[on], [5, 50, 90]).round(2)}; light on it {np.percentile(light[..., 1].max(0)[on], [10, 50, 90]).round()}')
