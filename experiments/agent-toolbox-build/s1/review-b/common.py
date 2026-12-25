import os, sys, pathlib, importlib, numpy as np, bench
from bench import render
R = importlib.import_module('bench.replay'); M = importlib.import_module('bench.measure')
H = pathlib.Path('G:/strehl-work/tb-review-s1b'); W = os.environ['WIN']; O = H / 'run' / W / 'out'
w = bench.Window(H / 'store' / W, H / 'bin/strehl-m0.exe'); w.store = H / 'store'; w = w.wide; X0, Y0 = w.where(0, 0); REC = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
def today():
    # my own two folds of this window (engine.py: strehl-r5 on the processor, under the PC's lock) take the place of the two that replay would order
    class Mine:
        def __init__(self, a): self.light = a
    E = {p: np.load(H / f'run/{W}/engine-rule{x}.npz')['light'] for p, x in ((None, ''), ('clamp', '-unclamped'))}; real, bench.fold = bench.fold, lambda w_, r_, without=None, **k: Mine(E[without])
    try: return bench.replay(w, REC, filled_by=w.build)
    finally: bench.fold = real
def group(h):
    a = h.weights[4]; s = a / np.maximum(a.sum(0), 1e-30); g = np.clip(s / np.maximum(.5 * s.max(0), 1e-30), 0, 1) ** 8; return g / np.maximum(g.sum(0), 1e-30)
def cure2(h):
    g = group(h); near = lambda k, s: np.clip(h.to(g[k], 4, s), 0, None); some = {k for k in range(len(g)) if g[k].max() >= 1e-6}; top = [np.zeros(h.weights[s].shape[1:], 'f4') for s in range(4)]
    for k in some:
        for s in range(4): top[s] = np.maximum(top[s], near(k, s) * h.weights[s][k])
    def one(s):
        def f(k):
            if k not in some: return np.zeros(top[s].shape)
            n = near(k, s); return n * h.weights[s][k] / np.maximum(top[s], 1e-30) + 1e-2 * n
        return f
    return {s: one(s) for s in range(4)}
def onepass(raw, back=False):
    """my one-pass key: the held evidence at 32 px (my own array) over its greatest; raw: rank inside by the weights without the haze rule, as I did"""
    E = np.load(O / 'e4.npy', mmap_mode='r'); F = [np.load(O / f'w{k}.npy', mmap_mode='r') for k in range(4)]
    def vote(h):
        up = h._m.up; key = lambda k, s: np.clip(h.to(up(np.array(E[k])), 4, s), 0, None); n = len(h.numbers); top = [np.zeros(h.weights[s].shape[1:], 'f4') for s in range(4)]
        for k in range(n):
            for s in range(4): top[s] = np.maximum(top[s], key(k, s))
        def one(s):
            def f(k): v = np.clip(key(k, s) / np.maximum(.5 * top[s], 1e-30), 0, 1).astype('f8') ** 8; v[top[s] <= 1 / 16] = 0; return v * (up(np.array(F[s][k])) if raw else h.weights[s][k])
            return f
        if not back: return {s: one(s) for s in range(4)}
        den = [sum(one(s)(k) for k in range(n)) for s in range(4)]; tot = [h.weights[s].astype('f8').sum(0) for s in range(4)]        # where my key holds nothing I kept today's level: said here as today's own parts
        def two(s):
            f, b = one(s), h.chosen[s]
            def g(k): return np.where(den[s] > 1e-20, f(k) / np.maximum(den[s], 1e-30), np.where(tot[s] > 0, b * h.weights[s][k] / np.maximum(tot[s], 1e-30) + (1 - b) / n, 1 / n))
            return g
        return {s: two(s) for s in range(4)}
    return vote
ALL = lambda h: {s: 1 for s in range(4)}
