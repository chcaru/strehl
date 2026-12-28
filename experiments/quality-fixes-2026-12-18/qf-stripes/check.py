"""Pass lines 4a to 4d: the candidate against the newer final and its merge.   python check.py"""
from candidate import *
import tifffile
thirty = importlib.util.spec_from_file_location('thirty', pathlib.Path(__file__).with_name('thirty-six.py'))
th = importlib.util.module_from_spec(thirty)
thirty.loader.exec_module(th)
up = lambda f: np.rot90(tifffile.memmap(f, mode='r'), 1)


def reviewers(file):
    """His count over the whole finished file: his lines of `g4.py`, in strips. Cells of 8 px."""
    a = T.ph.opened(pathlib.Path(file))
    q = np.asarray(a[::23, ::23], np.float32)
    white = float(np.percentile(((q / 65535) ** 1.1).mean(-1), 95))
    k, got, (h, w) = np.float32([-1, 2, -1]) / 4, set(), a.shape[:2]
    for y in range(0, h, 512):
        lo, hi = max(y - 8, 0), min(y + 520, h)
        v = ((np.asarray(a[lo:hi], np.float32) / 65535) ** 1.1).mean(-1)
        for ax in (1, 0):
            d = cv2.filter2D(v, -1, k[None] if ax else k[:, None], borderType=cv2.BORDER_REFLECT_101)
            s = np.float32(1 - 2 * (np.arange(v.shape[ax]) % 2))
            A, R_, L = np.abs(cv2.blur(d * (s[None] if ax else s[:, None]), (9, 9))), np.sqrt(np.maximum(cv2.blur(d * d, (9, 9)), 1e-12)), cv2.blur(v, (9, 9))
            i, j = np.nonzero(((A > .02 * L) & (A > .75 * R_) & (L > .12 * white))[4::8, 4::8])
            got |= {(int(x * 8 + 4), int(z * 8 + 4 + lo), ax) for z, x in zip(i, j)}
    return got


if __name__ == '__main__':
    newer = FINISHED['scarab newer'][0]
    n, c = stripes(newer), stripes(TIF, O / 'out/candidate-sheets')
    print('4a: the call, newer', n.count, 'candidate', c.count, [(q['x'], q['y'], q['strength']) for q in c.cells])
    a, b = reviewers(newer), reviewers(TIF)
    print('4a: the reviewer\'s measure, newer', len(a), 'candidate', len(b), sorted(b))
    m = area(json.loads(PLACES.read_text()))
    del n, c
    A, B, out, most = up(MERGES['scarab merge, newer']), up(NEW / 'master.tiff'), 0, 0
    for y in range(0, len(A), 512):
        d = (np.asarray(A[y:y + 512]).view(np.uint32) != np.asarray(B[y:y + 512]).view(np.uint32)).any(-1)
        out += int((d & (m[y:y + 512] == 0)).sum())
        most += int(d.sum())
    print('4b: px of the merge that differ', most, ', outside the new part', out)
    P, Q = T.ph.opened(newer), T.ph.opened(TIF)
    print('    form', P.shape, P.dtype, Q.shape, Q.dtype)
    h, w = P.shape[:2]
    part = np.zeros((h, w), np.uint8)
    part[max(-181, 0):, 44:44 + 6336] = (m[181:181 + h] > 0)[:h, :w - 44]
    off = cv2.distanceTransform(1 - part, cv2.DIST_L2, 5)
    D, x, y = np.zeros((h, w), np.float32), np.zeros((h, w), np.uint16), np.zeros((h, w), np.uint16)
    for r in range(0, h, 512):
        p, q = np.asarray(P[r:r + 512]), np.asarray(Q[r:r + 512])
        D[r:r + 512] = np.abs(p.astype(np.float32) - q).max(2) / 257
        x[r:r + 512], y[r:r + 512] = p.max(2), q.max(2)
    far = off > 12
    print(f'4c: over 12 px from the part {int((far & (D > 0)).sum())} px differ, over 1 of 255: {int((far & (D > 1)).sum())}, the most {D[far].max():.3f}; nearer: {int((~far & (D > 0)).sum())} differ, the most {D[~far].max():.1f}')
    black = (x == 0) & (y > 0)
    animal = cv2.distanceTransform((x <= 8 * 257).astype(np.uint8), cv2.DIST_L2, 5)
    ground = animal > 24
    print(f'4d: black in the newer and lit here {int(black.sum())} px, the most {y[black].max() / 257 if black.any() else 0:.3f} of 255, farthest from the animal {animal[black].max() if black.any() else 0:.1f} px; '
          f'lit there and black here {int(((x > 0) & (y == 0)).sum())}')
    for name, v in (('newer', x), ('candidate', y)):
        print(f'    {name}: lit px on the ground, over 24 px from the animal: {int((ground & (v > 0)).sum())}, the most {v[ground].max() / 257:.2f}')
    v, row = y, int(np.nonzero((ground & (y == 0)).any(1))[0][100])
    v[row, int(np.nonzero(ground[row] & (y[row] == 0))[0][5])] = 257
    print('    with one px planted there:', int((ground & (v > 0)).sum()))
