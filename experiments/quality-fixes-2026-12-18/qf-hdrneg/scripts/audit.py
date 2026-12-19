"""Lane qf-hdrneg: whole-frame audit of two HDR AVIF exports of one picture (`pass` against `odd`).

usage: audit.py <pass.avif> <odd.avif> <label> [--tiles N]

Decodes both with libavif (imagecodecs; applies each file's nclx matrix and range), so the values are
the files' R'G'B' PQ codes in Rec.2020. Reports, over the whole frame:
- PQ code changes: share of pixels moved by >= 1, 4, 16 codes in any channel; the largest; the mean
  signed change of each channel over moved pixels;
- perceptual: dE ITP (BT.2124, one JND about 1) over moved pixels; chroma (ITP T,P) ratio odd / pass;
  hue turn (degrees); luminance ratio;
- where: 256 px tiles ranked by mean dE ITP; the share of moved pixels on edges (top decile of the
  pass file's ln-luminance gradient);
- seam test: rms of the Laplacian of each channel (codes) over moved pixels, odd / pass;
- ground: pixels at code 0 in all channels, both files; pixels black in pass and not in odd; the four
  256 px corners' mean light in nits.
"""
import sys
import numpy as np
import imagecodecs

M1, M2 = 2610 / 16384, 2523 / 4096 * 128
C1, C2, C3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32


def pq_to_nits(e):
    e = np.clip(e, 0.0, 1.0)
    p = e ** (1 / M2)
    return 10000.0 * (np.maximum(p - C1, 0.0) / (C2 - C3 * p)) ** (1 / M1)


def nits_to_pq(y):
    y = np.clip(y / 10000.0, 0.0, 1.0) ** M1
    return ((C1 + C2 * y) / (1 + C3 * y)) ** M2


def itp(rgb_nits):
    r, g, b = rgb_nits[..., 0], rgb_nits[..., 1], rgb_nits[..., 2]
    l = (1688 * r + 2146 * g + 262 * b) / 4096
    m = (683 * r + 2951 * g + 462 * b) / 4096
    s = (99 * r + 309 * g + 3688 * b) / 4096
    lp, mp, sp = nits_to_pq(l), nits_to_pq(m), nits_to_pq(s)
    i = 0.5 * lp + 0.5 * mp
    ct = (6610 * lp - 13613 * mp + 7003 * sp) / 4096
    cp = (17933 * lp - 17390 * mp - 543 * sp) / 4096
    return np.stack([i, 0.5 * ct, cp], axis=-1)


def decode(path):
    a = imagecodecs.avif_decode(open(path, 'rb').read())
    return a


def lum2020(rgb):
    return 0.2627 * rgb[..., 0] + 0.6780 * rgb[..., 1] + 0.0593 * rgb[..., 2]


def main():
    pa, po, label = sys.argv[1], sys.argv[2], sys.argv[3]
    a = decode(pa)
    o = decode(po)
    assert a.shape == o.shape, (a.shape, o.shape)
    h, w, _ = a.shape
    maxcode = 1023.0 if a.max() <= 1023 else 65535.0
    print(f'{label}: {w}x{h}, dtype {a.dtype}, max code pass {a.max()} odd {o.max()}, scale {maxcode}')
    d = o.astype(np.int32) - a.astype(np.int32)
    ad = np.abs(d).max(axis=2)
    n = h * w
    for t in (1, 4, 16):
        print(f'  moved by >= {t} codes: {np.count_nonzero(ad >= t)} px ({100 * np.count_nonzero(ad >= t) / n:.3f} %)')
    print(f'  largest change: {ad.max()} codes')
    if len(sys.argv) > 4:
        # The pixels the curve touches (a negative channel before it), from the harness.
        m = np.fromfile(sys.argv[4], dtype=np.uint8).reshape(h, w).astype(bool)
        print(f'  mask: {np.count_nonzero(m)} px ({100 * np.count_nonzero(m) / n:.2f} %) have a negative channel before the curve')
        for name, sel in (('inside the mask', m), ('outside the mask (codec only)', ~m)):
            k = np.count_nonzero(sel)
            for t in (1, 4, 16):
                c = np.count_nonzero((ad >= t) & sel)
                print(f'    {name}: moved by >= {t}: {c} px ({100 * c / max(1, k):.3f} % of those)')
            print(f'    {name}: largest {ad[sel].max() if k else 0} codes')
    moved = ad >= 1
    mask = None
    if len(sys.argv) > 4:
        mask = m
        outside = moved & ~m
        moved = moved & m
        print('  below: perceptual statistics over moved pixels inside the mask only')
    if moved.any():
        for c, name in enumerate('RGB'):
            dc = d[..., c][moved]
            print(f'  {name}: mean signed change over moved px {dc.mean():+.2f} codes; up {np.count_nonzero(dc > 0)}, down {np.count_nonzero(dc < 0)}')
    # Perceptual, in bands to bound memory.
    des, cr, hue, lr, ys = [], [], [], [], []
    tile = 256
    ty, tx = (h + tile - 1) // tile, (w + tile - 1) // tile
    tsum = np.zeros((ty, tx))
    tcnt = np.zeros((ty, tx))
    tmov = np.zeros((ty, tx))
    edge_moved, edge_total = 0, 0
    lap_a, lap_o = [], []
    codec = []
    band = 512
    for y0 in range(0, h, band):
        y1 = min(h, y0 + band)
        ea = pq_to_nits(a[y0:y1].astype(np.float64) / maxcode)
        eo = pq_to_nits(o[y0:y1].astype(np.float64) / maxcode)
        mv = moved[y0:y1]
        if mask is not None and outside[y0:y1].any():
            oo = outside[y0:y1]
            codec.append(720 * np.sqrt(((itp(eo[oo]) - itp(ea[oo])) ** 2).sum(axis=1)))
        if mv.any():
            ia, io = itp(ea[mv]), itp(eo[mv])
            de = 720 * np.sqrt(((io - ia) ** 2).sum(axis=1))
            des.append(de)
            ca = np.hypot(ia[:, 1], ia[:, 2])
            co = np.hypot(io[:, 1], io[:, 2])
            ok = ca > 1e-4
            cr.append(co[ok] / ca[ok])
            ha = np.degrees(np.arctan2(ia[:, 2], ia[:, 1]))
            ho = np.degrees(np.arctan2(io[:, 2], io[:, 1]))
            dh = (ho - ha + 180) % 360 - 180
            hue.append(dh[ok])
            ya, yo = lum2020(ea[mv]), lum2020(eo[mv])
            okl = ya > 1e-3
            lr.append(yo[okl] / ya[okl])
            ys.append(ya)
            # tiles
            yy, xx = np.nonzero(mv)
            np.add.at(tsum, ((yy + y0) // tile, xx // tile), de)
            np.add.at(tmov, ((yy + y0) // tile, xx // tile), 1)
        # edges: gradient of ln luminance of the pass file
        ly = np.log(lum2020(ea) + 1e-3)
        gy = np.zeros_like(ly)
        gx = np.zeros_like(ly)
        gy[1:-1] = 0.5 * (ly[2:] - ly[:-2])
        gx[:, 1:-1] = 0.5 * (ly[:, 2:] - ly[:, :-2])
        g = np.hypot(gx, gy)
        thr = np.quantile(g[::4, ::4], 0.9)
        edge = g >= thr
        edge_moved += np.count_nonzero(edge & mv)
        edge_total += np.count_nonzero(mv)
        # Laplacian of codes over moved px (interior only)
        if mv.any() and y1 - y0 > 2:
            for img, acc in ((a, lap_a), (o, lap_o)):
                f = img[y0:y1].astype(np.float64)
                lap = np.zeros_like(f)
                lap[1:-1, 1:-1] = (f[2:, 1:-1] + f[:-2, 1:-1] + f[1:-1, 2:] + f[1:-1, :-2] - 4 * f[1:-1, 1:-1])
                acc.append(lap[mv])
        yy = np.arange(y0, y1) // tile
        np.add.at(tcnt, (yy[:, None].repeat(w, 1), (np.arange(w) // tile)[None, :].repeat(y1 - y0, 0)), 1)
    if des:
        de = np.concatenate(des)
        q = lambda v, p: float(np.quantile(v, p)) if len(v) else float('nan')
        print(f'  dE ITP over moved px: p50 {q(de, .5):.2f} p95 {q(de, .95):.2f} p99 {q(de, .99):.2f} max {de.max():.2f}; over 1: {np.count_nonzero(de > 1)} px ({100 * np.count_nonzero(de > 1) / n:.3f} % of frame), over 3: {np.count_nonzero(de > 3)}')
        c = np.concatenate(cr)
        print(f'  chroma odd/pass over moved px: p5 {q(c, .05):.3f} p50 {q(c, .5):.3f} p95 {q(c, .95):.3f}; share less chromatic {np.count_nonzero(c < 1) / max(1, len(c)):.3f}')
        hh = np.concatenate(hue)
        big = np.concatenate([x for x in des])
        print(f'  hue turn (deg) over moved px: p5 {q(hh, .05):+.2f} p50 {q(hh, .5):+.2f} p95 {q(hh, .95):+.2f}; |turn| p99 {q(np.abs(hh), .99):.2f}')
        lrr = np.concatenate(lr)
        print(f'  luminance odd/pass over moved px: p1 {q(lrr, .01):.4f} p5 {q(lrr, .05):.4f} p50 {q(lrr, .5):.4f} p95 {q(lrr, .95):.4f} p99 {q(lrr, .99):.4f}')
        yall = np.concatenate(ys)
        print(f'  light of moved px (pass, nits): p5 {q(yall, .05):.3f} p50 {q(yall, .5):.3f} p95 {q(yall, .95):.3f}')
        print(f'  moved px on edges (top decile of gradient): {100 * edge_moved / max(1, edge_total):.1f} %')
        la, lo = np.concatenate(lap_a), np.concatenate(lap_o)
        print(f'  Laplacian rms over moved px (codes): pass {np.sqrt((la ** 2).mean()):.2f} odd {np.sqrt((lo ** 2).mean()):.2f}')
        mean_t = np.where(tmov > 0, tsum / np.maximum(tcnt, 1), 0)
        order = np.argsort(mean_t.ravel())[::-1][:8]
        print('  tiles by mean dE ITP over the tile (x, y of the tile origin: mean dE, moved share, mean dE of moved):')
        for k in order:
            r_, c_ = divmod(k, tx)
            print(f'    ({c_ * tile}, {r_ * tile}): {mean_t[r_, c_]:.3f}, {tmov[r_, c_] / tcnt[r_, c_]:.3f}, {tsum[r_, c_] / max(1, tmov[r_, c_]):.2f}')
        np.save(f'{label}-tile-de.npy', mean_t)
    if codec:
        cd = np.concatenate(codec)
        print(f'  codec floor, dE ITP over moved px outside the mask: p50 {np.median(cd):.2f} p95 {np.quantile(cd, .95):.2f} p99 {np.quantile(cd, .99):.2f} max {cd.max():.2f}; n {len(cd)}')
    za = np.all(a == 0, axis=2)
    zo = np.all(o == 0, axis=2)
    print(f'  ground: all-zero px pass {np.count_nonzero(za)} odd {np.count_nonzero(zo)}; zero in pass and not in odd {np.count_nonzero(za & ~zo)}; zero in odd and not in pass {np.count_nonzero(zo & ~za)}')
    for name, (ys_, xs_) in {'top-left': (slice(0, 256), slice(0, 256)), 'top-right': (slice(0, 256), slice(w - 256, w)),
                             'bottom-left': (slice(h - 256, h), slice(0, 256)), 'bottom-right': (slice(h - 256, h), slice(w - 256, w))}.items():
        na = lum2020(pq_to_nits(a[ys_, xs_].astype(np.float64) / maxcode)).mean()
        no = lum2020(pq_to_nits(o[ys_, xs_].astype(np.float64) / maxcode)).mean()
        print(f'  corner {name}: {na:.5f} -> {no:.5f} nits')


if __name__ == '__main__':
    main()
