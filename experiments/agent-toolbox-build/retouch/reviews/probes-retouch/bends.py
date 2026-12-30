"""The bend on shapes other than the author's twelve. Forth and back, beside a stiff turn by the same angle at the same px, by a reckoning written for this page; and what forth and back cannot see: how far the skin is squeezed.

Both are read by Lanczos with 4 lobes and rounded to codes of 16 bits in between. Within 1.5 half widths of the joint, 3 px in from the edge. `1 px becomes`: what 1 px along the limb measures in the new pose, by differences of the map itself,
its lowest and highest hundredth. `word`: whether the call would say that the joint is too tight. Patterns: fine skin, and bands across the limb 6 px wide, as on banded legs."""
import importlib.util
import pathlib

import cv2
import made as M
import numpy as np
from made import J

V = importlib.util.module_from_spec(spec := importlib.util.spec_from_file_location("even", pathlib.Path(__file__).resolve().parents[2] / "even-bend.py"))
spec.loader.exec_module(V)                              # the reference of the line, added after the first count: over 20 degrees the line holds the call to it
S = 900
Y, X = np.mgrid[0:S, 0:S].astype(np.float64)
read = lambda a, xy, how=cv2.INTER_LANCZOS4: np.rint(np.clip(cv2.remap(a, np.float32(xy[0]), np.float32(xy[1]), how, borderMode=cv2.BORDER_REFLECT), 0, 65535)).astype(np.float32)
fine = np.float32(M.bits(M.skin(21, (110, 110, 110), S, S, .8, 22))[..., 0])
bands = cv2.GaussianBlur(np.float32(np.clip(110 + 40 * np.sign(np.sin(2 * np.pi * X / 12)) + M.skin(22, (0, 0, 0), S, S, 1, 4)[..., 0], 0, 255) * 257), (0, 0), .8)


def one(name, a, long, degrees, half, how=cv2.INTER_LANCZOS4):
    c = np.array([450., 450.])
    p, at = [c - (long[0], 0), c], 0.
    q = [p[0], c]
    for length, d in zip(long[1:], degrees):
        p.append(p[-1] + (length, 0))
        at += np.radians(d)
        q.append(q[-1] + length * np.array([np.cos(at), np.sin(at)]))
    b = J.Bend(np.array(p), np.array(q), [half] * (len(p) - 2))
    px = (np.hypot(X - 450, Y - 450) < 1.5 * half) & (np.abs(Y - 450) < half - 3)
    off = np.abs(read(read(a, b.back(X, Y), how), b.there(X, Y), how) - a)[px] / 257
    cs, sn = np.cos(np.radians(degrees[0])), np.sin(np.radians(degrees[0]))
    turn = lambda s: (450 + cs * (X - 450) + s * (Y - 450), 450 - s * (X - 450) + cs * (Y - 450))
    ref = np.abs(read(read(a, turn(sn)), turn(-sn)) - a)[px] / 257
    even = V.figures(a, (450., 450.), 0., np.radians(degrees[0]), half, px)[0] if len(p) == 3 and degrees[0] != 90 else (np.nan, np.nan)
    (u, v), (w, z) = b.there(X, Y), b.there(X + .5, Y)
    grown = 2 * np.hypot(w - u, z - v)[(np.abs(X - 450) < 1.5 * half) & (np.abs(Y - 450) < half)]
    print(f'{name:32} {degrees} half {half:3}: rms {np.sqrt((off ** 2).mean() / (ref ** 2).mean()):6.2f}, 99th {np.percentile(off, 99) / np.percentile(ref, 99):6.2f} of the stiff turn; {np.sqrt((off ** 2).mean()) / even[0]:.2f}, {np.percentile(off, 99) / even[1]:.2f} of the even bend; 1 px becomes {np.percentile(grown, 1):.2f} to {np.percentile(grown, 99):.2f}; word: {b.tight or "none"}', flush=True)


for a, name in ((fine, 'fine skin'), (bands, 'bands')):
    for d in (12, 25, 40, 60, 90, 110, 130):
        one(name, a, (250, 250), (d,), 20)
    for half in (6, 50, 90):
        one(name + ', other width', a, (250, 250), (25,), half)
    one(name + ', a short bone of 40', a, (250, 40), (25,), 24)
    one(name + ', a bone as long as wide', a, (250, 24), (25,), 24)
    one(name + ', two joints 45 px apart, S', a, (250, 45, 200), (25, -25), 20)
    one(name + ', two joints 45 px apart, C', a, (250, 45, 200), (25, 25), 20)
one('MUST FAIL, linear', fine, (250, 250), (25,), 20, cv2.INTER_LINEAR)
