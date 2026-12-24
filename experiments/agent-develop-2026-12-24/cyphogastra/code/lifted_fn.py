import numpy as np
from see import dec, enc
def tile(m, x, y, n, k):
    """n px of a framed 16 bit picture about (x, y), lifted k times in linear light (1: as it is), 8 bit BGR."""
    a = np.asarray(m[y - n // 2:y + n // 2, x - n // 2:x + n // 2])
    if k == 1: return (a[..., ::-1] / 257. + .5).astype(np.uint8)
    v = dec(a.astype(np.float32) / 65535) * k; v = v / (1 + v.max(-1, keepdims=True) * (1 - 1 / k)); return (enc(np.clip(v, 0, 1))[..., ::-1] * 255).astype(np.uint8)
