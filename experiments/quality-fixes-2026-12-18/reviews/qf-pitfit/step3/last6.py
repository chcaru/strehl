"""The last steps of the form from the kept state: every change of round 4 on its own.   make(W, A=, B=, C=, D=, ...) -> light, mask, levels"""
import numpy as np, pathlib, importlib
B_ = importlib.import_module('bench.replay'); sm, ex, red = B_._smooth, B_.expand, B_.reduce; F = np.float32; H = pathlib.Path('G:/strehl-work/qf-review-pitfit'); DD = [i for i in range(12) if i not in (0, 4, 5)]
from numpy.lib.stride_tricks import sliding_window_view as sw
def big(a, r): p = np.pad(a, r, constant_values=-np.inf); return sw(sw(p, 2 * r + 1, 0).max(-1), 2 * r + 1, 1).max(-1)
class St:
    def __init__(s, W): s.W = W; Z = H / 'out' / (W + '-state'); s.g = lambda k: np.load(Z / (k + '.npy')); s.level = [s.g(f'level{k}') for k in range(8)]; s.mean = [s.g(f'mean{k}') for k in range(8)]; s.new = [s.g(f'new{k}') for k in range(4)]; s.best = [s.g(f'best{k}') for k in range(4)]; s.bestw = [s.g(f'bestw{k}') for k in range(4)]; s.low, s.high, s.sum0, s.today, s.llo, s.lhi, s.vlo, s.vhi = map(s.g, ('low', 'high', 'sum0', 'today', 'llo', 'lhi', 'vlo', 'vhi')); s.most2 = s.g('most2'); s.sh = [x.shape[1:] for x in s.level]
def total(L):
    x = L[-1]
    for k in range(len(L) - 2, -1, -1): x = L[k] + ex(x, L[k].shape[1:])
    return B_.unlifted(x)
def fine_diff(x, C):
    """What stays of the 2 px differences: C 'old' four blurs; 'r4'; 'mean' nothing; 'half' any number of times"""
    if C == 'mean': return np.zeros_like(x)
    if C == 'none': return x
    if C == 'old':
        g = x
        for _ in range(4): g = sm(g)
        return x - g
    g = sm(x); f = C if isinstance(C, (int, float)) else 2.; return x - np.where(g * x > 0, np.sign(x) * np.minimum(f * abs(g), abs(x)), 0)
def make(s, noise=(1.8, .4), swap=None, A=True, B=True, C='r4', D=True, rng=(6., 12.), steps=True, m=None, mix_only=None, sizes=range(4), every=False):
    N = lambda v: noise[0] + noise[1] * np.maximum(v.astype(float), 0); s.ul, s.uh = s.vlo / (N(s.llo) / 2), s.vhi / (N(s.lhi) / 2); a, b = np.sqrt(N(s.low) * (s.ul if D else 1)), np.sqrt(N(s.high) * (s.uh if D else 1)); out = lambda x: np.maximum((s.low - x) / a, (x - s.high) / b).max(0); new = []
    for k in range(4):
        q = s.bestw[k] if A else s.best[k]; t = np.clip(np.log(np.maximum(q, 1e-300) / 1e-12) / np.log(1e9), 0, 1) if B else (q >= 1e-3).astype(float); new.append((s.level[k] + t * (s.new[k] - s.level[k])).astype(F) if k in sizes else s.level[k])
    def mixed(mk):
        L = []
        for k in range(8):
            x = s.level[k].copy()
            if k < 4: x += mk * (new[k] - x); mk = red(mk)
            x[DD] = s.mean[k][DD] if k else s.mean[0][DD] + fine_diff(x[DD] - s.mean[0][DD], C); L.append(x.astype(F))
        return L
    if m is None:
        o0 = out(s.sum0); m = np.clip((o0 - rng[0]) / (rng[1] - rng[0]), 0, 1).astype(F); m = sm(sm(big(m, 4).astype(F))); t = np.clip(np.log(s.most2 / 2) / np.log(4), 0, 1).astype(F)
        for q in (1, 0): t = ex(t, s.sh[q])
        m = m * np.maximum(t, 0)
        if every: m = np.maximum(t, 0)
        o1 = out(total(mixed(m))); x = np.clip((o1 / np.maximum(o0, 2) - .5) / .5, 0, 1) * np.clip((o1 - 2) / 2, 0, 1)
        if steps: m = m * (1 - sm(x.astype(F)))
    L = mixed(m); return np.clip(total(L), s.low, s.high), m, L
