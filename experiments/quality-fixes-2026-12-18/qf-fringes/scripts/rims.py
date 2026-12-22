"""qf-fringes: what a colour's rims are made of, by tile. python -I rims.py name=<master> ... | python -I rims.py --control <master>
In camera colour, each tile's red (and blue) in the rim band is fitted by its green: a gain, a displacement (gradient) and
a softness (Laplacian; s = half the difference of the two blurs' variances, px^2). A displaced colour gives a rim of one
colour on one side of a bright thing and the opposite colour on the other; a softer colour gives the same rim all round.
Printed: each part's share of the colour's own power in the band, over the sharper half of the lit tiles."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import cv2, numpy as np, fr
T = fr.T; K = fr._w ** 2


def parts(g, c):
    gx, gy = (cv2.Sobel(g, cv2.CV_32F, *o, ksize=1, scale=.5) for o in ((1, 0), (0, 1))); lap = cv2.Laplacian(g, cv2.CV_32F, ksize=1)
    A = np.stack([g, gx, gy, lap], -1).reshape(-1, 4) * np.sqrt(K).reshape(-1, 1); v = (c * np.sqrt(K)).ravel()
    f = np.linalg.lstsq(A.T @ A, A.T @ v, rcond=None)[0]; p = float(v @ v) or 1e-30; k = f[0] or 1e-9
    e = v - A @ f
    return [-f[1] / k, -f[2] / k, f[3] / k, *(float(((A[:, i] * f[i]).sum(1) ** 2).sum()) / p for i in ([1, 2], [3])), float(e @ e) / p, k]


def run(rgb, name, q=50):
    b = [fr.band(rgb[..., c]) for c in range(3)]; g = rgb[..., 1]; dark = np.percentile(g[::8, ::8], 60); R = []
    for y in range(0, rgb.shape[0] - T + 1, T):
        for x in range(0, rgb.shape[1] - T + 1, T):
            s = np.s_[y:y + T, x:x + T]; m = g[s].mean()
            if m >= dark: R.append([x + 128, y + 128, b[1][s].std() * m, *parts(b[1][s], b[0][s]), *parts(b[1][s], b[2][s])])
    R = np.array(R); R = R[R[:, 2] >= np.percentile(R[:, 2], q)]
    for o, c in ((3, 'red'), (10, 'blue')):
        z = np.hypot(R[:, o], R[:, o + 1]); print('%-14s %-4s %3d tiles: displaced %.2f px median, %.2f at 90 %%; softness s %+.2f px^2 median (%+.2f to %+.2f); share of its power: displacement %4.1f %% median, %4.1f at 90; softness %4.1f, %4.1f; not green at all %4.1f, %4.1f'
              % (name, c, len(R), np.median(z), np.percentile(z, 90), *np.percentile(R[:, o + 2], [50, 10, 90]), *(100 * np.percentile(R[:, o + i], w) for i in (3, 4, 5) for w in (50, 90))), flush=True)
    return R


if __name__ == '__main__':
    if sys.argv[1] == '--control':
        g = np.maximum(fr.cam(fr.master(sys.argv[2]))[..., 1], 0); B = lambda s: cv2.GaussianBlur(g, (0, 0), s); r3 = cv2.warpAffine(g, np.float64([[1, 0, .5], [0, 1, 0]]), g.shape[::-1], flags=cv2.INTER_LANCZOS4)
        print('plants: red moved 0.5 px right (blue: softer by sigma 1, s 0.5); red the same picture turned round (blue: a copy)')
        run(np.dstack([.5 * r3, g, .8 * B(1)]), 'plant 1'); run(np.dstack([g[::-1, ::-1], g, g]), 'plant 2')
    for a in sys.argv[1:]:
        if '=' in a: n, p = a.split('=', 1); np.save('C:/strehl-scratch/impl/qf-fringes/out/rims-%s.npy' % n, run(fr.cam(fr.master(p)), n))
