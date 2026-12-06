# python e14-witness.py <scratch with hl/ cube> <render result.tiff>
"""One-frame witness for the stripe crop: through-focus sharpness of the sheen and of the stripe's
textured edge in the short frames, then luminance crops (render and the frames at each peak) under
one display transform: linear luminance scaled so its 50th percentile in the crop matches, then
the sRGB curve."""
import json, pathlib, sys
import numpy as np, tifffile
from PIL import Image
from scipy import ndimage
E = pathlib.Path(sys.argv[1])
X, Y, S = 4042, 2651, 400
m = json.loads((E / 'hl/meta.json').read_text())
c = np.load(E / 'hl/cube.npy', mmap_mode='r')
black = m['black'][0]
r = tifffile.imread(sys.argv[2])[Y:Y + S, X:X + S].astype(np.float32) / 65535
rl = np.where(r <= 0.04045, r / 12.92, ((r + 0.055) / 1.055) ** 2.4) @ np.array([0.2126, 0.7152, 0.0722])
sheen = ndimage.zoom(rl, 0.5, order=1) > np.percentile(rl, 97)          # the brightest 3 % of the crop
sheen = ndimage.binary_erosion(sheen, iterations=2)
edge = ~ndimage.binary_dilation(sheen, iterations=10)
def bin2(f):
    return f.reshape(S // 2, 2, S // 2, 2).sum((1, 3))
rows = []
for i in range(len(m['frames'])):
    f = bin2(np.asarray(c[i, Y:Y + S, X:X + S]).astype(np.float32) - black)
    band = ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)
    e_sheen = float((band[sheen] ** 2).mean() / max(f[sheen].mean(), 1) ** 2)
    e_edge = float((band[edge] ** 2).mean() / max(f[edge].mean(), 1) ** 2)
    rows.append((m['frames'][i]['plane'], m['frames'][i]['focus'], e_sheen, e_edge))
rows = np.array(rows)
i_sheen, i_edge = int(np.argmax(rows[:, 2])), int(np.argmax(rows[:, 3]))
print('sheen sites', int(sheen.sum()), 'peak at plane', int(rows[i_sheen, 0]), 'focus', int(rows[i_sheen, 1]))
print('texture away from the sheen: peak at plane', int(rows[i_edge, 0]), 'focus', int(rows[i_edge, 1]))
for k in range(max(0, min(i_sheen, i_edge) - 3), min(len(rows), max(i_sheen, i_edge) + 4)):
    print('  plane %3d focus %d  sheen %.4f  texture %.4f' % tuple(rows[k]))
def show(lin, ref, name):
    lin = lin * (np.percentile(ref, 50) / max(np.percentile(lin, 50), 1e-9))
    lin = np.clip(lin, 0, 1)
    v = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    Image.fromarray((v * 255 + 0.5).astype(np.uint8)).resize((S, S), Image.NEAREST).save(E / name)
show(rl, rl, 'w-render.png')
for tag, i in (('sheen', i_sheen), ('texture', i_edge)):
    f = bin2(np.asarray(c[i, Y:Y + S, X:X + S]).astype(np.float32) - black)
    show(f, ndimage.zoom(rl, 0.5, order=1), f'w-frame-{tag}.png')
