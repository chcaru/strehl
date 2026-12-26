"""Over a whole master: do red and blue of a glint lie on its green, and does the offset go with the place in the frame?
    python -B colours.py <subject>
As rims.py (camera colours, glints over .02 of full scale, half-height region 6 to 400 px). Prints the middle offset, a plane fitted by
the middle of repeated cuts (shift and scale against the frame's centre), and the middles in 3 x 3 fields of the frame.
Control: the same glints with red resampled by 0.3 px to the right."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from false import *

yy, xx = np.mgrid[-16:17, -16:17]


def off(a, m):
    ring = (cv2.dilate(m.astype(np.uint8), np.ones((5, 5))) > 0) & ~m
    v = np.clip(a - np.median(a[ring], 0), 0, None) * m[..., None]
    t = np.maximum(v.sum((0, 1)), 1e-9)
    x, y = (v * xx[..., None]).sum((0, 1)) / t, (v * yy[..., None]).sum((0, 1)) / t
    return x[0] - x[1], y[0] - y[1], x[2] - x[1], y[2] - y[1]


def glints(s, low=.02):
    inv = np.linalg.inv(np.array(mat.MATRIX[s if s in mat.MATRIX else 'beetle'], 'f4').T).astype('f4')
    out = []
    for y0 in range(60, 8600, 800):
        a = mat.linear(s, 0, y0 - 40, 6336, 880) @ inv
        g = cv2.GaussianBlur(a[..., 1], (0, 0), .8)
        top = (g == cv2.dilate(g, np.ones((25, 25)))) & (g > low)
        for i, j in np.argwhere(top[40:-40, 60:-60]) + (40, 60):
            c = g[i - 16:i + 17, j - 16:j + 17]
            n, tag = cv2.connectedComponents((c >= c[16, 16] / 2).astype(np.uint8), connectivity=4)
            m = tag == tag[16, 16]
            if not 6 <= m.sum() <= 400 or m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any():
                continue
            m = cv2.dilate(m.astype(np.uint8), np.ones((7, 7))) > 0
            q = a[i - 16:i + 17, j - 16:j + 17]
            r = q.copy()
            r[:, 1:, 0] = .7 * q[:, 1:, 0] + .3 * q[:, :-1, 0]
            w = q[m].mean(0) @ np.array(mat.MATRIX[s if s in mat.MATRIX else 'beetle'], 'f4').T
            w = lab(np.clip(w, 0, None) * .3 / max(float(light(w)), 1e-6))
            out.append((j, i + y0 - 40, c[16, 16], *off(q, m), *off(r, m)[:2], np.hypot(w[1], w[2])))
    return np.array(out)


def fit(P, v):
    A = np.c_[np.ones(len(P)), (P[:, 0] - 3168) / 1000, (P[:, 1] - 4752) / 1000]
    ok = np.ones(len(P), bool)
    for _ in range(6):
        k = np.linalg.lstsq(A[ok], v[ok], rcond=None)[0]
        r = abs(v - A @ k)
        ok = r < 2.5 * np.median(r)
    return k


if __name__ == '__main__':
    mat.guard(1.6)
    s = sys.argv[1]
    G_ = glints(s)
    np.save(OUT / f'colours-{s}.npy', G_)
    print(s, len(G_), 'glints')
    pale = G_[G_[:, 9] < 5]
    print('  pale glints only (mean colour within 5 of white), so no scale\'s own colour: %d; red - green x %+.3f y %+.3f; blue - green x %+.3f y %+.3f (+- %.3f)' % (len(pale), *np.median(pale[:, 3:7], 0), 1.85 * np.median(abs(pale[:, 3] - np.median(pale[:, 3]))) / max(len(pale), 1)**.5))
    for n, c in (('red - green', 3), ('blue - green', 5), ('red moved .3', 7)):
        kx, ky = fit(G_, G_[:, c]), fit(G_, G_[:, c + 1])
        e = 1.25 * np.median(abs(G_[:, c] - np.median(G_[:, c]))) * 1.48 / len(G_)**.5
        print('  %-13s middle x %+.3f y %+.3f (+- %.3f) | shift at the centre x %+.3f y %+.3f; for each 1,000 px outward x %+.3f y %+.3f' % (n, *np.median(G_[:, c:c + 2], 0), e, kx[0], ky[0], kx[1], ky[2]))
        if c < 7:
            for row in range(3):
                print('      ' + '   '.join('%+.2f %+.2f (%d)' % (*(np.median(q, 0) if len(q) > 9 else (np.nan, np.nan)), len(q)) for q in [G_[(G_[:, 0] // 2112 == col) & (G_[:, 1] // 3168 == row)][:, c:c + 2] for col in range(3)]))
