"""Lane step0-analysis: how much finer is the real detail of a close-up than a wider picture of the same place?

The 2026-11-23 C1 method (`experiments/subject-highlights-detail-2026-11-23/object-detail.py`) with four changes, each
recorded in the README: (1) the two captures are read on the SAME subject areas (each close tile's counterpart in the
wide picture is found by a fitted similarity, not a hand-picked region per capture); (2) tiles are kept only where
BOTH depth maps put a surface in focus inside the stacked band (not by ranking texture); (3) each tile's two halves
are re-registered by a sub-pixel phase-ramp correction before the cross-spectrum (the halves come from separate
renders whose anchors may differ); (4) an interval by bootstrap over tile pairs.

Signal S(f): Re of the cross-spectrum of the two half-stacks (odd planes, even planes; linear masters, restoration off;
luma BT.709), per tile, contrast units (each tile over its mean). Noise N(f): the auto-spectrum minus S: the noise power
of ONE half-stack. Both are medians over the kept tiles, per radial bin in the SUBJECT's frequency: cycles per
close-up pixel (a wide picture's cycles per pixel divided by the magnification ratio m). The detail limit f10 is the
subject frequency at which S/N falls to 10 (log-linear between bins; censored at the picture's own Nyquist, 0.5 or
0.5/m). The reading is f10(close) / f10(wide).

    python -I detail.py <config.json> <out.json>

config: {"close": {"a": odd master, "b": even master, "depth": depth tif, "depth_json": json},
         "wide": {...same...}, "m0": initial magnification guess, "tile": 512, "stride": 256,
         "plants": ["none", "lanczos", "blur-signal:0.8", ...], "boot": 400, "label": "..."}
"""
import json
import pathlib
import sys
import time

import cv2
import numpy as np
import tifffile
from PIL import Image

EDGES = np.arange(0.0, 0.5 + 1e-9, 0.0125)          # subject frequency bins, cycles per close-up px
MID = 0.5 * (EDGES[:-1] + EDGES[1:])
THRESH = 10.0


def luma(path):
    a = tifffile.imread(path)
    return (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]).astype(np.float32)


def depth_ok(depth_tif, depth_json, shape):
    """Per output pixel cell: a confident focus peak strictly inside the stacked band. Returns (ok grid, cell px)."""
    dm = tifffile.imread(depth_tif)
    meta = json.loads(pathlib.Path(depth_json).read_text())
    n = len(meta['frames'])
    cell = meta['cell_plane_px'] * meta['plane_px_sensor_px']
    focus, contrast = dm[0], dm[1]
    ok = (contrast > 0) & (focus >= 0.5) & (focus <= n - 1.5)
    assert abs(ok.shape[0] * cell - shape[0]) <= 2 * cell and abs(ok.shape[1] * cell - shape[1]) <= 2 * cell, (
        ok.shape, cell, shape)
    return ok, cell, focus, contrast, n


def frac_ok(ok, cell, cy, cx, half):
    y0, y1 = max(0, int((cy - half) // cell)), int((cy + half) // cell) + 1
    x0, x1 = max(0, int((cx - half) // cell)), int((cx + half) // cell) + 1
    sub = ok[y0:y1, x0:x1]
    return float(sub.mean()) if sub.size else 0.0


def to8(img, scale):
    small = cv2.resize(img, None, fx=1.0 / scale, fy=1.0 / scale, interpolation=cv2.INTER_AREA)
    top = np.percentile(small, 99.5)
    return (np.clip(small / max(top, 1e-12), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def register(close, wide, m0, log):
    """Similarity close -> wide: wide_xy = s R close_xy + t, s ~ 1/m. SIFT at reduced size, then refined by
    phase correlation of close patches reduced by the fitted scale against the wide picture at full size."""
    cs, ws = 4.0, max(1.5, 4.0 / m0)
    c8, w8 = to8(close, cs), to8(wide, ws)
    sift = cv2.SIFT_create(nfeatures=20000)
    kc, dc = sift.detectAndCompute(c8, None)
    kw, dw = sift.detectAndCompute(w8, None)
    matches = cv2.BFMatcher().knnMatch(dc, dw, k=2)
    good = [p[0] for p in matches if len(p) == 2 and p[0].distance < 0.75 * p[1].distance]
    src = np.float32([kc[g.queryIdx].pt for g in good]) * cs
    dst = np.float32([kw[g.trainIdx].pt for g in good]) * ws
    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=6.0, maxIters=20000)
    s = float(np.hypot(M[0, 0], M[1, 0]))
    log('register: SIFT %d/%d keypoints, %d ratio matches, %d RANSAC inliers; scale %.5f (m %.4f), rotation %.3f deg'
        % (len(kc), len(kw), len(good), int(inl.sum()), s, 1 / s, np.degrees(np.arctan2(M[1, 0], M[0, 0]))))
    # refinement: close patches warped onto the wide grid through the SIFT similarity (scale AND rotation; the
    # close picture low-passed first against aliasing), phase-correlated against the wide picture
    P = 768
    pts_c, pts_w = [], []
    H, W = close.shape
    blurred = cv2.GaussianBlur(close, (0, 0), max(0.4 / s, 0.01)) if s < 0.9 else close
    Mi = cv2.invertAffineTransform(M.astype(np.float64))
    q = int(round(P * s)) // 2 * 2
    win = cv2.createHanningWindow((q, q), cv2.CV_64F)
    for cy in range(P, H - P, P // 2):
        for cx in range(P, W - P, P // 2):
            patch = close[cy - P // 2:cy + P // 2, cx - P // 2:cx + P // 2]
            if patch.mean() <= 0 or patch.std() / max(patch.mean(), 1e-12) < 0.15:
                continue
            wx, wy = M @ np.array([cx, cy, 1.0])
            x0, y0 = int(round(wx - q / 2)), int(round(wy - q / 2))
            if x0 < 0 or y0 < 0 or x0 + q > wide.shape[1] or y0 + q > wide.shape[0]:
                continue
            ref = wide[y0:y0 + q, x0:x0 + q]
            if ref.mean() <= 0:
                continue
            Ms = Mi.copy()
            Ms[:, 2] = Mi @ np.array([x0, y0, 1.0])
            warped = cv2.warpAffine(blurred, Ms, (q, q), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            if warped.mean() <= 0:
                continue
            (dx, dy), resp = cv2.phaseCorrelate((warped / warped.mean()).astype(np.float64),
                                                (ref / ref.mean()).astype(np.float64), win)
            if resp < 0.1 or abs(dx) > 6 or abs(dy) > 6:
                continue
            # the close point (cx, cy) sits at M (cx, cy) in the warped window; the wide picture has it (dx, dy) on
            pts_c.append((cx, cy))
            pts_w.append((wx + dx, wy + dy))
    log('register: %d patch correspondences' % len(pts_c))
    pts_c, pts_w = np.float64(pts_c), np.float64(pts_w)
    A = np.zeros((2 * len(pts_c), 4))
    A[0::2] = np.c_[pts_c[:, 0], -pts_c[:, 1], np.ones(len(pts_c)), np.zeros(len(pts_c))]
    A[1::2] = np.c_[pts_c[:, 1], pts_c[:, 0], np.zeros(len(pts_c)), np.ones(len(pts_c))]
    b = pts_w.reshape(-1)
    keep = np.ones(len(pts_c), bool)
    for _ in range(5):
        rows = np.repeat(keep, 2)
        sol, *_ = np.linalg.lstsq(A[rows], b[rows], rcond=None)
        res = (A @ sol - b).reshape(-1, 2)
        r = np.hypot(res[:, 0], res[:, 1])
        lim = max(3.0 * np.median(r[keep]), 0.5)
        keep = r < lim
    a_, b_, tx, ty = sol
    s2 = float(np.hypot(a_, b_))
    rows = np.repeat(keep, 2)
    dof = max(rows.sum() - 4, 1)
    sigma2 = float(((A[rows] @ sol - b[rows]) ** 2).sum() / dof)
    cov = sigma2 * np.linalg.inv(A[rows].T @ A[rows])
    ds = float(np.sqrt((a_ ** 2 * cov[0, 0] + b_ ** 2 * cov[1, 1] + 2 * a_ * b_ * cov[0, 1])) / s2)
    m = 1.0 / s2
    Mr = np.array([[a_, -b_, tx], [b_, a_, ty]])
    log('register: refined on %d of %d patches; m %.4f +- %.4f (1 s.e. from the fit), rotation %.3f deg; residual '
        'rms %.2f px, p90 %.2f px (wide px)' % (keep.sum(), len(keep), m, m * ds,
                                               np.degrees(np.arctan2(b_, a_)), np.sqrt(np.mean(r[keep] ** 2)),
                                               np.percentile(r[keep], 90)))
    return Mr, m, dict(m=m, m_se=m * ds, rotation_deg=float(np.degrees(np.arctan2(b_, a_))), patches=int(keep.sum()),
                       patches_tried=int(len(keep)), residual_rms_px=float(np.sqrt(np.mean(r[keep] ** 2))),
                       residual_p90_px=float(np.percentile(r[keep], 90)), sift_scale=s, sift_inliers=int(inl.sum()))


def tile_spectra(ta, tb, scale, correct=True):
    """Radial S and N (contrast units) of one tile pair, binned in subject frequency (cycles per px / scale).
    Returns S, N per bin, the shift found between the halves (px), and the bins' sample counts."""
    T = ta.shape[0]
    win = np.hanning(T)[:, None] * np.hanning(T)[None, :]
    mu = 0.5 * (ta.mean() + tb.mean())
    fa = np.fft.rfft2((ta / mu - ta.mean() / mu) * win)
    fb = np.fft.rfft2((tb / mu - tb.mean() / mu) * win)
    fy = np.fft.fftfreq(T)[:, None]
    fx = np.fft.rfftfreq(T)[None, :]
    shift = (0.0, 0.0)
    if correct:
        # ta(x) = tb(x - d): a start from phase correlation (its sub-pixel peak is biased low), then two weighted
        # least-squares fits of the remaining cross-spectrum phase slope below 0.2 cycles/px (no wrap there)
        (dx, dy), _ = cv2.phaseCorrelate((tb / mu).astype(np.float64), (ta / mu).astype(np.float64),
                                         cv2.createHanningWindow((T, T), cv2.CV_64F))
        sel = (np.hypot(fy, fx) <= 0.2) & (np.hypot(fy, fx) > 0)
        FX, FY = np.broadcast_to(fx, fa.shape)[sel], np.broadcast_to(fy, fa.shape)[sel]
        for _ in range(2):
            R = (fa * np.conj(fb * np.exp(-2j * np.pi * (fx * dx + fy * dy))))[sel]
            w = np.abs(R)
            ang = np.angle(R)
            # angle = -2 pi (fx ex + fy ey)
            G = np.c_[FX, FY] * (-2 * np.pi)
            Wt = w / max(w.sum(), 1e-30)
            e = np.linalg.lstsq(G * np.sqrt(Wt)[:, None], ang * np.sqrt(Wt), rcond=None)[0]
            dx, dy = dx + e[0], dy + e[1]
        fb = fb * np.exp(-2j * np.pi * (fx * dx + fy * dy))
        shift = (float(dx), float(dy))
    cross = (fa * np.conj(fb)).real
    auto = 0.5 * (np.abs(fa) ** 2 + np.abs(fb) ** 2)
    fs = np.hypot(fy, fx) / scale
    # rfft half-plane: columns 1..T/2-1 stand for two conjugate samples; weights keep the radial mean exact
    w = np.ones_like(fs)
    w[:, 1:(T + 1) // 2] = 2.0
    idx = np.digitize(fs, EDGES) - 1
    ok = (idx >= 0) & (idx < len(MID)) & (np.hypot(fy, fx) <= 0.5)
    cnt = np.bincount(idx[ok], weights=w[ok], minlength=len(MID))
    S = np.bincount(idx[ok], weights=(w * cross)[ok], minlength=len(MID)) / np.maximum(cnt, 1e-9)
    A = np.bincount(idx[ok], weights=(w * auto)[ok], minlength=len(MID)) / np.maximum(cnt, 1e-9)
    # power per pixel of the tile: normalise by the window's energy so tile sizes compare
    norm = (win ** 2).sum()
    return S / norm, (A - S) / norm, shift, cnt


def crossing(snr, nyq, lo=0.02):
    """Subject frequency where S/N first falls below THRESH (log-linear between bin centres), censored at nyq."""
    valid = (MID > lo) & (MID < nyq)
    js = np.nonzero(valid)[0]
    prev = None
    for j in js:
        if not (snr[j] > 0) or snr[j] < THRESH:
            if prev is None:
                return MID[j], 'below at the first bin'
            s0, s1 = np.log(max(snr[prev], 1e-9)), np.log(max(snr[j], 1e-9))
            t = (np.log(THRESH) - s0) / (s1 - s0)
            return MID[prev] + t * (MID[j] - MID[prev]), 'crossed'
        prev = j
    return nyq, 'censored at Nyquist'


def apply_plant(name, a, b, m):
    if name == 'none':
        return a, b
    kind, _, arg = name.partition(':')
    if kind == 'lanczos':
        h, w = a.shape
        out = []
        for x in (a, b):
            im = Image.fromarray(x, mode='F')
            small = im.resize((int(round(w / m)), int(round(h / m))), Image.LANCZOS)
            out.append(np.asarray(small.resize((w, h), Image.LANCZOS), dtype=np.float32))
        return out[0], out[1]
    if kind == 'blur-signal':
        sig = float(arg)
        mean, half = 0.5 * (a + b), 0.5 * (a - b)
        bm = cv2.GaussianBlur(mean, (0, 0), sig)
        return bm + half, bm - half
    if kind == 'post-blur':
        sig = float(arg)
        return cv2.GaussianBlur(a, (0, 0), sig), cv2.GaussianBlur(b, (0, 0), sig)
    if kind == 'sharpen':
        amt = float(arg)
        return (a + amt * (a - cv2.GaussianBlur(a, (0, 0), 1.5)),
                b + amt * (b - cv2.GaussianBlur(b, (0, 0), 1.5)))
    if kind == 'level':
        k = float(arg)
        return a * k, b * k
    if kind == 'noise':
        # white noise, sd = arg x the 99th percentile of the picture (the lit subject; the median is the black ground)
        sd = float(arg) * float(np.percentile(a, 99))
        rng = np.random.default_rng(7)
        return (a + rng.normal(0, sd, a.shape).astype(np.float32),
                b + rng.normal(0, sd, b.shape).astype(np.float32))
    raise ValueError(name)


def analyse(cfg, out_path):
    t0 = time.time()
    lines = []

    def log(s):
        lines.append(s)
        print(s, flush=True)

    T, stride = cfg.get('tile', 512), cfg.get('stride', 256)
    C, Wd = cfg['close'], cfg['wide']
    ca, cb = luma(C['a']), luma(C['b'])
    wa, wb = luma(Wd['a']), luma(Wd['b'])
    log('%s: close %s, wide %s' % (cfg.get('label', ''), ca.shape, wa.shape))
    reg_c = C.get('register_with', None)
    rc = luma(reg_c) if reg_c else 0.5 * (ca + cb)
    rw = luma(Wd['register_with']) if Wd.get('register_with') else 0.5 * (wa + wb)
    Mr, m, reg = register(rc, rw, cfg['m0'], log)
    del rc, rw
    okc, cellc = depth_ok(C['depth'], C['depth_json'], ca.shape)[:2] if C.get('depth') else (None, None)
    okw, cellw = depth_ok(Wd['depth'], Wd['depth_json'], wa.shape)[:2] if Wd.get('depth') else (None, None)
    log('depth maps: close %s, wide %s' % (C.get('depth'), Wd.get('depth')))
    Tw = int(round(T / m))
    clip_c = max(float(ca.max()), float(cb.max()))
    clip_w = max(float(wa.max()), float(wb.max()))
    # per-channel clipping (cfg clip_channels): in a base-only half a glint pinned in ONE channel sits below the luma
    # maximum, so the luma test above misses it; a pinned glint loses modulation and reads as lost detail (the
    # 2026-11-23 C2 trap). Flag a pixel when any channel is within 2 % of that channel's maximum in that half.
    cmask_c = cmask_w = None
    if cfg.get('clip_channels'):
        def chan_mask(paths):
            mk = None
            for p in paths:
                rgb = tifffile.imread(p)
                for ch in range(3):
                    c = rgb[..., ch]
                    f = c >= 0.98 * float(c.max())
                    mk = f if mk is None else (mk | f)
                del rgb
            return np.pad(mk.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        cmask_c = chan_mask([C['a'], C['b']])
        cmask_w = chan_mask([Wd['a'], Wd['b']])

    def flagged(ii, y0_, x0_, n):
        return ii[y0_ + n, x0_ + n] - ii[y0_, x0_ + n] - ii[y0_ + n, x0_] + ii[y0_, x0_]
    # ground level: tile means over the whole close picture
    H, W = ca.shape
    pairs = []
    rej = dict(edge=0, depth_close=0, depth_wide=0, clipped=0, dark=0)
    means = []
    for cy in range(T // 2, H - T // 2 + 1, stride):
        for cx in range(T // 2, W - T // 2 + 1, stride):
            means.append(ca[cy - T // 2:cy + T // 2, cx - T // 2:cx + T // 2].mean())
    bright = np.percentile(means, 90)
    for cy in range(T // 2, H - T // 2 + 1, stride):
        for cx in range(T // 2, W - T // 2 + 1, stride):
            wx, wy = Mr @ np.array([cx - 0.5, cy - 0.5, 1.0])
            x0, y0 = int(round(wx + 0.5 - Tw / 2)), int(round(wy + 0.5 - Tw / 2))
            if x0 < 0 or y0 < 0 or x0 + Tw > wa.shape[1] or y0 + Tw > wa.shape[0]:
                rej['edge'] += 1
                continue
            if okc is not None and frac_ok(okc, cellc, cy, cx, T / 2) < 0.5:
                rej['depth_close'] += 1
                continue
            if okw is not None and frac_ok(okw, cellw, y0 + Tw / 2, x0 + Tw / 2, Tw / 2) < 0.5:
                rej['depth_wide'] += 1
                continue
            sc = (slice(cy - T // 2, cy + T // 2), slice(cx - T // 2, cx + T // 2))
            sw = (slice(y0, y0 + Tw), slice(x0, x0 + Tw))
            if max(ca[sc].max(), cb[sc].max()) >= 0.98 * clip_c or max(wa[sw].max(), wb[sw].max()) >= 0.98 * clip_w:
                rej['clipped'] += 1
                continue
            if cmask_c is not None and (flagged(cmask_c, cy - T // 2, cx - T // 2, T) > 0
                                        or flagged(cmask_w, y0, x0, Tw) > 0):
                rej['clipped_channel'] = rej.get('clipped_channel', 0) + 1
                continue
            if ca[sc].mean() < 0.05 * bright:
                rej['dark'] += 1
                continue
            pairs.append((cy, cx, y0, x0))
    log('tiles: %d pairs kept (close %d px, wide %d px); rejected %s' % (len(pairs), T, Tw, rej))
    if cfg.get('top_third'):
        # C1's selection, as a sensitivity arm: the most textured third, ranked on the close-up's summed halves'
        # power in 0.05 to 0.15 cycles/close px (a band both pictures resolve)
        win = np.hanning(T)[:, None] * np.hanning(T)[None, :]
        fr = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.rfftfreq(T)[None, :])
        band = (fr >= 0.05) & (fr <= 0.15)
        score = []
        for cy, cx, y0, x0 in pairs:
            t = (ca[cy - T // 2:cy + T // 2, cx - T // 2:cx + T // 2]
                 + cb[cy - T // 2:cy + T // 2, cx - T // 2:cx + T // 2])
            score.append((np.abs(np.fft.rfft2((t / t.mean() - 1) * win)) ** 2)[band].mean())
        order = np.argsort(score)[::-1]
        pairs = [pairs[i] for i in order[:max(4, len(pairs) // 3)]]
        log('top_third: kept the %d most textured pairs' % len(pairs))
    result = dict(label=cfg.get('label'), registration=reg, M_close_to_wide=Mr.tolist(), tile_close=T, tile_wide=Tw,
                  pairs=len(pairs),
                  rejected=rej, edges=EDGES.tolist(), threshold=THRESH, readings={})
    result['pair_list'] = pairs
    if len(pairs) < 4:
        log('too few tile pairs')
        result['log'] = lines
        pathlib.Path(out_path).write_text(json.dumps(result, indent=1))
        return
    nyq_c, nyq_w = 0.5, 0.5 / m

    # flat controls first: tiles a sharpness figure must NOT read as detail. 'defocused' = subject tiles whose depth
    # cells are out of the band or unconfident over 80 % or more; 'ground' = the darkest tiles. Their S/N by bin.
    def flat(a, b, ok, cell, Tt, scale, nyq):
        out = {}
        HH, WW = a.shape
        cands = []
        for cy in range(Tt // 2, HH - Tt // 2 + 1, Tt):
            for cx in range(Tt // 2, WW - Tt // 2 + 1, Tt):
                t = a[cy - Tt // 2:cy + Tt // 2, cx - Tt // 2:cx + Tt // 2]
                cands.append((float(t.mean()), cy, cx, frac_ok(ok, cell, cy, cx, Tt / 2) if ok is not None else 1.0))
        top = np.percentile([c[0] for c in cands], 90)
        groups = {'defocused': [c for c in cands if c[0] > 0.2 * top and c[3] <= 0.2],
                  'ground': sorted(cands)[:60]}
        for name, cs in groups.items():
            cs = cs[:80]
            if len(cs) < 4:
                out[name] = None
                continue
            Ss, Ns = [], []
            for _, cy, cx, _ in cs:
                sl = (slice(cy - Tt // 2, cy + Tt // 2), slice(cx - Tt // 2, cx + Tt // 2))
                if a[sl].mean() <= 0:
                    continue
                s, n, _, _ = tile_spectra(a[sl], b[sl], scale, True)
                Ss.append(s), Ns.append(n)
            snr = np.median(Ss, 0) / np.maximum(np.median(Ns, 0), 1e-30)
            hi = (MID > 0.3 * nyq) & (MID < nyq)
            out[name] = dict(tiles=len(Ss), snr=snr.tolist(), max_snr_above_0p3_nyquist=float(np.max(snr[hi])),
                             median_snr_above_0p3_nyquist=float(np.median(snr[hi])))
            log('flat control %s %-9s: %d tiles; S/N above 0.3 of Nyquist: median %.3f, max %.3f' % (
                'close' if scale == 1.0 and a is ca else 'wide', name, len(Ss), out[name]['median_snr_above_0p3_nyquist'],
                out[name]['max_snr_above_0p3_nyquist']))
        return out

    result['flat_close'] = flat(ca, cb, okc, cellc, T, 1.0, nyq_c)
    result['flat_wide'] = flat(wa, wb, okw, cellw, Tw, m, nyq_w)
    # wide spectra do not depend on the plants: compute once (with and without the shift correction)
    wspec = {}
    for corr in (True, False):
        Sw, Nw, shw = [], [], []
        for cy, cx, y0, x0 in pairs:
            s, n, sh, _ = tile_spectra(wa[y0:y0 + Tw, x0:x0 + Tw], wb[y0:y0 + Tw, x0:x0 + Tw], m, corr)
            Sw.append(s), Nw.append(n), shw.append(sh)
        wspec[corr] = (np.array(Sw), np.array(Nw), np.array(shw))
    rng = np.random.default_rng(11)
    nb = cfg.get('boot', 400)
    boot_idx = [rng.integers(0, len(pairs), len(pairs)) for _ in range(nb)]
    for plant in cfg.get('plants', ['none']):
        pa, pb = apply_plant(plant, ca, cb, m)
        for corr in ((True, False) if plant == 'none' else (True,)):
            Sc, Nc, shc = [], [], []
            for cy, cx, y0, x0 in pairs:
                sc = (slice(cy - T // 2, cy + T // 2), slice(cx - T // 2, cx + T // 2))
                s, n, sh, _ = tile_spectra(pa[sc], pb[sc], 1.0, corr)
                Sc.append(s), Nc.append(n), shc.append(sh)
            Sc, Nc, shc = np.array(Sc), np.array(Nc), np.array(shc)
            Sw, Nw, shw = wspec[corr]

            def read(ix):
                snr_c = np.median(Sc[ix], 0) / np.maximum(np.median(Nc[ix], 0), 1e-30)
                snr_w = np.median(Sw[ix], 0) / np.maximum(np.median(Nw[ix], 0), 1e-30)
                fc, why_c = crossing(snr_c, nyq_c)
                fw, why_w = crossing(snr_w, nyq_w)
                return fc, fw, why_c, why_w, snr_c, snr_w

            allix = np.arange(len(pairs))
            fc, fw, why_c, why_w, snr_c, snr_w = read(allix)
            boots = np.array([read(ix)[:2] for ix in boot_idx])
            ratios = boots[:, 0] / boots[:, 1]
            key = plant + ('' if corr else ' (no shift correction)')
            # the C1 table: S/N at fixed subject frequencies
            table = {}
            for f in (0.025, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.35, 0.4):
                j = int(np.argmin(np.abs(MID - f)))
                table['%.3f' % MID[j]] = [float(snr_c[j]), float(snr_w[j]) if MID[j] < nyq_w else None]
            rd = dict(f10_close=float(fc), f10_wide=float(fw), close_status=why_c, wide_status=why_w,
                      ratio=float(fc / fw), ratio_p05=float(np.percentile(ratios, 5)),
                      ratio_p95=float(np.percentile(ratios, 95)),
                      f10_close_p05_p95=[float(np.percentile(boots[:, 0], 5)), float(np.percentile(boots[:, 0], 95))],
                      f10_wide_p05_p95=[float(np.percentile(boots[:, 1], 5)), float(np.percentile(boots[:, 1], 95))],
                      snr_close=snr_c.tolist(), snr_wide=snr_w.tolist(),
                      S_close=np.median(Sc, 0).tolist(), N_close=np.median(Nc, 0).tolist(),
                      S_wide=np.median(Sw, 0).tolist(), N_wide=np.median(Nw, 0).tolist(),
                      shift_close_abs_median=float(np.median(np.hypot(shc[:, 0], shc[:, 1]))),
                      shift_close_abs_p90=float(np.percentile(np.hypot(shc[:, 0], shc[:, 1]), 90)),
                      shift_wide_abs_median=float(np.median(np.hypot(shw[:, 0], shw[:, 1]))),
                      table_snr=table)
            result['readings'][key] = rd
            log('%-34s f10 close %.4f (%s) wide %.4f (%s) cycles/close px; ratio %.3f [%.3f, %.3f]; halves shift '
                'close %.3f px (p90 %.3f), wide %.3f px' % (key, fc, why_c, fw, why_w, fc / fw, rd['ratio_p05'],
                                                           rd['ratio_p95'], rd['shift_close_abs_median'],
                                                           rd['shift_close_abs_p90'], rd['shift_wide_abs_median']))
        del pa, pb
    result['log'] = lines
    result['seconds'] = time.time() - t0
    pathlib.Path(out_path).write_text(json.dumps(result, indent=1))


if __name__ == '__main__':
    analyse(json.loads(pathlib.Path(sys.argv[1]).read_text()), sys.argv[2])
