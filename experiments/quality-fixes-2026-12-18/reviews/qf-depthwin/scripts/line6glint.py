"""qf-review-depthwin: line 6 (detail across depth) with and without glints masked; the builder's finding of
2026-12-19 (10 of 15 failing dragonfly tiles pass once glints are masked; the vein tile's loss is one 2 x 4 px glint).

    python -I line6glint.py <today> <arm> [grow px] [over]       arm may be 'blur07' (today blurred 0.7 px: control)

As audit.py: luma (BT.709), bands DoG 0.7-1.4 and 1.4-2.8 px, 64 px tiles, textured tiles = today's band-1 rms over
4 x the median band-1 rms of the smoothest lit tenth. The masked reading drops pixels within `grow` px (default 6,
past the bands' 2.8 px support) of a glint: largest channel over `over` (default 1.0) in today OR the arm. Per tile
the rms is taken over the unmasked pixels; tiles left with under a quarter of their pixels are dropped and counted.
Prints both readings and, per tile failing unmasked, the glint components inside it (today and arm peak luma, the
smallest channel of today's peak pixel).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

T = 64
STRIP = 512
PAD = 16
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def strip(m, y0, y1):
    H = m.shape[0]
    a0, a1 = max(y0 - PAD, 0), min(y1 + PAD, H)
    return np.asarray(m[a0:a1, :, :3]).astype(np.float32), y0 - a0, y0 - a0 + (y1 - y0)


def bands(y):
    g07 = ndi.gaussian_filter(y, 0.7)
    g14 = ndi.gaussian_filter(y, 1.4)
    g28 = ndi.gaussian_filter(y, 2.8)
    return g07 - g14, g14 - g28


def tsum(v):
    h, w = v.shape
    return v[:h // T * T, :w // T * T].reshape(h // T, T, w // T, T).sum(axis=(1, 3))


def main():
    pt, pa = sys.argv[1], sys.argv[2]
    grow = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    over = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
    mt = tifffile.memmap(pt, mode='r')
    ma = None if pa == 'blur07' else tifffile.memmap(pa, mode='r')
    H, W = mt.shape[:2]
    ty, tx = H // T, W // T
    keys = ('mt', 'n', 'nm', 'b1t', 'b1a', 'b2t', 'b2a', 'mb1t', 'mb1a', 'mb2t', 'mb2a')
    o = {k: np.zeros((ty, tx), np.float64) for k in keys}
    st = {}
    for y0 in range(0, ty * T, STRIP):
        y1 = min(y0 + STRIP, ty * T)
        at, s0, s1 = strip(mt, y0, y1)
        if ma is None:
            aa = np.stack([ndi.gaussian_filter(at[..., c], 0.7) for c in range(3)], -1)
        else:
            aa, _, _ = strip(ma, y0, y1)
        yt, ya = at @ LUMA, aa @ LUMA
        g = (at.max(-1) > over) | (aa.max(-1) > over)
        keep = ~ndi.binary_dilation(g, iterations=grow) if g.any() else np.ones_like(g)
        bt1, bt2 = bands(yt)
        ba1, ba2 = bands(ya)
        sl = (slice(s0, s1), slice(0, tx * T))
        r = slice(y0 // T, y1 // T)
        k = keep[sl].astype(np.float64)
        o['mt'][r] = tsum(yt[sl]) / (T * T)
        o['n'][r] = T * T
        o['nm'][r] = tsum(k)
        for nm, b in (('b1t', bt1), ('b1a', ba1), ('b2t', bt2), ('b2a', ba2)):
            v = b[sl].astype(np.float64) ** 2
            o[nm][r] = tsum(v)
            o['m' + nm][r] = tsum(v * k)
        if ma is not None:
            lab, n = ndi.label(g[sl])
            if n:
                for i, s in enumerate(ndi.find_objects(lab)):
                    cy = (s[0].start + y0) // T
                    cx = s[1].start // T
                    comp = lab[s] == i + 1
                    tsub, asub = at[sl][s], aa[sl][s]
                    lt, la = (tsub @ LUMA), (asub @ LUMA)
                    j = np.argmax(np.where(comp, lt, -np.inf))
                    jy, jx = np.unravel_index(j, comp.shape)
                    st.setdefault((cy, cx), []).append((int(comp.sum()), s[1].start, s[0].start + y0,
                                                        float(lt[comp].max()), float(la[comp].max()),
                                                        float(tsub[jy, jx].min())))
    lit = o['mt'] > 0.01
    b1t = np.sqrt(o['b1t'] / o['n'])
    rel = np.where(lit, b1t / np.maximum(o['mt'], 1e-9), np.inf)
    smooth = lit & (rel <= np.percentile(rel[lit], 10))
    tex = b1t > 4 * np.median(b1t[smooth])
    r1 = np.sqrt(o['b1a'] / np.maximum(o['b1t'], 1e-24))
    r2 = np.sqrt(o['b2a'] / np.maximum(o['b2t'], 1e-24))
    ok = o['nm'] >= 0.25 * T * T
    m1 = np.sqrt(o['mb1a'] / np.maximum(o['mb1t'], 1e-24))
    m2 = np.sqrt(o['mb2a'] / np.maximum(o['mb2t'], 1e-24))
    fail = tex & ((r1 < 0.85) | (r2 < 0.85))
    mfail = tex & ok & ((m1 < 0.85) | (m2 < 0.85))
    print('%s vs %s; glints: largest channel over %.2f in either, grown %d px' % (pt, pa, over, grow))
    print('unmasked: textured tiles %d; under 0.85 in either band %d; under 0.92 %d' % (
        tex.sum(), fail.sum(), (tex & ((r1 < 0.92) | (r2 < 0.92))).sum()))
    print('masked:   textured tiles kept %d (dropped, under a quarter unmasked: %d); under 0.85 %d; under 0.92 %d' % (
        (tex & ok).sum(), (tex & ~ok).sum(), mfail.sum(), (tex & ok & ((m1 < 0.92) | (m2 < 0.92))).sum()))
    for yy, xx in zip(*np.nonzero(mfail)):
        print('  masked fail, tile (%d, %d): masked %.3f / %.3f; unmasked %.3f / %.3f; unmasked share %.2f' % (
            xx * T, yy * T, m1[yy, xx], m2[yy, xx], r1[yy, xx], r2[yy, xx], o['nm'][yy, xx] / (T * T)))
    for yy, xx in zip(*np.nonzero(fail)):
        print('  tile (%d, %d): unmasked %.3f / %.3f; masked %s; unmasked share %.2f' % (
            xx * T, yy * T, r1[yy, xx], r2[yy, xx],
            ('%.3f / %.3f' % (m1[yy, xx], m2[yy, xx])) if ok[yy, xx] else 'dropped', o['nm'][yy, xx] / (T * T)))
        for c in sorted(st.get((yy, xx), []), key=lambda c: -c[3])[:4]:
            print('      glint %d px at (%d, %d): peak luma today %.3f, arm %.3f; today peak pixel smallest '
                  'channel %.3f' % c)


if __name__ == '__main__':
    main()
