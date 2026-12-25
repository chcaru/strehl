import numpy as np, torch, replay as r
w = r.window(); real = np.load
class Z:                                        # the averaging gate always open: every blend 1
    pass
def load(p, *a, **k): x = real(p, *a, **k); return np.ones_like(x) if 'blend' in str(p) else x
np.load = load; img = r.merge(w, r.weights(True)); np.load = real; np.save(r.G / 'out/gateless.npy', r.upright(w, img.numpy()))
