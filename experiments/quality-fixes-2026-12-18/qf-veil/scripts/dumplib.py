"""Lane qf-veil: read the engine's depth-step region dump (STREHL_DEPTH_STEP_DUMP) and rebuild the fold in a rectangle.

The dump (crates/strehl-core/src/pyramid-depth-step.rs) writes, per folded frame f, level k and rectangle r:
  <prefix>-r<r>-f<ffff>-b<k>-<name>.f32   names l (luma coefficient), w (final weight), e (band energy),
                                          v (noise variance), ev (pooled evidence, noise units); base: l, w
  <prefix>-r<r>-b<k>.json                 {"rect0":[x,y,w,h], "k":k, "level":[W,H], "cut":[x0,y0,x1,y1]}
Coordinates are the fold's level-0 (plane) coefficients. The rebuild here is the soft-power fold sum(w L)/sum(w)
(the plain mean where sum(w) is 0) and the engine's EXPAND (pyramid.rs), WITHOUT the ensemble gate's blend and
without the hull: an approximation the caller must check against the master.
"""
import glob
import json
import os
import re

import numpy as np


class Dump:
    def __init__(self, prefix, region=0):
        self.prefix, self.r = prefix, region
        self.meta = {}
        for p in glob.glob('%s-r%d-b*.json' % (prefix, region)):
            m = json.load(open(p))
            self.meta[m['k']] = m
        self.levels = sorted(self.meta)
        frames = set()
        for p in glob.glob('%s-r%d-f*-b0-l.f32' % (prefix, region)):
            frames.add(int(re.search(r'-f(\d+)-b0-l', os.path.basename(p)).group(1)))
        self.frames = sorted(frames)
        self.nb = max(self.levels)  # the base level

    def shape(self, k):
        x0, y0, x1, y1 = self.meta[k]['cut']
        return (y1 - y0, x1 - x0)

    def load(self, f, k, name):
        p = '%s-r%d-f%04d-b%d-%s.f32' % (self.prefix, self.r, f, k, name)
        return np.fromfile(p, dtype='<f4').reshape(self.shape(k))

    def stack(self, k, name, frames=None):
        frames = self.frames if frames is None else frames
        return np.stack([self.load(f, k, name) for f in frames])


def expand_cut(src, cut_src, size_src, cut_dst):
    """The engine's EXPAND of a level cut `src` (global cut [x0,y0,x1,y1] of a level of size (W,H)) onto the finer
    level's cut. Samples whose taps fall outside the source cut are NaN."""
    sx0, sy0, sx1, sy1 = cut_src
    W, H = size_src
    dx0, dy0, dx1, dy1 = cut_dst

    def taps(n0, n1, N, d0, d1):
        rows = []
        for x in range(d0, d1):
            c = x // 2
            if x % 2 == 0:
                t = [(max(min(c - 1, N - 1), 0), 0.125), (min(c, N - 1), 0.75), (max(min(c + 1, N - 1), 0), 0.125)]
            else:
                t = [(min(c, N - 1), 0.5), (max(min(c + 1, N - 1), 0), 0.5)]
            rows.append([(i - n0, wt) if n0 <= i < n1 else (None, wt) for i, wt in t])
        return rows

    tx = taps(sx0, sx1, W, dx0, dx1)
    ty = taps(sy0, sy1, H, dy0, dy1)
    # horizontal
    tmp = np.full((src.shape[0], dx1 - dx0), np.nan)
    for j, t in enumerate(tx):
        acc = np.zeros(src.shape[0])
        for i, wt in t:
            acc = acc + (np.nan if i is None else wt * src[:, i])
        tmp[:, j] = acc
    out = np.full((dy1 - dy0, dx1 - dx0), np.nan)
    for j, t in enumerate(ty):
        acc = np.zeros(dx1 - dx0)
        for i, wt in t:
            acc = acc + (np.nan if i is None else wt * tmp[i, :])
        out[j, :] = acc
    return out


def fuse_levels(d, weights=None, frames=None):
    """Per level, sum(w L)/sum(w) over frames (mean where sum(w) = 0). `weights` maps k -> array (frames, h, w) to
    replace the dumped weights (an arm); else the dumped weights."""
    frames = d.frames if frames is None else frames
    out = {}
    for k in d.levels:
        L = d.stack(k, 'l', frames).astype(np.float64)
        W = (weights[k] if weights is not None and k in weights else d.stack(k, 'w', frames)).astype(np.float64)
        den = W.sum(0)
        num = (W * L).sum(0)
        mean = L.mean(0)
        out[k] = np.where(den > 0, num / np.where(den > 0, den, 1), mean)
    return out


def collapse(d, fused):
    """Collapse fused levels (k -> cut array) to level 0 inside the cut."""
    g = fused[d.nb]
    for k in range(d.nb - 1, -1, -1):
        m1, m0 = d.meta[k + 1], d.meta[k]
        g = fused[k] + expand_cut(g, m1['cut'], m1['level'], m0['cut'])
    return g


def single_frame(d, f):
    """Frame f's own luma at level 0 inside the cut (the collapse of its own coefficients)."""
    fused = {k: d.load(f, k, 'l').astype(np.float64) for k in d.levels}
    return collapse(d, fused)
