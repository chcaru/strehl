"""For the file with both changes (scratch out3). x, y are px of the upright merge, arrays begin at row 181. The arrays: the newer final, the candidate without the grid, the placed mended candidate (the third),
the new file, and the shots through the finish; u1 holds each against its TIFF. `grid` and `mend` are the px that each change touches, by the reviewer's own reading of the two masters and of the lane's parts."""
import os; os.environ['ROUND'] = '4' if os.environ.get('ROUND') == '4' else '3'
from base import *
import base
base.CORNER.update(json.loads((R / 'out2/corners.json').read_text())); NEWER, NOGRID, THIRD, BOTH, BEFORE = 'newer', 'nogrid', 'candidate-3', 'both' if ROUND == '3' else 'both-2', 'both'   # ROUND=4: the file after the small round, scratch out4
yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); KERNEL = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32); ff = lambda a: cv2.filter2D(a, cv2.CV_32F, KERNEL); mx = lambda a: cv2.dilate(a, np.ones((3, 3), np.uint8))
def arr(n): return np.load(A / f'out/finished-{n}.npy', mmap_mode='r')
def crop(v, x, y, h): return np.float32(v[y - Y - h:y - Y + h + 1, x - h:x + h + 1]) / 257
def height(v, x, y): return ff(crop(v, x, y, 14))[13:16, 13:16].max((0, 1))
def grid_mask():
    f = O / 'grid.npy'
    if not f.exists():
        import tifffile
        a, b = (np.rot90(tifffile.memmap(p, mode='r'), 1) for p in ('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff', F / 'green-scarab-CANDIDATE-no-grid/merge/master.tiff')); m = np.zeros((9143, 6336), bool)
        for y in range(0, 9143, 256): m[y:y + 256] = (np.array(a[y + Y:y + Y + 256][:len(m[y:y + 256]), :6336]) != np.array(b[y + Y:y + Y + 256][:len(m[y:y + 256]), :6336])).any(-1)
        np.save(f, m)
    return np.load(f)
def tile(cells, words, z=5):
    im = np.hstack([np.pad(np.uint8(np.clip(c, 0, 255)).repeat(z, 0).repeat(z, 1), ((16, 2), (1, 1), (0, 0))) for c in cells]); cv2.putText(im, words, (3, 12), 0, .42, (255,) * 3, 1); return im
def sheet(name, tiles, across=1):
    w = max(t.shape[1] for t in tiles); h = max(t.shape[0] for t in tiles); tiles = [np.pad(t, ((0, h - t.shape[0]), (0, w - t.shape[1]), (0, 0))) for t in tiles]; tiles += [tiles[0] * 0] * (-len(tiles) % across); cv2.imwrite(str(O / f'{name}.png'), np.vstack([np.hstack(tiles[i:i + across]) for i in range(0, len(tiles), across)])[..., ::-1])
