"""The scarab's glints that break in the whole cure: are they whole in the bare merge, before the glint layer?   python -B mine.py whole-glint-cause faults-1
Peak and light (green, 15 x 15 px) at each, DN: the kept window's folds beside the two whole masters. Wants PITKEPT and the folds of `faults-1`."""
import tifffile
from common import *
from folds import folder, slug
f, w = folder('faults-1'), opened('faults-1').wide
x0, y0, W, H = corner(w)
BACK = np.linalg.inv(np.load('G:/strehl-work/qf-review-joinblack/r4/matrix-scarab.npy'))
pic = {a: np.load(f / (slug(a) + '.npy'), mmap_mode='r') for a in ('haze', 'pits')}
A = {a: np.rot90(tifffile.memmap(G / 'whole' / ('scarab-' + a) / 'master.tiff', mode='r')) for a in ('unset', 'cure')}
for x, y in ((3171, 1985), (3210, 2121), (3512, 2251), (2756, 1855), (2991, 3499), (3732, 2196), (4259, 2941)):
    i, j = y - y0 - 256, x - x0 - 256
    if not (12 <= i < H - 524 and 12 <= j < W - 524):
        print(x, y, 'outside the folds'); continue
    p = {a: np.asarray(v[i - 12:i + 13, j - 12:j + 13], 'f8') for a, v in pic.items()} | {a: np.asarray(v[y - 12:y + 13, x - 12:x + 13], 'f8') @ BACK for a, v in A.items()}
    print('%d,%d peak ' % (x, y) + ', '.join('%s %.0f' % (a, v[..., 1].max()) for a, v in p.items()) + ' | light ' + ', '.join('%s %.0f' % (a, v[5:20, 5:20, 1].mean()) for a, v in p.items())
          + ' | bare merge, pits over haze %.2f; whole, cure over first %.2f' % (p['pits'][5:20, 5:20, 1].mean() / p['haze'][5:20, 5:20, 1].mean(), p['cure'][5:20, 5:20, 1].mean() / p['unset'][5:20, 5:20, 1].mean()))
