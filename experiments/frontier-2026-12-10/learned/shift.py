"""Are the two halves in register? Each parity render solves its own alignment, so the halves could sit in
different gauges (an offset, a scale).

  python shift.py A B

Per 512 px cell (green, band-limited by a 3 x 3 box): least-squares shift (dy, dx) of B against A from
A - B = dy dA/dy + dx dA/dx over the pixels outside the mismatch mask. Printed: the field on a coarse grid,
its mean, and the fit of an offset plus a scale about the picture centre.
A planted shift of 0.10 px (B resampled by bilinear interpolation) is read back first.
"""
import sys

import numpy as np
import torch
import torch.nn.functional as F

import lib

A, B = lib.to_t(lib.load(sys.argv[1])), lib.to_t(lib.load(sys.argv[2]))
d = lib.highpass_diff(A, B)
s = lib.noise_map(A, B, d=d)
g = lib.mismatch(A, B, s, d=d)
del d, s
ok = (g < 0.02).double()
a, b = lib.box(A[1][None], 3)[0].double(), lib.box(B[1][None], 3)[0].double()
C = 512


def field(a, b, ok):
    m = 0.5 * (a + b)
    gy = torch.zeros_like(m)
    gx = torch.zeros_like(m)
    gy[1:-1] = 0.5 * (m[2:] - m[:-2])
    gx[:, 1:-1] = 0.5 * (m[:, 2:] - m[:, :-2])
    dd = a - b
    H, W = m.shape
    h, w = H // C, W // C

    def cs(t):
        return (t * ok)[:h * C, :w * C].reshape(h, C, w, C).sum((1, 3))
    # remove the cell means of the regressors and of the difference
    n = cs(torch.ones_like(m)).clamp_min(1)
    myy, mxx, mxy = cs(gy * gy), cs(gx * gx), cs(gx * gy)
    ry, rx = cs(gy * dd), cs(gx * dd)
    sy, sx, sd = cs(gy), cs(gx), cs(dd)
    myy, mxx, mxy = myy - sy * sy / n, mxx - sx * sx / n, mxy - sx * sy / n
    ry, rx = ry - sy * sd / n, rx - sx * sd / n
    det = myy * mxx - mxy * mxy
    dy = (ry * mxx - rx * mxy) / det
    dx = (rx * myy - ry * mxy) / det
    return dy.cpu().numpy(), dx.cpu().numpy(), (det / (myy * mxx).clamp_min(1e-300)).cpu().numpy()


# plant: shift b by +0.10 px in x and -0.05 px in y, read back the CHANGE
H, W = b.shape
ys, xs = torch.meshgrid(torch.linspace(-1, 1, H, device=b.device, dtype=torch.float64), torch.linspace(-1, 1, W, device=b.device, dtype=torch.float64), indexing='ij')
grid = torch.stack([xs - 0.10 * 2 / (W - 1), ys + 0.05 * 2 / (H - 1)], -1)[None]
bp = torch.empty_like(b)
for y0 in range(0, H, 1024):
    bp[y0:y0 + 1024] = F.grid_sample(b[None, None], grid[:, y0:y0 + 1024], mode='bilinear', align_corners=True)[0, 0]
dy0, dx0, _ = field(a, b, ok)
dy1, dx1, _ = field(a, bp, ok)
print('plant (dy -0.05, dx +0.10 px): read back change dy %.3f dx %.3f (median over cells)' % (np.median(dy1 - dy0), np.median(dx1 - dx0)))
np.set_printoptions(precision=2, suppress=True, linewidth=200)
print('dy (px), 512 px cells:'); print(dy0)
print('dx (px):'); print(dx0)
h, w = dy0.shape
cy, cx = (np.arange(h) + 0.5) * C - H / 2, (np.arange(w) + 0.5) * C - W / 2
Y, X = np.meshgrid(cy, cx, indexing='ij')
# offset + scale: dy = oy + k Y, dx = ox + k X
Am = np.concatenate([np.stack([np.ones(h * w), np.zeros(h * w), Y.ravel()], 1), np.stack([np.zeros(h * w), np.ones(h * w), X.ravel()], 1)])
sol, *_ = np.linalg.lstsq(Am, np.concatenate([dy0.ravel(), dx0.ravel()]), rcond=None)
res = np.concatenate([dy0.ravel(), dx0.ravel()]) - Am @ sol
print('offset dy %.3f dx %.3f px, scale %.2e (%.3f px at the corner); rms of the field %.3f px, after the fit %.3f px'
      % (sol[0], sol[1], sol[2], sol[2] * np.hypot(H / 2, W / 2), np.sqrt((dy0 ** 2 + dx0 ** 2).mean()), np.sqrt(2 * (res ** 2).mean())))
