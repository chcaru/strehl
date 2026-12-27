"""Is the new whole master the windows' merge with another restoration, or another merge? python -B kernel.py <new master.tiff>
Fixed, and committed, before any figure existed:
  the kernel    7 x 7, one for each colour of the camera, k(i, j) = k(-i, j) = k(i, -j), so 16 free numbers and no shift; its sum is free
  where         in the root of the light, for there the restoration works; signed, for the light can fall under 0
  the fit       on scarab-3 alone, by least squares of the difference in light (each px by 2 x its root), every 3rd px each way, 256 px off the cut edge; px within 8 px
                of light over 0.6 are left out of the FIT, for the program carries glints round the restoration. The TEST leaves out nothing
  the test      on scarab-2 and scarab-1: 99 % within 0.0005 of the candidate, on both. The same px and the same measure as mix-whole.py's `lie`
  the controls  (a) the new master moved by 0.1 px along x; (b) the fold with `on` alone as the candidate; (b2) that fold in place of the window's, against the new
                master; (c) the cure's master. Each with its own fit. Each must stay over the line on at least one of the two, or the test proves nothing."""
from base import *
import mask as M

FIT, TEST, LINE, R = 'scarab-3', ('scarab-2', 'scarab-1'), 5e-4, 3
BACK = np.linalg.inv(M.CAMERA).astype(np.float32); c = np.s_[256:-256:3, 256:-256:3]
root = lambda v: np.sign(v) * np.sqrt(np.abs(v)); light = lambda r: r * np.abs(r)


def basis(ch):
    """The 16 pictures whose sum, by the 16 numbers, is the picture through a kernel that is the same left and right, up and down."""
    out = []
    for i in range(R + 1):
        for j in range(R + 1):
            k = np.zeros((2 * R + 1, 2 * R + 1), np.float32); k[[R - i, R - i, R + i, R + i], [R - j, R + j, R - j, R + j]] = 1; out.append(cv2.filter2D(ch, -1, k, borderType=cv2.BORDER_REFLECT)[c])
    return np.stack(out, -1)


def moved(v, by=.1):
    f = np.fft.rfftfreq(v.shape[1]).astype(np.float32); return np.stack([np.fft.irfft(np.fft.rfft(v[..., k], axis=1) * np.exp(-2j * np.pi * f * by), n=v.shape[1], axis=1).astype(np.float32) for k in range(3)], -1)


def place(name):
    w = arms.place(name, 256); return (*w.where(0, 0), *w.shape)


def fit(a, b):
    """a: the window's fold; b: the candidate; both whole. Gives [3, 16]."""
    near = cv2.dilate((np.maximum(a, b).max(2) > .6).astype(np.uint8), M.disc(8))[c] > 0; A, B = root(a @ M.CAMERA), root(b @ M.CAMERA)[c]; K = []
    for ch in range(3):
        F = basis(A[..., ch])[~near]; y = B[..., ch][~near]; g = np.maximum(np.abs(y), .02)[:, None]; F, y = (F * g).astype(np.float64), y * g[:, 0]; K.append(np.linalg.solve(F.T @ F, F.T @ y))
    return np.array(K)


def through(a, K):
    A = root(a @ M.CAMERA); return light(np.stack([basis(A[..., ch]) @ K[ch].astype(np.float32) for ch in range(3)], -1)) @ BACK


if __name__ == '__main__':
    new, ask = pathlib.Path(sys.argv[1]), []
    fold = lambda n, arm='both2': np.load(G / 'out' / f'{arm}-{n}.npy')
    whole = lambda f: (lambda n: (lambda x, y, h, w: strip(f, y, x, h, w))(*place(n)))
    say = lambda d: f'99 % {np.quantile(d, .99):.6f}, middle {np.median(d):.6f}, most {d.max():.4f}'
    count = np.array([[(1 if i == 0 else 2) * (1 if j == 0 else 2) for j in range(R + 1)] for i in range(R + 1)]).ravel()
    for what, a, b in (('THE NEW MASTER', fold, whole(new)), ('control a, it moved by 0.1 px', fold, lambda n: moved(whole(new)(n))), ('control b, `on` alone as the candidate', fold, lambda n: fold(n, 'on2')),
                       ('control b2, `on` alone in place of the window\'s fold', lambda n: fold(n, 'on2'), whole(new)), ('control c, the cure\'s master', fold, whole(MASTER['cure']))):
        K = fit(a(FIT), b(FIT)); ok = []; print(f'## {what}: sum of the kernel, red green blue ' + ' '.join(f'{v:.5f}' for v in K @ count) + '; its middle ' + ' '.join(f'{v:.4f}' for v in K[:, 0]), flush=True)
        for n in (FIT, *TEST):
            p, q = a(n), b(n); e = np.abs(through(p, K) - q[c]); before = np.abs(p[c] - q[c]); ok += [np.quantile(e, .99) <= LINE] if n in TEST else []
            print(f'   {n} {"fitted  " if n == FIT else "held out"}: {say(e)} | without a kernel {say(before)}', flush=True)
            if what.startswith('THE'):
                np.save(G / 'out' / f'left-{n}.npy', e.max(2)); lit = q.max(2)[c]; g = (np.maximum(p, q).max(2) > .6).astype(np.uint8); d = cv2.distanceTransform(1 - g, cv2.DIST_L2, 5)[c]
                for l, m in (('glints', d == 0), ('rims, 8 px', (d > 0) & (d <= 8)), ('lit skin', (d > 8) & (lit > .01)), ('dark', (d > 8) & (lit <= .01))):
                    print(f'      {l:<11} {m.mean():6.2%} of the px; over the line {(e.max(2)[m] > LINE).mean():6.2%}, they hold {(e.max(2)[m] > LINE).sum() / max((e.max(2) > LINE).sum(), 1):.0%} of all that are over; 99 % {np.quantile(e.max(2)[m], .99):.5f}')
                i, j = np.unravel_index(e.max(2).argmax(), e.shape[:2]); x, y, *_ = place(n); print(f'      the largest: {j * 3 + 256 + x},{i * 3 + 256 + y}')
        print('   -> ' + ('UNDER the line on both' if all(ok) else 'over the line'))
