"""Lane qh-atlas: per-tile defect indicators on a finished picture (read only on its inputs).

  python -I atlas.py tiles <name> <hdr.avif> [<master.tiff>] -> tiles/<name>.csv
  python -I atlas.py controls                                   -> controls.txt (each indicator made to fail)

Inputs: the HDR AVIF as exported (10-bit PQ, Rec.2020, decoded by imagecodecs to codes 0..1023) and, where given,
the scene-linear RGB32-float master (BT.709) for the signed indicators the export clips (ringing below zero).

Units: `rel` is linear light over the HDR reference white (203 nits), Rec.2020 luminance. Tiles 256 px, read with
a 96 px margin for the filters and distances. One process, a tile row at a time (about 3 GB at most).
"""
import csv
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

T = 256
M = 96
REF_NITS = 203.0
PEAK_CODE = 769  # PQ code of 1000 nits (the recipe's peak); measured max in the owner's files 772
Y2020 = np.array([0.2627, 0.6780, 0.0593], np.float32)
Y709 = np.array([0.2126, 0.7152, 0.0722], np.float32)
OUT = pathlib.Path('C:/strehl-scratch/impl/qh-atlas/tiles')


def pq_to_rel(code):
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    n = np.clip(code.astype(np.float32) / 1023.0, 0, 1)
    p = n ** (1 / m2)
    lin = (np.maximum(p - c1, 0) / (c2 - c3 * p)) ** (1 / m1)
    return lin * (10000.0 / REF_NITS)


def rel_to_pq(rel):
    m1, m2, c1, c2, c3 = 0.1593017578125, 78.84375, 0.8359375, 18.8515625, 18.6875
    y = np.clip(rel * REF_NITS / 10000.0, 0, 1) ** m1
    return ((c1 + c2 * y) / (1 + c3 * y)) ** m2 * 1023.0


def load_avif(path):
    import imagecodecs
    if str(path).lower().endswith('.png'):  # web.py output: PQ codes in a 16-bit PNG
        return imagecodecs.png_decode(pathlib.Path(path).read_bytes())
    return imagecodecs.avif_decode(pathlib.Path(path).read_bytes())


# ---------------------------------------------------------------- indicators on one tile (with margin)
# Each takes the margin-padded arrays and returns numbers for the central T x T.

def subject_mask(y, thr):
    """Subject = smoothed luminance above thr (rel). Fine hairs survive at sigma 1."""
    return ndi.gaussian_filter(y, 1.0) > thr


def ind_ground(y, rgb, mask, c):
    """Ground level and colour where the tile is ground (>= 2 px from the subject). Returns mean Y rel, p99 Y rel,
    mean chroma (R-G, B-G) rel, ground fraction."""
    d = ndi.distance_transform_edt(~mask)
    g = (d > 40)[c]
    if g.sum() < 2000:
        return np.nan, np.nan, np.nan, np.nan, g.mean()
    yy = y[c][g]
    r, gg, b = (rgb[c][..., k][g] for k in range(3))
    return yy.mean(), np.percentile(yy, 99), (r - gg).mean(), (b - gg).mean(), g.mean()


def ind_glow(y, mask, c):
    """Glow beside the silhouette: mean ground Y at 2-12 px from the subject minus the ground at 40-90 px, in rel.
    Needs both zones populated inside the central tile."""
    d = ndi.distance_transform_edt(~mask)[c]
    yc = y[c]
    near = (d >= 2) & (d <= 12)
    far = (d >= 40) & (d <= 90)
    if near.sum() < 300 or far.sum() < 300:
        return np.nan, np.nan
    return yc[near].mean() - yc[far].mean(), np.median(yc[near]) - np.median(yc[far])


def ind_fringe(rgb, y, c):
    """Lateral colour: sub-pixel shift between the gradient-magnitude maps of R and G, and of B and G, by
    phase correlation on the central tile (px). Also the edge chroma: mean |R-G| and |B-G| over Y at the
    strongest 2 % gradients, minus the same at 4 px inside them would need direction; kept to the shift."""
    from skimage.registration import phase_cross_correlation
    out = []
    gm = []
    for k in range(3):
        ch = rgb[..., k]
        gx = ndi.sobel(ch, 1)
        gy = ndi.sobel(ch, 0)
        gm.append(np.hypot(gx, gy)[c])
    if gm[1].max() <= 0 or np.percentile(gm[1], 99) < 1e-4:
        return np.nan, np.nan, np.nan
    for k in (0, 2):
        s, _, _ = phase_cross_correlation(gm[1], gm[k], upsample_factor=20, normalization=None)
        out.append(float(np.hypot(*s)))
    return out[0], out[1], float(np.percentile(gm[1], 99))


def ind_periodic(ch):
    """Energy at the pixel-pitch frequencies (0.5 cycles/px on x, y and the diagonal, and 0.25) over the median
    of the high-pass spectrum around it. Input: the central tile of one channel, coded (PQ) to be perceptual."""
    a = ch - ndi.uniform_filter(ch, 9)
    w = np.hanning(a.shape[0])[:, None] * np.hanning(a.shape[1])[None, :]
    f = np.abs(np.fft.fftshift(np.fft.fft2(a * w))) ** 2
    n = a.shape[0]
    cy = cx = n // 2
    ref = np.median(f[cy - n // 4:cy + n // 4, cx + n // 8:cx + 3 * n // 8])  # 0.125-0.375 cyc/px band
    ref = max(ref, 1e-20)

    def peak(fy, fx):
        y0, x0 = int(round(cy + fy * n)), int(round(cx + fx * n))
        y0 = min(max(y0, 1), n - 2)
        x0 = min(max(x0, 1), n - 2)
        return f[y0 - 1:y0 + 2, x0 - 1:x0 + 2].max() / ref
    return max(peak(0, -0.5), peak(-0.5, 0)), peak(-0.5, -0.5), max(peak(0, -0.25), peak(-0.25, 0))


def ind_ringing(ym, mask, c):
    """From the linear master's luminance: the most negative value beside the subject (2-16 px out), in rel,
    and the fraction of those pixels below zero by more than 3 noise sigmas of the far ground."""
    d = ndi.distance_transform_edt(~mask)[c]
    yc = ym[c]
    near = (d >= 1) & (d <= 16)
    far = d > 40
    if near.sum() < 200:
        return np.nan, np.nan
    sig = 1.4826 * np.median(np.abs(yc[far] - np.median(yc[far]))) if far.sum() > 2000 else np.nan
    v = yc[near]
    frac = float((v < -3 * sig).mean()) if np.isfinite(sig) and sig > 0 else np.nan
    return float(np.percentile(v, 0.5)), frac


def ind_noise(y, mask, c):
    """Noise in flat parts of the subject: per 16 px block, sigma = 1.4826 MAD of the 3x3 Laplacian / 2.92 (white
    noise gain of this Laplacian), relative to the block's mean; the tile value is the 25th percentile over its
    subject blocks (texture raises a block, so the quiet quarter is the flat estimate). Returns sigma/mean and
    the mean of those blocks."""
    yc = y[c]
    mc = mask[c]
    lap = ndi.laplace(y)[c] / np.sqrt(20.0)  # 4-neighbour Laplacian: white-noise gain sqrt(20)
    vals, means = [], []
    for by in range(0, T, 16):
        for bx in range(0, T, 16):
            if mc[by:by + 16, bx:bx + 16].mean() < 0.95:
                continue
            blk = lap[by:by + 16, bx:bx + 16]
            mu = yc[by:by + 16, bx:bx + 16].mean()
            if mu <= 0:
                continue
            s = 1.4826 * np.median(np.abs(blk - np.median(blk)))
            vals.append(s / mu)
            means.append(mu)
    if len(vals) < 8:
        return np.nan, np.nan
    order = np.argsort(vals)
    q = order[: max(2, len(order) // 4)]
    return float(np.median(np.array(vals)[q])), float(np.median(np.array(means)[q]))


def ind_sharp(gch, mask, c):
    """Fine-band energy per 32 px block (B3, 0.3-0.5 cycles/px: the difference of the image and a sigma-0.9
    Gaussian, squared, mean) for the soft-island search. Returns the block grid (8x8) with NaN off the subject."""
    hp = (gch - ndi.gaussian_filter(gch, 0.9))[c]
    mc = mask[c]
    e = hp ** 2
    g = np.full((T // 32, T // 32), np.nan, np.float32)
    for by in range(T // 32):
        for bx in range(T // 32):
            sl = (slice(by * 32, by * 32 + 32), slice(bx * 32, bx * 32 + 32))
            if mc[sl].mean() > 0.9:
                g[by, bx] = e[sl].mean()
    return g


def ind_banding(code, c, mask):
    """Contouring in the export: in dark smooth parts (mean code 30-300) of the subject or near ground, the share
    of pixels whose 5x5 window holds a single code in all three channels while the 33 px smoothed field across the
    33 px window changes by at least 1 code (a gradient, not a constant field). Noise breaks plateaus, so a quiet dithered gradient scores low."""
    cc = code.astype(np.float32)
    g = cc[..., 1]
    mn = ndi.minimum_filter(cc, size=(5, 5, 1)).min(axis=2)
    mx = ndi.maximum_filter(cc, size=(5, 5, 1)).max(axis=2)
    gmin = ndi.minimum_filter(g, 5)
    gmax = ndi.maximum_filter(g, 5)
    flat = (gmax == gmin) & (mx - mn <= 0)
    sm = ndi.uniform_filter(g, 33)
    slope = np.hypot(ndi.sobel(sm, 0), ndi.sobel(sm, 1)) / 8.0 * 33.0  # change across the 33 px window
    sel = ((sm > 30) & (sm < 300))[c]
    plateau = (flat & (slope >= 1.0))[c]
    if sel.sum() < 2000:
        return np.nan
    return float(plateau[sel].mean())


def ind_clip(code, c):
    """Highlights at the export's peak: share of pixels with any channel at or over PEAK_CODE-2, and the share of
    those with only one or two channels there (a hue shift)."""
    cc = code[c]
    at = cc >= PEAK_CODE - 2
    anyc = at.any(axis=2)
    n = anyc.sum()
    if n == 0:
        return 0.0, np.nan
    part = (at.sum(axis=2) < 3) & anyc
    return float(anyc.mean()), float(part.sum() / n)


def ind_specks(y, mask, c, ground_p99):
    """Isolated specks on the ground: connected components 2-400 px of Y over 6x the ground's p99 (and over 0.002
    rel), at more than 6 px from the subject. Returns the count in the central tile."""
    d = ndi.distance_transform_edt(~mask)
    thr = max(6 * ground_p99, 0.002)
    s = (y > thr) & (d > 6)
    lab, n = ndi.label(s[c])
    if n == 0:
        return 0
    sizes = ndi.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
    return int(((sizes >= 2) & (sizes <= 400)).sum())


def ind_double(gch, c):
    """Doubled edges: highest secondary peak of the autocorrelation of the high-pass at lags 3-14 px, over the
    zero-lag value. Periodic texture (scales, ribs) also raises it: rank only, crops decide."""
    hp = (gch - ndi.gaussian_filter(gch, 2.0))[c]
    hp = hp - hp.mean()
    f = np.fft.fft2(hp)
    ac = np.real(np.fft.ifft2(f * np.conj(f)))
    ac = np.fft.fftshift(ac)
    z = ac[T // 2, T // 2]
    if z <= 0:
        return np.nan
    yy, xx = np.mgrid[-T // 2:T // 2, -T // 2:T // 2]
    r = np.hypot(yy, xx)
    ring = (r >= 3) & (r <= 14)
    # remove the smooth decay of the central lobe: compare with the azimuthal mean at the same radius
    acr = ac / z
    rb = np.round(r).astype(int)
    meanr = ndi.mean(acr, rb, index=np.arange(rb.max() + 1))
    excess = acr - meanr[rb]
    return float(excess[ring].max())


# ---------------------------------------------------------------- the per-tile pass

def tiles(name, avif, master=None):
    code = load_avif(avif)
    H, W, _ = code.shape
    lin = pq_to_rel(code)  # Rec.2020 linear, rel
    y = lin @ Y2020
    ym = None
    if master:
        import tifffile
        mm = tifffile.memmap(master) if True else None
        ym = np.empty((H, W), np.float32)
        for r0 in range(0, H, 512):
            ym[r0:r0 + 512] = np.asarray(mm[r0:r0 + 512], np.float32) @ Y709
        del mm
    pqc = code.astype(np.float32)
    # Ground threshold: 1 nit is far above the keyed ground and far below any lit body
    thr = 1.0 / REF_NITS
    ny, nx = H // T, W // T
    rows = []
    gp99_all = []
    for ty in range(ny):
        for tx in range(nx):
            y0, x0 = ty * T, tx * T
            a0, b0 = max(0, y0 - M), max(0, x0 - M)
            a1, b1 = min(H, y0 + T + M), min(W, x0 + T + M)
            c = (slice(y0 - a0, y0 - a0 + T), slice(x0 - b0, x0 - b0 + T))
            yt = y[a0:a1, b0:b1]
            rt = lin[a0:a1, b0:b1]
            mask = subject_mask(yt, thr)
            subj = float(mask[c].mean())
            g_mean, g_p99, g_rg, g_bg, g_frac = ind_ground(yt, rt, mask, c)
            if np.isfinite(g_p99):
                gp99_all.append(g_p99)
            glow_mean, glow_med = ind_glow(yt, mask, c)
            if 0.02 < subj < 0.98 or subj >= 0.98:
                fr_r, fr_b, gstr = ind_fringe(rt, yt, c)
            else:
                fr_r = fr_b = gstr = np.nan
            p05, pdiag, p025 = ind_periodic(pqc[a0:a1, b0:b1, 1][c]) if subj > 0.5 else (np.nan,) * 3
            pc05, pcdiag, _ = ind_periodic((pqc[a0:a1, b0:b1, 0] - pqc[a0:a1, b0:b1, 1])[c]) if subj > 0.5 else (
                np.nan,) * 3
            ring_min, ring_frac = ind_ringing(ym[a0:a1, b0:b1], mask, c) if ym is not None else (np.nan, np.nan)
            nz, nz_mu = ind_noise(yt, mask, c)
            sh = ind_sharp(pqc[a0:a1, b0:b1, 1] / 1023.0, mask, c)
            band = ind_banding(code[a0:a1, b0:b1], c, mask)
            clip_any, clip_part = ind_clip(code[a0:a1, b0:b1], c)
            dbl = ind_double(pqc[a0:a1, b0:b1, 1] / 1023.0, c) if subj > 0.5 else np.nan
            rows.append(dict(ty=ty, tx=tx, x=x0, y=y0, subj=subj, ground_mean=g_mean, ground_p99=g_p99,
                             ground_rg=g_rg, ground_bg=g_bg, ground_frac=g_frac, glow_mean=glow_mean,
                             glow_med=glow_med, fringe_r=fr_r, fringe_b=fr_b, grad99=gstr, per05=p05,
                             perdiag=pdiag, per025=p025, perc05=pc05, percdiag=pcdiag, ring_min=ring_min,
                             ring_frac=ring_frac, noise_rel=nz, noise_mu=nz_mu,
                             sharp=';'.join('%.4g' % v for v in sh.ravel()), banding=band, clip_any=clip_any,
                             clip_part=clip_part, double=dbl, specks=np.nan))
        print('row', ty, 'of', ny, flush=True)
    # specks need the image's ground p99: second light pass
    gp = float(np.nanmedian(gp99_all)) if gp99_all else 0.0
    for r in rows:
        y0, x0 = r['y'], r['x']
        a0, b0 = max(0, y0 - M), max(0, x0 - M)
        a1, b1 = min(H, y0 + T + M), min(W, x0 + T + M)
        c = (slice(y0 - a0, y0 - a0 + T), slice(x0 - b0, x0 - b0 + T))
        yt = y[a0:a1, b0:b1]
        if r['subj'] < 0.9:
            r['specks'] = ind_specks(yt, subject_mask(yt, thr), c, gp)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / ('%s.csv' % name), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print('wrote', OUT / ('%s.csv' % name), 'ground p99 median', gp)


# ---------------------------------------------------------------- controls: make each indicator fail

def controls():
    rng = np.random.default_rng(7)
    lines = []
    S = T + 2 * M
    c = (slice(M, M + T), slice(M, M + T))

    def say(s):
        print(s, flush=True)
        lines.append(s)

    # a textured lit subject in the left half, black ground on the right, light noise
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    tex = 0.3 + 0.1 * np.sin(xx / 3.1) * np.sin(yy / 4.3) + 0.05 * np.sin((xx + yy) / 1.7)
    subj = xx < S / 2
    y_clean = np.where(subj, tex, 0.0).astype(np.float32)
    y_clean = ndi.gaussian_filter(y_clean, 0.7)
    noise = rng.normal(0, 0.002, (S, S)).astype(np.float32)
    y0 = np.maximum(y_clean + noise * subj, 0) + np.abs(rng.normal(0, 1e-5, (S, S))).astype(np.float32)
    thr = 1.0 / REF_NITS
    m0 = subject_mask(y0, thr)

    # ground
    rgb0 = np.repeat(y0[..., None], 3, axis=2)
    g = ind_ground(y0, rgb0, m0, c)
    lifted = y0 + 0.004 * (~subj)
    rgbl = np.repeat(lifted[..., None], 3, axis=2)
    rgbl[..., 2] += 0.002 * (~subj)
    g2 = ind_ground(lifted, rgbl, subject_mask(lifted, thr), c)
    say('ground: clean mean %.2e p99 %.2e b-g %.2e | lifted 0.004 blue +0.002: mean %.2e b-g %.2e' % (
        g[0], g[1], g[3], g2[0], g2[3]))
    # glow
    d = ndi.distance_transform_edt(~m0)
    glowy = y0 + np.where(~m0, 0.003 * np.exp(-d / 6.0), 0)
    say('glow: clean %.2e | planted 0.003 exp(-d/6): %.2e' % (ind_glow(y0, m0, c)[0], ind_glow(glowy, m0, c)[0]))
    # fringe
    rgbs = rgb0.copy()
    rgbs[..., 0] = ndi.shift(y0, (0, 1.0), order=1)
    rgbs[..., 2] = ndi.shift(y0, (0.5, 0), order=1)
    say('fringe: clean R %.3f B %.3f px | R shifted 1.0 px, B 0.5 px: R %.3f B %.3f' % (
        *ind_fringe(rgb0, y0, c)[:2], *ind_fringe(rgbs, y0, c)[:2]))
    # periodic: a checker of 1 % on the textured subject (coded scale)
    pq = rel_to_pq(ndi.gaussian_filter(tex, 0.7) + rng.normal(0, 0.002, (S, S)).astype(np.float32))
    chk = ((xx.astype(int) + yy.astype(int)) % 2 * 2 - 1).astype(np.float32)
    zip_ = ((xx.astype(int)) % 2 * 2 - 1).astype(np.float32)
    say('periodic (x/y, diag, 0.25): clean %s | +1 code checker %s | +1 code column zipper %s' % (
        np.round(ind_periodic(pq[c]), 1), np.round(ind_periodic((pq + chk)[c]), 1),
        np.round(ind_periodic((pq + zip_)[c]), 1)))
    # ringing: a sinc-like lobe beside the edge in the master
    ring = y0 - np.where(~m0, 0.01 * np.exp(-d / 2.0) * (d < 8), 0)
    say('ringing (p0.5, frac<-3sig): clean %s | planted -0.01 lobe %s' % (
        np.round(ind_ringing(y0 + noise * 0.1, m0, c), 5), np.round(ind_ringing(ring + noise * 0.1, m0, c), 5)))
    # noise: flat subject with sigma 1 % of mean vs textured noiseless
    flat = np.full((S, S), 0.2, np.float32)
    fm = np.ones((S, S), bool)
    n1 = ind_noise(flat + rng.normal(0, 0.002, (S, S)).astype(np.float32), fm, c)
    n2 = ind_noise(ndi.gaussian_filter(tex, 0.7), fm, c)
    n3 = ind_noise(ndi.gaussian_filter(tex, 0.7) + rng.normal(0, 0.004, (S, S)).astype(np.float32), fm, c)
    say('noise sigma/mean: flat 1 %% noise %.4f | texture, no noise %.4f | texture + 2 %% noise %.4f' % (
        n1[0], n2[0], n3[0]))
    # soft island: blur a 64 px patch inside a sharp textured subject
    sharp_img = rel_to_pq(ndi.gaussian_filter(tex + rng.normal(0, 0.01, (S, S)).astype(np.float32), 0.5)) / 1023
    soft = sharp_img.copy()
    soft[M + 96:M + 160, M + 96:M + 160] = ndi.gaussian_filter(sharp_img, 2.0)[M + 96:M + 160, M + 96:M + 160]
    a = ind_sharp(sharp_img, fm, c)
    b = ind_sharp(soft, fm, c)
    say('soft island: block energy at the planted block / median: clean %.2f | planted %.2f' % (
        a[3, 3] / np.nanmedian(a), b[3, 3] / np.nanmedian(b)))
    # banding: a dark ramp quantised to codes with and without noise
    ramp = 40 + 30 * xx / S
    q_clean = np.repeat(np.round(ramp)[..., None], 3, axis=2).astype(np.uint16)
    q_noisy = np.repeat(np.round(ramp + rng.normal(0, 0.8, (S, S)))[..., None], 3, axis=2).astype(np.uint16)
    say('banding: noiseless quantised ramp %.3f | ramp + 0.8 code noise %.3f | constant field %.3f' % (
        ind_banding(q_clean, c, fm), ind_banding(q_noisy, c, fm),
        ind_banding(np.full((S, S, 3), 60, np.uint16), c, fm)))
    # clip
    cc = np.full((S, S, 3), 400, np.uint16)
    cc[M + 10:M + 30, M + 10:M + 30, 1] = PEAK_CODE
    say('clip: none %s | one channel pinned in 400 px %s' % (ind_clip(np.full((S, S, 3), 400, np.uint16), c),
                                                              ind_clip(cc, c)))
    # specks
    sp = y0.copy()
    for k in range(5):
        sp[M + 30 + 40 * k, M + T - 40] = 0.05
        sp[M + 31 + 40 * k, M + T - 40] = 0.05
    say('specks: clean %d | five planted 2 px specks %d' % (ind_specks(y0, m0, c, 1e-4), ind_specks(sp, m0, c, 1e-4)))
    # doubled edges
    edges = rel_to_pq(ndi.gaussian_filter(np.where(rng.random((S, S)) > 0.995, 1.0, 0.0), 1.0)) / 1023
    dbl = 0.5 * (edges + ndi.shift(edges, (0, 6), order=1))
    say('double: random blobs %.3f | blobs doubled at 6 px %.3f' % (ind_double(edges, c), ind_double(dbl, c)))
    pathlib.Path('C:/strehl-scratch/impl/qh-atlas/controls.txt').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    if sys.argv[1] == 'controls':
        controls()
    else:
        tiles(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
