"""Unmix: the layers that, seen through this lens, explain every plane at once.

Two surfaces F (near) and B (far) lie at one place. Plane z saw  Y_z = D(z - sF) * F + D(z - sB) * B,  D(d) the lens's disc of
radius r |d| (measured by lens.py), * a convolution. In small tiles the surfaces are flat, so each spatial frequency has two unknowns
and as many equations as there are planes. The sums needed (two of the light, three of the lens) are added plane by plane: nothing
is kept, so this is a fold like any other. What the planes cannot tell apart, the very coarse light, follows a rule given from outside:
`rule` holds one coarse picture a layer (by default an equal share of the light), and binds only below about `low` cycles a pixel.
"""
import numpy as np
from scipy.special import j1


def disc(f, R):
    x = 2 * np.pi * f * np.maximum(R, 1e-6)
    return np.where(x < 1e-3, 1.0, 2 * j1(np.maximum(x, 1e-9)) / np.maximum(x, 1e-9))


class Unmix:
    """tiles of T px, hop T/2. surf: list of surfaces (h, w) in planes; law: disc radius in px a plane."""

    def __init__(self, shape, surf, law, T=128, colours=3, low=.012, floor=2e-3):
        self.h, self.w = shape
        self.T, self.law, self.H = T, law, T // 2
        self.ys, self.xs = np.arange(-self.H, self.h, self.H), np.arange(-self.H, self.w, self.H)
        fy, fx = np.fft.fftfreq(T)[:, None], np.fft.rfftfreq(T)[None]
        self.f = np.hypot(fy, fx)
        n = len(self.ys), len(self.xs)
        pad = [np.pad(s, ((self.H, T + self.H), (self.H, T + self.H)), mode='edge') for s in surf]
        self.s = [np.array([[np.median(p[y + self.H:y + self.H + T:4, x + self.H:x + self.H + T:4]) for x in self.xs] for y in self.ys]) for p in pad]
        K = len(surf)
        self.K = K
        self.R = np.zeros((K, *n, colours, T, T // 2 + 1), np.complex64)
        self.A = np.zeros((K, K, *n, T, T // 2 + 1), np.float32)
        self.win = np.sqrt(np.outer(*[np.sin(np.pi * (np.arange(T) + .5) / T) ** 2] * 2)).astype(np.float32)
        self.lam = (floor + (low / np.maximum(self.f, 1e-4)) ** 4).astype(np.float32)      # how hard the rule holds: hard only where the light is coarse
        self.count = 0

    def add(self, z, v, weight=1.0):
        T, H = self.T, self.H
        v = np.pad(v, ((H, T + H), (H, T + H), (0, 0)), mode='reflect')
        self.count += 1
        for i, y in enumerate(self.ys):
            t = np.stack([v[y + H:y + H + T, x + H:x + H + T] for x in self.xs])                # n, T, T, c
            Y = np.fft.rfft2((t * self.win[None, ..., None]).transpose(0, 3, 1, 2)).astype(np.complex64)
            D = [np.stack([disc(self.f, self.law * abs(z - s)) for s in S[i]]).astype(np.float32) for S in self.s]
            for a in range(self.K):
                self.R[a, i] += weight * D[a][:, None] * Y
                for b in range(self.K):
                    self.A[a, b, i] += weight * D[a] * D[b]

    def _tiles(self, v):
        T, H = self.T, self.H
        v = np.pad(v, ((H, T + H), (H, T + H), (0, 0)), mode='reflect')
        t = np.stack([[v[y + H:y + H + T, x + H:x + H + T] for x in self.xs] for y in self.ys]) * self.win[..., None]
        return np.fft.rfft2(t.transpose(0, 1, 4, 2, 3)).astype(np.complex64)

    def solve(self, rule=None, positive=0):
        A = self.A.transpose(2, 3, 4, 5, 0, 1) / self.count
        A = A + np.eye(self.K, dtype=np.float32) * self.lam[..., None, None]
        R = self.R.transpose(1, 2, 4, 5, 0, 3) / self.count
        if rule is not None:
            Q = np.stack([self._tiles(q) for q in rule]).transpose(1, 2, 4, 5, 0, 3)
            R = R + self.lam[..., None, None] * Q
        X = np.linalg.solve(A, R)                                             # ny nx T F K c
        T, H = self.T, self.H
        if positive:                                         # light is never negative: accelerated projected steps on the same sums
            irf = lambda q: np.fft.irfft2(q, s=(T, T), axes=(2, 3)).astype(np.float32)      # noqa: E731
            step = 1 / np.linalg.norm(A, 2, axis=(-2, -1)).max(axis=(2, 3))[..., None, None, None, None]
            x = np.maximum(irf(X), 0)
            y, m = x, 1.0
            for _ in range(positive):
                G = np.einsum('...ij,...jc->...ic', A, np.fft.rfft2(y, axes=(2, 3)).astype(np.complex64)) - R
                new = np.maximum(y - step * irf(G), 0)
                m2 = (1 + np.sqrt(1 + 4 * m * m)) / 2
                y, x, m = new + (m - 1) / m2 * (new - x), new, m2
            X = np.fft.rfft2(x, axes=(2, 3)).astype(np.complex64)
        out = np.zeros((self.K, self.h + 2 * T, self.w + 2 * T, X.shape[-1]), np.float32)
        t = np.fft.irfft2(X.transpose(4, 0, 1, 5, 2, 3), s=(T, T)).astype(np.float32) * self.win
        for i, y in enumerate(self.ys):
            for j, x in enumerate(self.xs):
                out[:, y + H:y + H + T, x + H:x + H + T] += t[:, i, j].transpose(0, 2, 3, 1)
        return out[:, H:H + self.h, H:H + self.w]


if __name__ == '__main__':                          # a made pair that must come apart, and one that must not
    rng = np.random.default_rng(0)
    from scipy.ndimage import gaussian_filter
    N = 256
    F = (gaussian_filter(rng.standard_normal((N, N)), 1) > .55) * 300.
    B = np.zeros((N, N))
    B[::24] = 500
    B[:, ::40] = 500
    B = gaussian_filter(B, .7)
    fy, fx = np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None]
    ff = np.hypot(fy, fx)
    for gap in (30, 6, 2):
        u = Unmix((N, N), [np.full((N, N), 40.), np.full((N, N), 40. + gap)], .8, colours=1)
        for z in range(20, 60 + gap):
            y = np.fft.irfft2(np.fft.rfft2(F) * disc(ff, .8 * abs(z - 40)) + np.fft.rfft2(B) * disc(ff, .8 * abs(z - 40 - gap)), s=(N, N))
            mean = (0 if z == 20 else mean) + y / (40 + gap)
            u.add(z, (y + rng.normal(0, 5, y.shape))[..., None].astype(np.float32))
        x = u.solve([gaussian_filter(mean, 12)[..., None].astype(np.float32) / 2] * 2)[..., 0]
        hp = lambda a: a - gaussian_filter(a, 8)      # noqa: E731
        c = lambda a, b: np.corrcoef(hp(a)[40:-40, 40:-40].ravel(), hp(b)[40:-40, 40:-40].ravel())[0, 1]      # noqa: E731
        print('gap %2d planes: near with near %.3f, near with far %.3f, far with far %.3f, far with near %.3f' % (gap, c(x[0], F), c(x[0], B), c(x[1], B), c(x[1], F)))
