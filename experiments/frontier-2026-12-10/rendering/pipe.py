"""The proposed rendering chain as a prototype, stage by stage, beside the product's.

CORRECTED 2026-12-10: `deveil` (the ground's median subtracted from every pixel) is the first version and is
withdrawn for subject pixels (rendering.md 3j, after veil.md 1.2-1.7). `Scene.body` still applies it so the
recorded C rows can be reproduced; the proposed chain is black point 0 (`pedestal_ab.py` variant N,
`final_look.py`).

  ground     per-channel pedestal and noise of the keyed-out ground (master units)
  deveil     subtract the pedestal; shrink what is left toward zero below the ground's noise (one gain per pixel)
  body       one exposure gain that puts the subject's median luminance on a target ("Body")
  relief     optional local operator (tone.py): large-scale range and glint-to-body gap compressed, detail kept
  shoulder   on LUMINANCE: identity below the knee, a logarithmic roll-off above it that lands the picture's
             brightest sample on 1; channels scaled together (so a bright saturated colour leaves the gamut)
  gamut      the product's knee, then a blend toward the grey of equal luminance: a glint's core goes to
             white as it gets brighter, hue held in linear light ("path to white")
  encode     sRGB transfer; the display contrast curve applied to luminance (one gain per pixel), not per channel
"""
import numpy as np
from scipy import optimize

import rl
import tone


def ground_stats(master, mt, step=4):
    """Per-channel median and robust sigma of the ground (matte == 0), master units, on a lattice."""
    vals = []
    for y0 in range(0, master.H, 512):
        y1 = min(master.H, y0 + 512)
        k = mt.rows(y0, y1)[::step, ::step]
        v = np.asarray(master.px[y0:y1:step, ::step], np.float32)
        vals.append(v[k == 0])
    g = np.concatenate(vals)
    if len(g) < 1000:
        return np.zeros(3, np.float32), np.zeros(3, np.float32), 0.0, 0
    ped = np.median(g, 0)
    sig = 1.4826 * np.median(np.abs(g - ped), 0)
    y = rl.luma(g - ped)
    sy = 1.4826 * np.median(np.abs(y - np.median(y)))
    return ped.astype(np.float32), sig.astype(np.float32), float(sy), len(g)


def deveil(v, ped, sy, k=3.0):
    """Master samples less the ground pedestal, shrunk below k sigma of the ground's luminance noise."""
    w = v - ped
    y = np.maximum(rl.luma(w), 0)
    t = k * sy
    g = y * y / (y * y + t * t) if t > 0 else np.ones_like(y)
    return w * g[..., None].astype(np.float32)


def log_shoulder(Y, knee, top):
    """Identity to `knee`; above it knee + (1-knee) log(1 + a (Y-knee)) / log(1 + a (top-knee)), slope 1 at the knee."""
    if top <= 1.0:
        return Y
    span = top - knee
    room = 1.0 - knee
    # slope at the knee: room * a / log(1 + a span) = 1
    f = lambda a: room * a / np.log1p(a * span) - 1.0
    a = optimize.brentq(f, 1e-6, 1e6)
    out = np.where(Y > knee, knee + room * np.log1p(a * np.maximum(Y - knee, 0)) / np.log1p(a * span), Y)
    return np.minimum(out, 1.0)


def exp_shoulder(Y, knee):
    room = 1 - knee
    with np.errstate(over='ignore'):
        return np.where(Y > knee, knee + room * (1 - np.exp(-(Y - knee) / room)), Y)


def finish_lum(p, knee, top, limit, contrast, shoulder='log', white_mix=1.0, style_on='luma'):
    """The proposed finish. `white_mix` 1: shoulder on luminance (cores go white); 0: on the largest channel
    (the product's, colour kept, plateaus); between: the two results blended in linear light."""
    Y = np.maximum(rl.luma(p), 1e-12)
    M = np.maximum(p.max(-1), 1e-12)
    sh = (lambda t: log_shoulder(t, knee, top)) if shoulder == 'log' else (lambda t: exp_shoulder(t, knee))
    a = p * (sh(Y) / Y)[..., None]
    if white_mix < 1.0:
        topm = top * 1.0
        b = p * (sh(M) / M)[..., None] if shoulder != 'log' else p * (log_shoulder(M, knee, topm) / M)[..., None]
        v = white_mix * a + (1 - white_mix) * b
    else:
        v = a
    v = rl.gamut_map(rl.knee_fn(v, limit))
    if style_on == 'channel':
        return rl.style(rl.srgb_encode(v), contrast)
    if style_on == 'ratio':
        return style_ratio(v, contrast)
    yl = np.maximum(rl.luma(v), 1e-12)
    ye = rl.srgb_encode(yl)
    g = rl.srgb_decode(rl.style(ye, contrast)) / yl
    return rl.srgb_encode(np.clip(v * g[..., None], 0, 1))


def style_ratio(v, contrast, kappa=1.0):
    """The display contrast curve T on coded luminance, with each channel's coded ratio to the luminance raised to
    the curve's log-log slope there: out_c = T(x_Y) (x_c / x_Y)^(1 + kappa (gamma - 1)), gamma = x T'(x) / T(x).
    To first order in the channel differences this is the per-channel curve (same saturation), but the
    direction of the colour in log-ratio space is kept, so the hue does not turn with exposure."""
    x = rl.srgb_encode(v)
    xy = np.maximum(rl.srgb_encode(np.maximum(rl.luma(v), 0)), 1e-6)
    T = rl.style(xy, contrast)
    dT = 1 + contrast * (6 * xy - 6 * xy * xy - 1)
    gam = 1 + kappa * (xy * dT / np.maximum(T, 1e-9) - 1)
    r = np.maximum(x, 1e-7) / xy[..., None]
    out = T[..., None] * np.power(r, gam[..., None])
    # anything pushed over 1 comes back along the grey of equal coded luminance
    over = out.max(-1)
    t = np.where(over > 1, (over - 1) / np.maximum(over - T, 1e-9), 0.0)
    out = out + (T[..., None] - out) * np.clip(t, 0, 1)[..., None]
    return np.clip(np.where(v.max(-1, keepdims=True) > 0, out, 0.0), 0, 1)


class Scene:
    """One master with its key matte, ground statistics, body gain and (optionally) a relief lattice."""

    def __init__(self, master, mt, target=0.08, pct=50.0, shrink_k=3.0):
        self.m, self.mt = master, mt
        self.ped, self.sig, self.sy, n = ground_stats(master, mt)
        self.shrink_k = shrink_k
        # subject luminance distribution after de-veiling (master units), matte-weighted, on a lattice
        ys, ws, tops = [], [], []
        for y0 in range(0, master.H, 512):
            y1 = min(master.H, y0 + 512)
            k = mt.rows(y0, y1)[::3, ::3]
            v = self.dv(np.asarray(master.px[y0:y1:3, ::3], np.float32))
            y = rl.luma(v)
            ys.append(y[k > 0.5])
            tops.append(float(y.max()))
        ys = np.concatenate(ys)
        self.median = float(np.percentile(ys, pct))
        self.top_master = max(tops)
        self.p999 = float(np.percentile(ys, 99.9))
        self.target = target
        self.gain = target / self.median
        self.lat = None
        print('scene: ground pedestal', self.ped, 'sigma', self.sig, 'luma sigma %.3g (n %d); subject median %.5f, p99.9 %.3f, top %.2f; body gain %.2f (%.2f stops)'
              % (self.sy, n, self.median, self.p999, self.top_master, self.gain, np.log2(self.gain)))

    def dv(self, v):
        return deveil(v, self.ped, self.sy, self.shrink_k)

    def body(self, v):
        """Master samples -> de-veiled, body-placed linear."""
        return self.dv(v) * np.float32(self.gain)

    def build_relief(self, c=0.6, **kw):
        outer = self

        class Placed:
            H, W, px = self.m.H, self.m.W, self.m.px

            @staticmethod
            def place(v):
                return outer.body(v)
        self.lat = tone.build(Placed, self.mt.rows, c=1.0, target=self.target, **kw)  # statistics only
        self.set_relief(c)
        return self.lat

    def set_relief(self, c_hi, c_lo=1.0, min_slope=0.35):
        """Recompute the lattice's EV from its base B: levels above the body compressed by c_hi, below by c_lo."""
        lat = self.lat
        levels = tone.Z0 + tone.DZ * np.arange(tone.NZ)
        B = lat['B'].astype(np.float64)
        piv = np.log2(self.target)
        d = B - piv
        out = piv + np.where(d > 0, c_hi, c_lo) * d + (levels[None, None, :] - B)
        anchor = np.argmax(lat['w'], -1)
        step = min_slope * tone.DZ
        for z in range(1, tone.NZ):
            up = z > anchor
            out[..., z] = np.where(up, np.maximum(out[..., z], out[..., z - 1] + step), out[..., z])
        for z in range(tone.NZ - 2, -1, -1):
            dn = z < anchor
            out[..., z] = np.where(dn, np.minimum(out[..., z], out[..., z + 1] - step), out[..., z])
        lat['ev'] = (out - levels[None, None, :]).astype(np.float32)
        lat['c'] = c_hi
        return lat

    def top(self, relief):
        """The brightest placed luminance the shoulder must land on 1."""
        t = self.top_master * self.gain
        if relief and self.lat is not None:
            piv = np.log2(self.target)
            t = 2.0 ** (piv + self.lat['c'] * (np.log2(t) - piv))
        return float(t)

    def render(self, v, x0=0, y0=0, scale=1, relief=True, knee=0.5, white_mix=1.0, shoulder='log', style_on='luma', matte=None):
        p = self.body(v)
        if relief and self.lat is not None:
            p = tone.apply(self.lat, p, x0, y0, scale=scale)
        if style_on == 'oklab':
            d = finish_ok(p, knee, self.top(relief), self.m.contrast, limit=self.m.limit())
        else:
            d = finish_lum(p, knee, self.top(relief), self.m.limit(), self.m.contrast, shoulder=shoulder, white_mix=white_mix, style_on=style_on)
        return d if matte is None else d * matte[..., None]


def finish_ok(p, knee, top, contrast, kappa=1.0, white=1.0, limit=None):
    """The finish in OKLab: one tone curve on lightness, chroma carried at constant hue, the gamut reached by
    reducing chroma at constant lightness and hue.

    Y  = luminance; Y1 = log shoulder (knee, top); x = sRGB code of Y1; T = contrast curve of x;
    Yd = decode(T): the display luminance. Lightness in = cbrt-like OKLab L of the placed colour, lightness
    out Ld = L (Yd / Y)^(1/3) (exact for a neutral). Chroma out = C (Ld / L) k, k = 1 + kappa (gamma - 1) with
    gamma the contrast curve's log-log slope at x (the saturation the per-channel curve gave, to first order).
    Then chroma is reduced until the colour is inside sRGB (bisection here; closed forms exist). `white` < 1
    holds part of the chroma back from that reduction by lowering the lightness instead (0 = keep colour, darker).
    """
    p = np.asarray(p, np.float64)
    # A scene colour outside the gamut first passes the product's knee (the largest channel kept, the others
    # drawn toward it) and any channel still negative is set to zero. A colour with one positive channel then
    # has positive luminance: it is toned at its own level and comes out saturated, never black (the product's
    # placement returns black for non-positive luminance).
    if limit is not None:
        p = rl.knee_fn(p, limit)
    p = np.maximum(p, 0.0)
    lab = rl.oklab(p)
    Y = np.maximum(rl.luma(p), 1e-12)
    Y1 = log_shoulder(Y, knee, top)
    x = rl.srgb_encode(Y1)
    T = rl.style(x, contrast)
    dT = 1 + contrast * (6 * x - 6 * x * x - 1)
    gam = 1 + kappa * (x * dT / np.maximum(T, 1e-9) - 1)
    Yd = rl.srgb_decode(T)
    s = np.cbrt(Yd / Y)
    lab_d = lab * s[..., None]
    lab_d[..., 1:] *= gam[..., None]
    lab_d[..., 0] = np.minimum(lab_d[..., 0], 1.0)
    rgb = rl.oklab_inv(lab_d)
    flat = rgb.reshape(-1, 3)
    labf = lab_d.reshape(-1, 3)
    bad = np.any((flat < 0) | (flat > 1), -1)
    if bad.any():
        q = labf[bad]
        lo, hi = np.zeros(len(q)), np.ones(len(q))
        for _ in range(20):
            mid = 0.5 * (lo + hi)
            t = q.copy()
            t[:, 1:] *= mid[:, None]
            r = rl.oklab_inv(t)
            ok = np.all((r >= 0) & (r <= 1), -1)
            lo = np.where(ok, mid, lo)
            hi = np.where(ok, hi, mid)
        t = q.copy()
        t[:, 1:] *= lo[:, None]
        flat[bad] = rl.oklab_inv(t)
    out = np.clip(flat.reshape(rgb.shape), 0, 1)
    out = np.where((p.max(-1, keepdims=True) > 0), out, 0.0)
    return rl.srgb_encode(out).astype(np.float32)
