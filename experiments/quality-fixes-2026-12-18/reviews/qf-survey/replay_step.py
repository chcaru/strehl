"""Reviewer qf-review-survey: the survey reader's step (survey-cmd.rs `step_from`, `half_width`,
`percentile_sorted`, the lane's width_low fall-back) ported line for line and replayed on night 11's
dumped tile energies, under variations.

    python -I replay_step.py DUMP_JSON

The dump (scratch patch, never committed) holds every long frame's 32 px tile energies, the subject
mask at each long position, the classified dense set and the engine's own two readings for checking
this port.
"""
import json
import random
import sys

import numpy as np

PEAK_OVER_FLOOR = 6.0
MIN_TILES = 30
MIN_SPAN_WIDTHS = 4.0
SAFE = 7.0


def pct(sorted_vals, q):
    return sorted_vals[int(round((len(sorted_vals) - 1) * q))]


def half_widths(pos, E):
    """pos: (n,), E: (n, tiles). The half-height width per tile, NaN where None (vectorised
    half_width)."""
    n, T = E.shape
    out = np.full(T, np.nan)
    if n < 3:
        return out
    srt = np.sort(E, axis=0)
    floor = srt[int(round((n - 1) * 0.1))]
    at = np.argmax(E, axis=0)
    peak = E[at, np.arange(T)]
    ok = (peak > PEAK_OVER_FLOOR * floor) & (at > 0) & (at < n - 1)
    half = floor + (peak - floor) / 2.0
    for t in np.nonzero(ok)[0]:
        c = E[:, t]
        h = half[t]
        lo = at[t]
        while lo > 0 and c[lo] > h:
            lo -= 1
        hi = at[t]
        while hi + 1 < n and c[hi] > h:
            hi += 1
        if c[lo] > h or c[hi] > h:
            continue

        def cross(a, b):
            ya, yb = c[a] - h, c[b] - h
            return pos[a] + (pos[b] - pos[a]) * ya / (ya - yb)

        out[t] = abs(cross(hi - 1, hi) - cross(lo, lo + 1))
    return out


class Data:
    def __init__(self, path):
        d = json.load(open(path, encoding='utf-8'))
        self.longs = np.array(d['longs'], dtype=float)
        self.E = np.array(d['energies'], dtype=float)  # (n, tiles)
        self.masks = np.array(d['masks'], dtype=bool)
        self.dense = d['dense']
        self.dense_is_cluster = d['dense_is_cluster']
        self.step_dense = d['step_dense']
        self.step_longs = d['step_longs']
        self.index = {int(f): i for i, f in enumerate(d['longs'])}

    def step(self, focuses):
        """step_from over the long frames at `focuses` (focus order), the mask at the middle
        position, as step_over does."""
        idx = [self.index[int(f)] for f in sorted(focuses)]
        pos = self.longs[idx]
        mid = int(pos[len(pos) // 2])
        use = self.masks[self.index[mid]]
        w = half_widths(pos, self.E[idx][:, use])
        w = np.sort(w[~np.isnan(w)])
        gaps = np.sort(np.diff(pos))
        spacing = gaps[len(gaps) // 2] if len(gaps) else 0.0
        ok = len(w) >= MIN_TILES and len(pos) >= 5
        width = pct(w, 0.5) if ok else None
        span = (pos[-1] - pos[0]) / width if width else None
        return {
            'width': width, 'p10': pct(w, 0.1) if ok else None, 'p90': pct(w, 0.9) if ok else None,
            'tiles': len(w), 'positions': len(pos), 'spacing': spacing, 'span_widths': span,
            'width_low': span is not None and span < MIN_SPAN_WIDTHS,
            'step': int(max(np.floor(width / SAFE), 1)) if width else None,
        }

    def reader(self, dense, longs, fallback=True, fallback_on_none=False):
        """The lane's reader: the dense set, then every long position when the cluster reads
        low (and, with `fallback_on_none`, when it reads nothing)."""
        a = self.step(dense)
        is_cluster = len(dense) >= 5 and len(dense) < len(longs)
        if fallback and is_cluster and (a['width_low'] or (fallback_on_none and a['width'] is None)):
            b = self.step(longs)
            b['source'] = 'every long (fallback)'
            b['cluster'] = a
            return b
        a['source'] = 'cluster' if is_cluster else 'every long'
        return a


def fmt(r):
    if r['width'] is None:
        return f"width None ({r['tiles']} tiles, {r['positions']} positions)"
    return (f"width {r['width']:.1f} (p10 {r['p10']:.1f}, p90 {r['p90']:.1f}) step {r['step']} "
            f"{r['tiles']} tiles, {r['positions']} positions at {r['spacing']:.0f}, span "
            f"{r['span_widths']:.2f} widths{' LOW' if r['width_low'] else ''}")


if __name__ == '__main__':
    D = Data(sys.argv[1])
    longs = [int(x) for x in D.longs]
    print('engine dense :', {k: D.step_dense[k] for k in ('width', 'tiles', 'positions', 'span_widths', 'width_low')})
    print('engine longs :', {k: D.step_longs[k] for k in ('width', 'tiles', 'positions', 'span_widths', 'width_low')})
    print('port dense   :', fmt(D.step(D.dense)))
    print('port longs   :', fmt(D.step(longs)))
