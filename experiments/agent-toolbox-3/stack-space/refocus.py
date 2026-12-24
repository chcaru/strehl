"""Turning a wish about focus into a surface: which plane to take at each place.

A wish is a function of depth: how many planes of defocus a thing at depth d should show. falloff() makes the ordinary ones.
surface() gives S = D + wish(D), then lets a blurred thing in front keep its soft edge outside its own outline (`spill`); without
that a refocused hair ends in a hard line. Depth and planes count the same way; `front` is +1 when plane numbers grow away from the lens.
"""
import cv2
import numpy as np


def falloff(focus, keep=0., strength=1., limit=1e9):
    """Sharp within `keep` planes of `focus`; beyond it the blur of a lens stopped down to `strength` of this one (1 = as captured,
    above 1 = a faster lens than the one used)."""
    def wish(d):
        e = focus - d
        return np.clip(np.sign(e) * np.maximum(np.abs(e) - keep, 0) * strength, -limit, limit)
    return wish


def surface(D, wish, law, front=1, n=None, bins=24):
    """D: depth at a cell of 4 half-size pixels. law: half-size px of blur radius a plane of defocus."""
    S = D + wish(D)
    q = np.quantile(D, np.linspace(0, 1, bins + 1))
    out, best = S.copy(), D.copy()
    for a, b in (zip(q[:-1], q[1:]) if front > 0 else zip(q[::-1][1:], q[::-1][:-1])):         # nearest things first
        m = (D >= a) & (D <= b)
        mid = (a + b) / 2
        r = abs(float(wish(np.float32(mid)))) * law / 4
        if r < 1 or not m.any():
            continue
        dist = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
        take = (dist < r) & ((best - mid) * front > max(6, r / law)) & ~m
        s = mid + wish(np.float32(mid))
        w = np.clip((r - dist) / max(r * .35, 1), 0, 1)
        out = np.where(take, out + (s - out) * w, out)
        best = np.where(take & (w > .5), mid, best)
    out = cv2.GaussianBlur(out.astype(np.float32), (0, 0), 1.5)
    return np.clip(out, 0, (n or 1e9) - 1)
