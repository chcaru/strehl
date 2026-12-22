"""qf-fringes: the engine's own refinement measure (strehl_core::ca_refine::measure_band, 1 and 8 px) rewritten in Python
and run on masters in camera colour, with what the engine does not look at: how alike each tile's colour and green are.
python -I engine.py name=<master> ...
Per tile: the shift of the gradient magnitudes (cross-correlation peak, parabola instead of the engine's upsampled DFT) and
their correlation at that shift. Printed: a plain robust fit over every tile the engine's gate passes, and the same over the
tiles whose correlation is at least 0.8."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import cv2, numpy as np, fr
T = 256; HW = .5 - .5 * np.cos(2 * np.pi * (np.arange(T) + .5) / T); HW = np.outer(HW, HW).astype(np.float32)


def tiles(rgb):
    B = [cv2.GaussianBlur(np.ascontiguousarray(rgb[..., c]), (0, 0), 1) - cv2.GaussianBlur(np.ascontiguousarray(rgb[..., c]), (0, 0), 8) for c in range(3)]
    G = [cv2.magnitude(cv2.Sobel(b, cv2.CV_32F, 1, 0), cv2.Sobel(b, cv2.CV_32F, 0, 1)) for b in B]; thr = .5 * np.percentile(G[1][::4, ::4], 80); R = []; H, W = rgb.shape[:2]
    for y in range(0, H - T, T):
        for x in range(0, W - T, T):
            s = np.s_[y:y + T, x:x + T]
            if G[1][s].mean() < thr: continue
            f = [np.fft.rfft2((g[s] - g[s].mean()) * HW) for g in G]; e = [float(np.sqrt(((g[s] - g[s].mean()) * HW).ravel() @ ((g[s] - g[s].mean()) * HW).ravel())) for g in G]; r = [x + 128 - W / 2, y + 128 - H / 2]
            for c in (0, 2):
                k = np.fft.fftshift(np.fft.irfft2(f[c] * np.conj(f[1]), (T, T))); j, i = np.unravel_index(k.argmax(), k.shape)
                if not (0 < i < T - 1 and 0 < j < T - 1): r += [9, 9, 0]; continue
                q = lambda a, b, d: .5 * (a - d) / (a - 2 * b + d)
                r += [i - 128 + q(k[j, i - 1], k[j, i], k[j, i + 1]), j - 128 + q(k[j - 1, i], k[j, i], k[j + 1, i]), k[j, i] / (e[1] * e[c])]
            R.append(r)
    return np.array(R)


def fit(q, c):
    p, d = q[:, :2], q[:, c:c + 2]; o, z = np.ones(len(q)), np.zeros(len(q)); A = np.r_[np.c_[p[:, 0], o, z], np.c_[p[:, 1], z, o]]; v = np.r_[d[:, 0], d[:, 1]]; w = np.ones(len(v))
    for _ in range(30): b = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v - A @ b) / .1))
    e = (v - A @ b).reshape(2, -1); return b, np.sqrt((e ** 2).sum(0).mean())


if __name__ == '__main__':
    for s in sys.argv[1:]:
        n, p = s.split('=', 1); t = tiles(fr.cam(fr.master(p))); np.save('C:/strehl-scratch/impl/qf-fringes/out/engine-%s.npy' % n, t)
        for c, k in ((2, 'red'), (5, 'blue')):
            q = t[(np.abs(t[:, c]) < 3) & (np.abs(t[:, c + 1]) < 3)]; b, e = fit(q, c); u = q[q[:, c + 2] >= .8]
            l = '%-12s %-4s every tile: t (%+.3f, %+.3f) px, scale %+.0f ppm, %d of %d tiles, rms %.2f px; correlation %.2f median, %.2f at 10 %%' % (n, k, *b[1:], b[0] * 1e6, len(q), len(t), e, *np.percentile(q[:, c + 2], [50, 10]))
            if len(u) > 11: b, e = fit(u, c); l += ' | alike ones only: t (%+.3f, %+.3f) px, scale %+.0f ppm, %d tiles, rms %.2f px' % (*b[1:], b[0] * 1e6, len(u), e)
            print(l, flush=True)
