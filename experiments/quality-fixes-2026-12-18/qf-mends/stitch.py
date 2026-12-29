"""A stand-in put together from the grid change alone (both.py grid) and the third candidate, to try the checks on and to hold the new file against: python -B stitch.py

Where only one candidate differs from the newer final it is taken. Where both do, the third candidate of this lane inside a mend's mask and the one without the grid outside it."""
from touched import *                                                           # noqa: F403

if __name__ == '__main__':
    old, a, b = (file(q) for q in ('newer', 'grid', 'candidate-3'))
    grid, mend, who, rows = touched()
    out, clash = np.array(b), np.zeros(mend.shape, bool)
    for y in range(0, len(out), 512):
        s = np.s_[y:y + 512]
        p, q, r = (np.asarray(v[s]) for v in (old, a, b))
        da, db = (p != q).any(-1), (p != r).any(-1)
        clash[s] = da & db & (q != r).any(-1)
        take = da & ~(db & mend[s])
        out[s][take] = q[take]
    np.save(OUT / 'finished-stitch.npy', out)
    np.savez_compressed(OUT / 'clash.npz', clash=clash)
    n, lab, box, _ = cv2.connectedComponentsWithStats(cv2.dilate(clash.astype(np.uint8), np.ones((9, 9), np.uint8)))
    print('px that both candidates change, and not alike:', int(clash.sum()), '; in a mend', int((clash & mend).sum()), '; of the grid change', int((clash & grid).sum()))
    for i in range(1, n):
        x, y, w, h, _ = (int(v) for v in box[i])
        on = lab == i
        print('  merge', x, y - Y, w, h, 'px', int((clash & on).sum()), 'mends', [(rows[k]['x'], rows[k]['y']) for k in np.unique(who[on & clash]) if k >= 0])
