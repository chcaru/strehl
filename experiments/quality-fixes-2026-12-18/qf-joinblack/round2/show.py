"""Crops of folds at the review's four places and round 1's, dark and bright, native and 3x doubled.
    python -B show.py <out folder> <name>=<light.npy|engine:<window>> ... [-- x,y ...]"""
from PIL import Image, ImageDraw

from merge import *
import win

args = sys.argv[1:]
places = [(4263, 5029), (4100, 4904), (4595, 4212), (3835, 5157), (4500, 4720), (4140, 4500), (3860, 5318), (4628, 5200)]
if '--' in args:
    i = args.index('--')
    args, places = args[:i], [tuple(map(int, a.split(','))) for a in args[i + 1:]]
out = pathlib.Path(args[0])
out.mkdir(parents=True, exist_ok=True)
M = np.array([[18.3, -2.05, -.32], [-2.16, 11.12, -2.68], [-3.46, -8.2, 24.77]]) * 1e-5


def laid(v):
    a = np.empty((2 * v.shape[1], 2 * v.shape[2], 3), '<f4')
    for p, (dx, dy, c) in zip(v, win.SITES):
        a[dy::2, dx::2, c] = p
    return np.rot90(a)


A = {k: laid(engine(f[7:]) if f.startswith('engine:') else np.load(f)) for k, f in (a.split('=') for a in args[1:])}
HALF = 48
for x, y in places:
    rows = []
    for word, gain, top in (('dark: the glints\' own light', .22, 1.), ('bright', 2.6, 1.)):
        row = []
        for n, a in A.items():
            i, j = y - CORNER[1], x - CORNER[0]
            v = np.clip(np.maximum(a[i - HALF:i + HALF, j - HALF:j + HALF] @ M, 0) * gain, 0, top) ** (1 / 2.2)
            im = Image.fromarray((v * 255 + .5).astype('u1'))
            tile = Image.new('RGB', (6 * HALF + 4, 8 * HALF + 20), (40, 40, 40))
            tile.paste(im, (2, 14))
            tile.paste(im.resize((6 * HALF, 6 * HALF), Image.NEAREST), (2, 16 + 2 * HALF))
            ImageDraw.Draw(tile).text((2 * HALF + 8, 16), '%s\n%d,%d\n%s' % (n, x, y, word), fill=(230, 230, 230))
            row.append(np.array(tile))
        rows.append(np.concatenate(row, 1))
    Image.fromarray(np.concatenate(rows, 0)).save(out / ('%d-%d.png' % (x, y)), optimize=True)
