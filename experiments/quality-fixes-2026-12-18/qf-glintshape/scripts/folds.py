"""The engine's own folds under the haze rule, on the card, one hold of the PC's lock for all: what the replay is held against. -> ref/<window>-engine.npy, -engine-sum.npy"""
import numpy as np, bench
from bench.render import held
from common import OUT, window
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
with held('qf-glintshape: six folds of kept windows', 14):
    for W in ('scarab', 'beetle', 'dragonfly'):
        w = window(W)
        for part, f in ((None, 'engine'), ('clamp', 'engine-sum')):
            a = bench.fold(w, HAZE, without=part, filled_by=w.build); np.save(OUT / f'ref/{W}-{f}.npy', a.light.astype(np.float32)); print(W, f, a.light.shape, flush=True)
