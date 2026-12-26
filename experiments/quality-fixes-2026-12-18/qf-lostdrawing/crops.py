"""Native crops, each doubled `zoom` times, one framing and one display across a row, the sharp plane first. Merges, before the finish: the
sensor's own colours times one white balance and one brightness a row, then a gamma of 2.2. Not Develop: for judging drawing, not colour.
    python -B crops.py <subject> <out.png> <half> <zoom> "arm;arm;..." x,y,plane ...      plane 0: the square's sharp plane from squares.npz"""
import cv2
from common import *
from folds import folder, slug

name, out, half, zoom, arms, *at = sys.argv[1:]
half, zoom, arms, OFF = int(half), int(zoom), arms.split(';'), 256
f, w = folder(name), opened(name).wide
x0, y0, _, _ = corner(w)
z = np.load(f / 'squares.npz')
gain = np.array([2.2, 1., 1.7], 'f4')
rows = []


def put(a, top, text):
    im = np.clip(np.maximum(a, 0) * gain / top, 0, 1) ** (1 / 2.2)
    im = (255 * im[..., ::-1]).round().astype('u1').repeat(zoom, 0).repeat(zoom, 1)
    im = np.pad(im, ((20, 4), (0, 6), (0, 0)))
    cv2.putText(im, text, (2, 14), 0, .42, (255, 255, 255), 1, 16)
    return im


for s in at:
    x, y, p = map(int, s.split(','))
    if not p:
        p = int(w.numbers[z['best'][(y - y0) // 32, (x - x0) // 32]])
    i, j = y - y0 - half, x - x0 - half
    c = np.s_[i:i + 2 * half, j:j + 2 * half]
    plane = np.asarray(w.planes[w.numbers.index(p)])[c]
    top = max(np.percentile(np.maximum(plane, 0) * gain, 99), 60)
    row = [put(plane, top, '%d,%d plane %d' % (x, y, p))]
    for a in arms:
        v = np.load(f / (slug(a) + '.npy'), mmap_mode='r')[i - OFF:i - OFF + 2 * half, j - OFF:j - OFF + 2 * half]
        row.append(put(np.array(v), top, a))
    rows.append(np.hstack(row))
cv2.imwrite(out, np.vstack(rows))
print(out, np.vstack(rows).shape)
