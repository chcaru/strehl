import numpy as np
def tone(c, ref): g = ref[..., 1]; k = .35 / max(np.median(g), 5); wb = np.median(ref.reshape(-1, 3), 0).mean() / np.maximum(np.median(ref.reshape(-1, 3), 0), 1); x = np.maximum(c * (.5 + .5 * wb), 0) * k; return 255 * (np.minimum(x / (1 + x) * 1.35, 1)) ** (1 / 1.8)
