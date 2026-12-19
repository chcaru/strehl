"""Lane qf-veil-surface: today's fold rebuilt frame by frame (the same sum(w L) / sum(w) as dumplib.fuse_levels,
mean where the weights are all zero), so a 300-frame dump needs only a few level-sized arrays in memory."""
import numpy as np


def fuse_levels(d, frames=None):
    frames = d.frames if frames is None else frames
    out = {}
    for k in d.levels:
        num = den = tl = 0.0
        for f in frames:
            w = d.load(f, k, 'w').astype(np.float64)
            l = d.load(f, k, 'l').astype(np.float64)
            num = num + w * l
            den = den + w
            tl = tl + l
        out[k] = np.where(den > 0, num / np.where(den > 0, den, 1), tl / len(frames))
    return out
