"""The hand-made cure of cure.py, shared."""
from base import *
def new(p, idx, side, beta):
    """blue for the px columns idx: side -1 where the near good row lies before it. One px off weighs 2/3."""
    o = p[..., 2].copy(); a, b = idx + side, idx - 2 * side; f = lambda c: (2 * c[:, a] + c[:, b]) / 3; B = f(p[..., 2])
    if beta is not None: r = np.log((p[:, idx, 1] + 40) / (f(p[..., 1]) + 40)); q = np.log((p[:, idx, 0] + 40) / (f(p[..., 0]) + 40)); B = (B + 40) * np.exp(np.clip(beta[0] * r + beta[1] * q, -1.5, 1.5)) - 40
    o[:, idx] = B; return o
def sides(row, want):
    r = np.rint(row).astype(int); k = kind(row); i = np.nonzero(k == want)[0]; i = i[(i > 3) & (i < WI - 4)]; return i, np.where(r[i] % 2 == 1, -1, 1)
