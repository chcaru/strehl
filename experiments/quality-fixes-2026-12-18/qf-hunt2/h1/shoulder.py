"""Blue (and red) light on one side of a bright glint, in the single sharp shots: how much, on which side, and from what brightness on.
    python -B shoulder.py <subject>
Camera colours of one placed plane, before any merge. For each lone top of green (over .1 of the base exposure's full scale): along each of the four
directions, the first px where green has fallen to 15 % of its top or less, and no more than 6 px off. There: (blue - r x green) / top of green, r being
blue over green at the top. 0 = blue ends where green ends; over 0 = blue light goes on past the edge. In percent of the green top; middle of the glints."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from false import *

if __name__ == '__main__':
    mat.guard(1.8)
    s = sys.argv[1]
    E = np.array(mat.energy(s))
    for k in range(len(E)):
        E[k] = cv2.blur(E[k], (3, 3))
    best = E.argmax(0)
    del E
    out = []
    for k in np.unique(best):
        P = mat.plane(s, k) / mat.WHITE
        g = P[..., 1]
        top = (g == cv2.dilate(g, np.ones((9, 9)))) & (g > .1)
        for i, j in np.argwhere(top[10:-10, 10:-10]) + 10:
            if best[min(i // 16, best.shape[0] - 1), min(j // 16, best.shape[1] - 1)] != k:
                continue
            q = P[i - 1:i + 2, j - 1:j + 2].sum((0, 1))
            row = [g[i, j], q[2] / q[1], q[0] / q[1]]
            for di, dj in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                e = (np.nan, np.nan)
                for t in range(1, 7):
                    p = P[i + t * di, j + t * dj]
                    if p[1] <= .15 * g[i, j]:
                        e = ((p[2] - row[1] * p[1]) / g[i, j], (p[0] - row[2] * p[1]) / g[i, j])
                        break
                row += e
            out.append(row)
    A = np.array(out)
    np.save(OUT / f'shoulder-{s}.npy', A)
    print(s, len(A), 'glints; per cent of the green top, at the left, right, upper, lower edge (upright)')
    for lo, hi in ((.1, .3), (.3, .6), (.6, .95), (1.05, 1.6), (1.6, 3), (3, 8), (8, 99)):
        w = (A[:, 0] >= lo) & (A[:, 0] < hi)
        if w.sum() > 9:
            print('  top %5.2f to %5.2f  %5d | blue %5.2f %5.2f %5.2f %5.2f | red %5.2f %5.2f %5.2f %5.2f | blue over 3 %%: left %2.0f %% of them, right %2.0f %%' % (lo, hi, w.sum(), *(100 * np.nanmedian(A[w][:, 3::2], 0)), *(100 * np.nanmedian(A[w][:, 4::2], 0)), 100 * np.nanmean(A[w, 3] > .03), 100 * np.nanmean(A[w, 5] > .03)))
