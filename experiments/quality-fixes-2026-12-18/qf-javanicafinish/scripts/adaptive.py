"""Develop's Adaptive (balance), measured on a master without a desktop.

    python adaptive.py make  <master.tiff> <recipe json with the global settings and Adaptive's parameters> <exposure> <out json>
    python adaptive.py check <master.tiff> <recipe json as a desktop measured it> [<exposure to break it with>]

A port to numpy of `strehl-edit` `adaptive-spatial.rs` (`analyze_spatial`, `build_field`), `adaptive.rs` (`sample_indices`,
`statistics`), `recipe.rs` (`Adjustments::apply`), `image.rs` (`DisplayBaseline::place`) and `spatial.rs`
(`SpatialTreatment::apply`), whole image only, with single precision as the Rust code has it. Only the options of the
owner's recipes are ported: no tone range, no glint compression, no regions. `check` measures again on a master whose
recipe a desktop measured and compares the curves: this is the port's proof. It must fail with the wrong exposure.
"""
import json
import re
import struct
import sys

import numpy as np
import tifffile

F = np.float32
LUM = np.array([0.2126, 0.7152, 0.0722], F)
LEVELS, LOG_MIN, LOG_MAX = 33, F(-12), F(4)


def luma(v):
    return LUM[0] * v[..., 0] + LUM[1] * v[..., 1] + LUM[2] * v[..., 2]


def dec(h, n):
    return np.array(struct.unpack('>%df' % n, bytes.fromhex(h.split(':')[1])), F)


def enc(v):
    return 'f32hex:' + np.asarray(v, '>f4').tobytes().hex()


def baseline(path):
    with tifffile.TiffFile(path) as t:
        d = t.pages[0].tags['ImageDescription'].value
    return json.loads(re.search(r'DisplayBaseline: (\{.*\})', d).group(1))


def sample_indices(w, h, budget=16384):
    cols = min(max(int(np.floor((budget * w / h) ** 0.5 + 0.5)), 1), w)
    rows = min(max(budget // cols, 1), h)
    M = (1 << 64) - 1
    out = []
    for y in range(rows):
        y0, y1 = y * h // rows, (y + 1) * h // rows
        for x in range(cols):
            x0, x1 = x * w // cols, (x + 1) * w // cols
            seed = (y * cols + x + 0x9e3779b97f4a7c15) & M
            k = ((seed ^ (seed >> 30)) * 0xbf58476d1ce4e5b9) & M
            out.append((y0 + (k >> 32) % (y1 - y0), x0 + k % (x1 - x0)))
    return np.array(out)


def place(v, b):
    n = np.maximum(luma(v), F(0.0722) * v.max(-1))
    s = F(1) / (F(b['white']) - F(b['black']))
    y = (n - F(b['black'])) * s
    soft = F(.5) * (y + np.sqrt(y * y + F(.004) * F(.004)))
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.minimum(soft / n, s) * F(b['exposure_gain'])
    return np.where((n > 0)[..., None], v * g[..., None], F(0)).astype(F)


def adjust(v, g):
    k = {a: F(g.get(a, 0.0)) for a in ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'vibrance',
                                       'saturation', 'temperature', 'tint')}
    if not any(k.values()):
        return v
    gain, warm, green = np.exp2(k['exposure']), np.exp2(k['temperature'] * F(.005)), np.exp2(-k['tint'] * F(.005))
    v = np.stack([v[..., 0] * gain * warm, v[..., 1] * gain * green, v[..., 2] * gain / warm], -1).astype(F)
    y = np.maximum(luma(v), F(0))
    ok = y > 1e-12
    yy = np.where(ok, y, F(1))
    t = yy / (yy + F(.18))
    stops = (k['shadows'] * (1 - t) ** 2 + k['highlights'] * t ** 2 + k['blacks'] * (1 - t) ** 6 + k['whites'] * t ** 6) * F(.02)
    mapped = F(.18) * np.power(yy / F(.18), np.exp2(k['contrast'] * F(.005))) * np.exp2(stops)
    v = np.where(ok[..., None], v * (mapped / yy)[..., None], v).astype(F)
    y, mx, mn = luma(v), np.maximum(v.max(-1), F(0)), v.min(-1)
    c = np.where(mx > 1e-8, (mx - mn) / np.maximum(mx, F(1e-8)), F(0))
    sat = max(F(1) + k['saturation'] * F(.01), F(0)) * np.maximum(F(1) + k['vibrance'] * F(.01) * np.clip(1 - c, 0, 1), 0)
    return (y[..., None] + (v - y[..., None]) * sat[..., None]).astype(F)


def styled(v, b):
    c = F(b['contrast'])
    p = np.maximum(v, 0)
    x = np.where(p <= F(.0031308), p * F(12.92), F(1.055) * np.power(p, F(1 / 2.4)) - F(.055))
    s = np.where(x <= 1, x + (x * x * (3 - 2 * x) - x) * c, 1 + (x - 1) * max(F(1) - c, F(.01)))
    r = np.where(s <= F(.04045), s / F(12.92), np.power((np.maximum(s, 0) + F(.055)) / F(1.055), F(2.4)))
    return np.where(v < 0, v, r).astype(F)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def blur(a, axis, passes):
    for _ in range(passes):
        n = a.shape[axis]
        i = np.arange(n)
        a = (np.take(a, np.maximum(i - 1, 0), axis) * F(.25) + a * F(.5) + np.take(a, np.minimum(i + 1, n - 1), axis) * F(.25)).astype(F)
    return a


def quant(v):
    x = np.asarray(v, F) * F(4096)
    return (np.sign(x) * np.floor(np.abs(x) + F(.5)) / F(4096)).astype(F)


class Field:
    """Tone curves and colour gains [y][x][level]; `apply` is SpatialTreatment::apply at amount 1 over the whole image."""

    def __init__(self, tone, color, ceiling):
        self.tone, self.color, self.ceiling = tone, color, F(ceiling)

    def at(self, g, uv, y):
        h, w, L = g.shape
        x, yy = np.clip(uv[:, 0] * F(w - 1), 0, w - 1), np.clip(uv[:, 1] * F(h - 1), 0, h - 1)
        z = np.clip((np.log2(np.maximum(y, F(1e-12))) - LOG_MIN) / (LOG_MAX - LOG_MIN) * F(L - 1), 0, L - 1)
        ix, iy, iz = np.minimum(x.astype(int), w - 2), np.minimum(yy.astype(int), h - 2), np.minimum(z.astype(int), L - 2)
        tx, ty, tz = (x - ix).astype(F), (yy - iy).astype(F), (z - iz).astype(F)

        def a(q, r):
            return g[r, q, iz] * (1 - tz) + g[r, q, iz + 1] * tz
        return (a(ix, iy) * (1 - tx) + a(ix + 1, iy) * tx) * (1 - ty) + (a(ix, iy + 1) * (1 - tx) + a(ix + 1, iy + 1) * tx) * ty

    def apply(self, rgb, uv):
        y = luma(rgb)
        go = y > 0
        yy = np.where(go, y, F(1))
        mx = np.maximum(rgb.max(-1), 0)
        floor = smooth((y - F(.002)) / F(.025))
        ev = self.at(self.tone, uv, yy)
        head = np.where(ev > 0, smooth((self.ceiling - mx) / (self.ceiling * F(.45))), F(1))
        g = np.exp2(ev * floor * head)
        g = np.where(mx <= self.ceiling, np.minimum(g, self.ceiling / np.maximum(mx, F(1e-12))), np.minimum(g, F(1)))
        t = rgb * g[:, None]
        ny = y * g
        mx, mn = np.maximum(t.max(-1), 0), np.maximum(t.min(-1), 0)
        inc = (self.at(self.color, uv, yy) - 1) * floor * np.maximum(1 - (mx - mn) / np.maximum(mx, F(1e-12)), 0)
        top = np.maximum(self.ceiling, mx)
        d = t - ny[:, None]
        with np.errstate(divide='ignore', invalid='ignore'):
            up = np.where(d > 0, np.maximum((top[:, None] - t) / d, 0), np.inf).min(-1)
            dn = np.where(d < 0, np.maximum(-t / d, 0), np.inf).min(-1)
        inc = np.minimum(inc, np.minimum(up, dn))
        return np.where(go[:, None], t + d * inc[:, None], rgb).astype(F)


def measure(master, recipe, ev=None):
    m = tifffile.memmap(master)
    H, W = m.shape[:2]
    b = baseline(master)
    g = dict(recipe['global'])
    if ev is not None:
        g['exposure'] = float(ev)
    P = recipe['spatial'][0]['parameters']
    assert not P.get('glint_compression') and P.get('tone_range', 'all') == 'all' and not recipe.get('regions')
    ceiling = F(recipe['hdr']['peak_nits']) / F(recipe['hdr']['reference_white_nits'])
    ix = sample_indices(W, H)
    raw = np.array(m[ix[:, 0], ix[:, 1]], F)
    uv = np.stack([(ix[:, 1].astype(F) + F(.5)) / F(W), (ix[:, 0].astype(F) + F(.5)) / F(H)], -1).astype(F)
    rgb = adjust(place(raw, b), g)
    # statistics on the developed samples: only whether the structure is measured at all
    yd = np.maximum(luma(styled(rgb, b)), 0)
    q = lambda v, f: np.sort(v)[int(np.floor((v.size - 1) * f + .5))]                       # noqa: E731
    p10, p90, p99 = q(yd, .1), q(yd, .9), q(yd, .99)
    dis = max(abs(np.log2(max(q(yd[0::2], f), .001) / max(q(yd[1::2], f), .001))) for f in (.5, .9))
    rng = max(np.log2(max(p90, 1e-4) / max(p10, 1e-4)), 0)
    structure = not (p90 - p10 < .002 or rng < .18) and not p99 < .008 and dis <= .75
    asp = W / H
    w, h = (20, int(np.clip(np.floor(20 / asp + .5), 2, 20))) if asp >= 1 else (int(np.clip(np.floor(20 * asp + .5), 2, 20)), 20)
    y = np.maximum(luma(rgb), 0)
    use = y >= .002
    r, u, yy = rgb[use], uv[use], y[use]
    log = np.log2(yy)
    x, v = np.clip(u[:, 0] * F(w - 1), 0, w - 1), np.clip(u[:, 1] * F(h - 1), 0, h - 1)
    z = np.clip((log - LOG_MIN) / (LOG_MAX - LOG_MIN) * F(LEVELS - 1), 0, LEVELS - 1)
    a, c, d = np.minimum(x.astype(int), w - 2), np.minimum(v.astype(int), h - 2), np.minimum(z.astype(int), LEVELS - 2)
    tx, ty, tz = x - a, v - c, z - d
    mx, mn = np.maximum(r.max(-1), 0), r.min(-1)
    ch = np.where(mx > 1e-8, np.clip((mx - np.maximum(mn, 0)) / np.maximum(mx, F(1e-8)), 0, 1), 0)
    col = ((ch >= .08) & (ch < .9) & (mx - mn > .025)).astype(F)
    mom = np.stack([np.ones_like(log), log, log * log, col], -1).astype(F)
    grid = np.zeros((h, w, LEVELS, 4), np.float64)
    for dx, wx in ((0, 1 - tx), (1, tx)):
        for dy, wy in ((0, 1 - ty), (1, ty)):
            for dz, wz in ((0, 1 - tz), (1, tz)):
                np.add.at(grid, (c + dy, a + dx, d + dz), mom * (wx * wy * wz)[:, None])
    rg = blur(grid.astype(F), 2, 1)
    fine = blur(blur(rg, 1, 2), 0, 2)
    broad = blur(blur(fine, 1, 10), 0, 10)
    glob = rg.sum((0, 1))
    colored = glob[:, 3].sum() / max(glob[:, 0].sum(), F(1e-10))
    mean = lambda q: q[..., 1] / np.maximum(q[..., 0], F(1e-10))                             # noqa: E731
    presence = None
    if structure and P['presence'] > 0:
        li = np.sort(np.log2(luma(rgb)[luma(rgb) > .025]))
        if li.size >= 64:
            lo, hi = li[int((li.size - 1) * F(.1))], li[int((li.size - 1) * F(.9))]
            if hi - lo >= .35:
                presence = ((lo + hi) * F(.5), F(.65) * F(P['presence']) * np.clip(F(4) / (hi - lo), F(.45), F(1)))
    zlog = LOG_MIN + (LOG_MAX - LOG_MIN) * np.arange(LEVELS, dtype=F) / F(LEVELS - 1)
    ok = (fine[..., 0] >= .01) & (broad[..., 0] >= .01)
    fm = mean(fine)
    var = np.maximum(fine[..., 2] / np.maximum(fine[..., 0], F(1e-10)) - fm ** 2, 0)
    sup = np.clip(var / F(.08), 0, 1)
    con = np.clip(zlog - fm, -.7, .7) * F(P['local_contrast']) * F(.6)
    bal = np.clip(mean(glob) - mean(broad), -.65, .65) * F(P['balance']) * F(.65)
    tone = np.where(ok, quant(np.clip((con + bal) * sup, -.45, .45)), F(0))
    cs, cw = np.where(ok, fine[..., 3], 0).sum(-1), np.where(ok, fine[..., 0], 0).sum(-1)
    gain = quant(1 + (F(.14) + F(.06) * F(P['presence'])) * F(P['color']) * np.clip(cs / np.maximum(cw, F(1e-10)), 0, 1)) \
        if colored >= .05 else np.ones((h, w), F)
    if presence:
        tone = quant(np.clip(tone + presence[1] * np.tanh((zlog - presence[0]) / F(1.35)), -.8, .8))
    for k in range(1, LEVELS):
        tone[..., k] = np.maximum(tone[..., k], tone[..., k - 1] - F(.25))
    if not structure:
        tone[:], gain[:] = 0, 1
    prot = F(P['shadow_protection'])
    tw = (1 - prot * (1 - smooth((zlog + 6) / F(3)))).astype(F)
    assert prot > 0, 'only the version 2 field is ported'
    color = (1 + (gain[..., None] - 1) * tw).astype(F)
    want = luma(rgb).astype(np.float64).sum()

    def shifted(s):
        t = (tone + F(s)) * tw
        return (np.clip(t, -1, 1) if P['presence'] > 0 else t).astype(F)
    lo, hi = -.5, .5
    for _ in range(14):
        mid = (lo + hi) / 2
        got = luma(Field(shifted(mid), color, ceiling).apply(rgb, uv)).astype(np.float64).sum()
        lo, hi = (lo, mid) if got > want else (mid, hi)
    zero = not structure or (P['balance'] == 0 and P['local_contrast'] == 0 and P['presence'] == 0)
    t = shifted(0 if zero else (lo + hi) / 2)
    if P['highlight_compression'] > 0:
        dv = np.exp2(zlog) * np.exp2(t)
        knee = ceiling * F(.55)
        ex = np.maximum(dv - knee, 0)
        cp = knee + ex / (1 + F(P['highlight_compression']) * ex / (ceiling - knee))
        t = np.clip(t + np.where(ex > 0, np.maximum(np.log2(cp / dv), -.75), 0), -1, 1).astype(F)
    info = dict(structure=bool(structure), p10=float(p10), p90=float(p90), p99=float(p99), disagreement=float(dis),
                coloured=float(colored), presence=[float(v) for v in presence] if presence else None,
                centering=float((lo + hi) / 2), white=b['white'], samples=len(ix), exposure=g['exposure'])
    s = dict(recipe['spatial'][0], version=2, target_region=None, amount=1.0, bounds=[[0.0, 0.0], [1.0, 1.0]], width=w, height=h,
             levels=LEVELS, log_min=-12.0, log_max=4.0, tone_ev=enc(t), color_gain=enc(color), delivery_ceiling=float(ceiling),
             centering_ev=0.0)
    return s, t, color, info


if __name__ == '__main__':
    op, master, rec = sys.argv[1:4]
    R = json.load(open(rec, encoding='utf-8'))
    if op == 'check':
        s, t, c, info = measure(master, R, sys.argv[4] if len(sys.argv) > 4 else None)
        o = R['spatial'][0]
        T, C = (dec(o[k], t.size).reshape(t.shape) for k in ('tone_ev', 'color_gain'))
        print(json.dumps(info))
        print('tone_ev: largest difference %.5f stops, 99.9 %% %.5f, bits equal %.2f %%; range desktop %.3f..%.3f, port %.3f..%.3f' % (
            np.abs(T - t).max(), np.percentile(np.abs(T - t), 99.9), 100 * (T == t).mean(), T.min(), T.max(), t.min(), t.max()))
        print('color_gain: largest difference %.5f; range desktop %.3f..%.3f' % (np.abs(C - c).max(), C.min(), C.max()))
    else:
        s, t, c, info = measure(master, R, sys.argv[4])
        out = {k: v for k, v in R.items() if k not in ('heals', 'scale_bar', 'backdrop', 'ground_key_seeded')}
        out['global'] = dict(R['global'], exposure=float(sys.argv[4]))
        out['spatial'], out['regions'] = [s], []
        json.dump(out, open(sys.argv[5], 'w', newline='\n'), indent=1)
        print(json.dumps(info), 'tone %.3f..%.3f' % (t.min(), t.max()), 'colour to %.3f' % c.max())
