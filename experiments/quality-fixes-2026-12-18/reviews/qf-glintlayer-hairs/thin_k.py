import numpy as np
TH = np.arange(8) * np.pi / 8
def kernel(t, s, along=3.):
    r = 9; y, x = np.mgrid[-r:r + 1, -r:r + 1]; u, v = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t); g = np.exp(-v * v / 2 / s / s) * (1 - v * v / s / s) * np.exp(-u * u / 2 / along / along); g -= g.mean(); return (g / np.abs(g).sum() * 2).astype(np.float32)          # 1: a line that stands 1 over its sides, about
K = [kernel(t, s) for s in (1., 1.6) for t in TH]
