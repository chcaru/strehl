"""four.py : four shots put together by the engine's rule (crates/strehl-core/src/pixel-shift.rs: site_members, assemble, compensate_rows) and laid in place as its gather does. By hand:
no call of the bench does it. A patch is upright [i, j, red green blue], odd in size, with the asked px in its middle; shifts are [x, y] of the sensor, which lies: upright x is its y."""
import json, struct
import numpy as np
from scipy.ndimage import map_coordinates, spline_filter
OFF = ((0, 0), (0, -1), (1, -1), (1, 0)); W, H = 9504, 6336; EPS_B, TB = 285e-6 - 130e-6, (-.19, .26)      # what is left of the lens's colour, blue: profile and refinement
def placed(path):
    out = {}
    for l in open(path, encoding='utf-8'):
        t = l.split()
        if len(t) > 6 and t[0].isdigit() and t[1] == 'placed': out[int(t[0])] = [struct.unpack('>d', bytes.fromhex(v))[0] for v in t[2:6]]
    return out
def source(t, x, y, blue=False):
    X, Y = W - 1 - y, x; a, _, bx, by = t; sx, sy = a * (X - W / 2) + 2 * bx + W / 2, a * (Y - H / 2) + 2 * by + H / 2
    return (sx + EPS_B * (X - W / 2) + TB[0], sy + EPS_B * (Y - H / 2) + TB[1]) if blue else (sx, sy)
def cr(f): return np.array([-.5 * f + f * f - .5 * f ** 3, 1 - 2.5 * f * f + 1.5 * f ** 3, .5 * f + 2 * f * f - 1.5 * f ** 3, -.5 * f * f + .5 * f ** 3])
def spline(p): q = np.rot90(p, -1).astype(np.float64); return np.stack([spline_filter(q[..., c]) for c in range(3)])
def put(sp, r, src, comp=False, half=4, srcb=None, two=None):
    """`sp`: spline(patch), the scene. `r`: four shifts. `src`: where the middle px lies on the sensor. `two`: a shift for the green of even and of odd px, in place of r. Upright."""
    c = sp.shape[-1] // 2; r = np.asarray(r, float); out = np.empty((2 * half + 1, 2 * half + 1, 3)); n = half + 4
    for ch in range(3):
        s = (srcb if ch == 2 and srcb is not None else src); x0, y0 = int(np.floor(s[0])), int(np.floor(s[1])); g = np.arange(-n, n + 2); XX, YY = np.meshgrid(x0 + g, y0 + g)
        val, dr = np.zeros(XX.shape), np.zeros(XX.shape + (2,)); cnt = np.zeros(XX.shape)
        if two is not None and ch == 1:
            for e in (0, 1): m = (XX + YY) % 2 == e; dr[m] = two[e]; val[m] = map_coordinates(sp[1], [(YY - s[1] + c - two[e][1])[m], (XX - s[0] + c - two[e][0])[m]], order=3, prefilter=False, mode='nearest')
        else:
            for k, o in enumerate(OFF):
                px, py = (XX + o[0]) % 2, (YY + o[1]) % 2; col = np.where(px + py == 0, 0, np.where(px + py == 2, 2, 1)); m = col == ch
                val[m] += map_coordinates(sp[ch], [(YY - s[1] + c - r[k][1])[m], (XX - s[0] + c - r[k][0])[m]], order=3, prefilter=False, mode='nearest'); dr[m] += r[k]; cnt[m] += 1
            val /= cnt; dr /= cnt[..., None]
        if comp: gy, gx = np.gradient(val); val = val + dr[..., 0] * gx + dr[..., 1] * gy
        fx, fy = s[0] - x0, s[1] - y0; wx, wy = cr(fx), cr(fy); i = np.arange(n - half, n + half + 1)
        t = sum(wx[a] * val[:, i + a - 1] for a in range(4)); out[..., ch] = sum(wy[a] * t[i + a - 1] for a in range(4))
    return np.rot90(out, 1)
def moved(sp, r, src, comp=False, half=4, srcb=None): return put(sp, r, src, comp, half, srcb) - put(sp, np.zeros((4, 2)), src, False, half, srcb)
def record(path):
    g = json.load(open(path))['groups']; return {q['frame']: np.array([[0, 0]] + [m['residual'] for m in sorted(q['members'], key=lambda m: m['member'])]) for q in g}, g
