"""A third local design, built on what the product's Glints control already computes: the local BODY level
as a block median (robust to glints), and a law on each pixel's distance above it.

  out_log = l                                   for l - b <= knee (the body and everything near it: untouched)
          = b + knee + beta (l - b - knee)      above (glints: their height over the local body compressed)
b(x): the median of log2 luminance over the subject's pixels in 32 px blocks, 3 x 3 smoothed, bilinear between
blocks. Nothing but a glint moves, so there is no base to leak across an edge and no halo to make.

  python glintlaw.py <name> <scene pickle> <beta> [knee stops]   -> planted-texture transfer and crops
"""
import json, pathlib, pickle, sys
import numpy as np
from scipy import ndimage as ndi
import rl, tone, matte, pipe

BLK = 32


def body_field(l, k):
    """Block medians of l over subject pixels -> smooth field the size of l."""
    H, W = l.shape
    hh, ww = H // BLK, W // BLK
    a = l[:hh * BLK, :ww * BLK].reshape(hh, BLK, ww, BLK).transpose(0, 2, 1, 3).reshape(hh, ww, BLK * BLK)
    m = (k[:hh * BLK, :ww * BLK] > 0.5).reshape(hh, BLK, ww, BLK).transpose(0, 2, 1, 3).reshape(hh, ww, BLK * BLK)
    a = np.where(m, a, np.nan)
    with np.errstate(all='ignore'):
        med = np.nanmedian(a, -1)
    ok = m.mean(-1) > 0.1
    med = np.where(ok, med, np.nan)
    # fill empty blocks from their neighbours, then smooth 3 x 3
    w = np.isfinite(med).astype(np.float32)
    v = np.where(np.isfinite(med), med, 0.0).astype(np.float32)
    for _ in range(64):
        if w.min() > 0:
            break
        vs, ws = ndi.uniform_filter(v * w, 3, mode='nearest'), ndi.uniform_filter(w, 3, mode='nearest')
        fill = np.where(ws > 0, vs / np.maximum(ws, 1e-9), 0.0)
        v = np.where(w > 0, v, fill)
        w = np.where(w > 0, w, (ws > 0).astype(np.float32))
    v = ndi.uniform_filter(v, 3, mode='nearest')
    yy = (np.arange(H) + 0.5) / BLK - 0.5
    xx = (np.arange(W) + 0.5) / BLK - 0.5
    Y, X = np.meshgrid(yy, xx, indexing='ij')
    return ndi.map_coordinates(v, [Y, X], order=1, mode='nearest')


def apply(pb, k, beta, knee=2.0):
    l = tone.logl(pb)
    b = body_field(l, k)
    d = l - b
    o = np.where(d > knee, b + knee + beta * (d - knee), l)
    return pb * np.exp2(o - l)[..., None].astype(np.float32)


if __name__ == '__main__':
    name, scp, beta = sys.argv[1], sys.argv[2], float(sys.argv[3])
    knee = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
    d = rl.SCRATCH / 'm' / name
    m = rl.Master(d / 'master.tiff')
    mt = matte.Matte(d / 'key-on.tiff', d / 'key-off.tiff')
    S = pickle.load(open(scp, 'rb'))
    gain, top, piv = S['gain'], S['top'] * S['gain'], float(np.log2(S['target']))
    # the brightest sample sits `g` stops over its body at most: the top after the law
    gmax = np.log2(top) - piv
    top_m = 2.0 ** (piv + knee + beta * max(gmax - knee, 0))
    T = 1024
    rng = np.random.default_rng(11)
    ZONES = [('dark', 0, 0.02), ('mid', 0.02, 0.25), ('bright', 0.25, 1.0), ('glint', 1.0, 1e9)]
    cands = []
    for y in range(256, m.H - T - 255, 768):
        for x in range(256, m.W - T - 255, 768):
            kk = mt.rows(y, y + T, x, x + T)[::8, ::8]
            cands.append((float((kk > 0.99).mean()), x, y))
    cands.sort(reverse=True)
    good = [q for q in cands if q[0] > 0.3]
    tiles = good[::max(1, len(good) // 6)][:6]
    acc = {}
    for share, x, y in tiles:
        v = m.crop(x, y, T, T)
        k = mt.rows(y, y + T, x, x + T)
        t = ndi.gaussian_filter(rng.normal(0, 1, (T, T)), 1.0) - ndi.gaussian_filter(rng.normal(0, 1, (T, T)), 3.0)
        t = (t / t.std() * 0.05).astype(np.float32)
        subj = ndi.binary_erosion(k > 0.99, iterations=4)
        subj[:32] = subj[-32:] = False
        subj[:, :32] = subj[:, -32:] = False
        y0 = ndi.gaussian_filter(rl.luma(m.place(v)), 4)
        outs = []
        for vv in (v, v * np.exp2(t)[..., None]):
            pb = pipe.deveil(vv, S['ped'], S['sy']) * np.float32(gain)
            pm = apply(pb, k, beta, knee)
            outs.append((pm, pipe.finish_lum(pm, 0.5, top_m, m.limit(), m.contrast)))
        dl = tone.logl(outs[1][0]) - tone.logl(outs[0][0])
        dc = (rl.luma(outs[1][1]) - rl.luma(outs[0][1])) * 255.0
        for zn, lo, hi in ZONES:
            msk = subj & (y0 >= lo) & (y0 < hi)
            if msk.sum() < 2000:
                continue
            tt = t[msk].astype(np.float64)
            q = acc.setdefault(zn, np.zeros(4))
            q += (float((dl[msk] * tt).sum()), float((tt * tt).sum()), float((dc[msk].astype(np.float64) ** 2).sum()), int(msk.sum()))
    res = {}
    for zn, q in acc.items():
        res[zn] = {'log_gain': q[0] / q[1], 'codes_per_stop': float(np.sqrt(q[2] / q[3]) / 0.05)}
        print('M glint law beta %.2f knee %.1f  %-7s | log gain %.3f | codes per stop %6.1f' % (beta, knee, zn, res[zn]['log_gain'], res[zn]['codes_per_stop']))
    (pathlib.Path(__file__).resolve().parent / 'results' / ('glintlaw-%s-b%.2f.json' % (name, beta))).write_text(json.dumps({'beta': beta, 'knee': knee, 'rows': res, 'tiles': tiles}, indent=1))
    for x, y, s in ((5888, 3072, 500), (7150, 2600, 500)) if name == 'scarab' else ((3600, 3200, 500),):
        x0, y0 = x + s // 2 - T // 2, y + s // 2 - T // 2
        v = m.crop(x0, y0, T, T)
        k = mt.rows(y0, y0 + T, x0, x0 + T)
        pb = pipe.deveil(v, S['ped'], S['sy']) * np.float32(gain)
        pm = apply(pb, k, beta, knee)
        sl = (slice(y - y0, y - y0 + s), slice(x - x0, x - x0 + s))
        P = pipe.finish_ok(pb[sl], 0.5, top, m.contrast) * k[sl][..., None]
        Mx = pipe.finish_ok(pm[sl], 0.5, top_m, m.contrast) * k[sl][..., None]
        out = rl.SHARED / ('%s-x%d-y%d-s%d-P-M%.1f.png' % (name, x, y, s, beta))
        rl.strip(out, [P, Mx])
        print(out)
