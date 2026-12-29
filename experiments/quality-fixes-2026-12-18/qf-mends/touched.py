"""Which px each of the two changes touches, and where their reaches meet: python -B touched.py   (kept in out/touched.npz, in the frame of `through`)"""
from both import *                                                              # noqa: F403
from check import every_part, file
REACH = 48


def far(m):
    return cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)


def grid_part():
    """The px at which the merge without the grid differs from the newer merge by a bit, in the frame of `through`."""
    a, b = (np.rot90(tifffile.memmap(f, mode='r'), 1) for f in (MIX / 'master.tiff', NOGRID / 'merge/master.tiff'))
    out = np.zeros(a.shape[:2], bool)
    for y in range(0, len(a), 512):
        out[y:y + 512] = (np.asarray(a[y:y + 512]).view(np.uint32) != np.asarray(b[y:y + 512]).view(np.uint32)).any(-1)
    return out[-Y:]


def touched():
    z = np.load(OUT / 'touched.npz')
    return z['grid'], z['mend'], z['who'], json.loads(str(z['rows']))


if __name__ == '__main__':
    h, w = file('newer').shape[:2]
    grid = grid_part()[:h, :w]
    mend, who, rows = every_part((h, w))
    from choose import LAST
    np.savez_compressed(OUT / 'touched.npz', grid=grid, mend=mend, who=who, rows=json.dumps(rows))
    print('px of the grid change', int(grid.sum()), 'of the mends', int(mend.sum()), 'of both', int((grid & mend).sum()), '; mends', len(rows))
    a, b = far(grid) <= REACH, far(mend) <= REACH
    both = a & b
    print('within reach: grid', int(a.sum()), 'mends', int(b.sum()), 'both', int(both.sum()), 'neither', int((~a & ~b).sum()))
    n, lab, box, mid = cv2.connectedComponentsWithStats(both.astype(np.uint8))
    for i in range(1, n):
        on = lab == i
        near = sorted({(rows[k]['x'], rows[k]['y']) for k in np.unique(who[on]) if k >= 0})
        print('meet', box[i].tolist()[:4], 'from row', -Y, '; px', int(on.sum()), '; touched by both', int((on & grid & mend).sum()), '; mends', near)
