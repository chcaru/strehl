"""Independent review of lane step0-analysis's detail reading (written for the review; the lane's detail.py is not
imported).

Definitions (the standard two-half split; stated so they can be checked):
- each picture is two independent half-stacks a, b (odd and even planes, linear masters, restoration off);
- per tile: luma, divided by the tile mean (contrast units), mean removed, Hann window, 2-D FFT A, B;
- signal power S = Re(A conj B); noise power of ONE half N = |A - B|^2 / 2;
- both averaged over the tile pairs per radial bin of SUBJECT frequency (cycles per close-up px; a wide picture's
  frequency divided by m), by MEAN (this review's choice) or MEDIAN (the lane's), then S/N per bin;
- f_T = the subject frequency where S/N first falls under T (log-linear between bin centres), censored at Nyquist;
- the reading is f_T(close) / f_T(wide). Bootstrap over pairs for the interval.

Where this differs from the lane on purpose:
- registration close -> wide by AKAZE features and this file's own RANSAC + least squares (not SIFT + patches);
- the halves' misregistration is removed three ways: 'none'; 'model' = one similarity between the halves for the
  whole picture, fitted robustly from tile shifts, each tile shifted by the model's prediction at its centre (cannot
  fit a tile's own noise); 'free' = each tile's own shift (skimage upsampled cross-correlation). Shifts are applied
  by a Fourier shift of the tile WITH a 32 px margin before the window, then cropped;
- 0.01 wide bins (the lane: 0.0125), mean over pairs by default.

    python -I review_detail.py <job.json> <out.json>
"""
import json
import pathlib
import sys
import time

import cv2
import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage
from skimage.registration import phase_cross_correlation

BIN = 0.01
EDGES = np.arange(0.0, 0.5 + 1e-9, BIN)
MID = 0.5 * (EDGES[:-1] + EDGES[1:])
MARGIN = 32
cv2.setNumThreads(4)


def luma_of(path):
    a = tifffile.imread(path)
    y = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]).astype(np.float32)
    del a
    return y


# ---------------------------------------------------------------- registration (close -> wide similarity)
def to8(img, f):
    small = cv2.resize(img, None, fx=1.0 / f, fy=1.0 / f, interpolation=cv2.INTER_AREA)
    top = np.percentile(small, 99.5)
    return (np.sqrt(np.clip(small / max(top, 1e-12), 0, 1)) * 255).astype(np.uint8)


def sim_from_two(p, q):
    """Similarity mapping p (2 pts) to q: complex z' = a z + t."""
    zp = p[:, 0] + 1j * p[:, 1]
    zq = q[:, 0] + 1j * q[:, 1]
    a = (zq[1] - zq[0]) / (zp[1] - zp[0])
    return a, zq[0] - a * zp[0]


def sim_lsq(p, q):
    zp = p[:, 0] + 1j * p[:, 1]
    zq = q[:, 0] + 1j * q[:, 1]
    G = np.c_[zp, np.ones_like(zp)]
    sol, *_ = np.linalg.lstsq(G, zq, rcond=None)
    return sol[0], sol[1]


def register(close, wide, m0, seed=3):
    fc, fw = 4.0, max(1.5, 4.0 / m0)
    c8, w8 = to8(close, fc), to8(wide, fw)
    ak = cv2.AKAZE_create(threshold=0.0005)
    kc, dc = ak.detectAndCompute(c8, None)
    kw, dw = ak.detectAndCompute(w8, None)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    mm = bf.knnMatch(dc, dw, k=2)
    good = [x[0] for x in mm if len(x) == 2 and x[0].distance < 0.8 * x[1].distance]
    p = np.float64([kc[g.queryIdx].pt for g in good]) * fc
    q = np.float64([kw[g.trainIdx].pt for g in good]) * fw
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(20000):
        i, j = rng.choice(len(p), 2, replace=False)
        if np.hypot(*(p[i] - p[j])) < 200:
            continue
        a, t = sim_from_two(p[[i, j]], q[[i, j]])
        if not (0.25 < abs(a) * m0 < 4.0):
            continue
        r = np.abs(a * (p[:, 0] + 1j * p[:, 1]) + t - (q[:, 0] + 1j * q[:, 1]))
        n = int((r < 4.0).sum())
        if best is None or n > best[0]:
            best = (n, a, t)
    _, a, t = best
    for _ in range(4):
        r = np.abs(a * (p[:, 0] + 1j * p[:, 1]) + t - (q[:, 0] + 1j * q[:, 1]))
        keep = r < max(3.0 * np.median(r[r < 4.0]), 1.0)
        a, t = sim_lsq(p[keep], q[keep])
    r = np.abs(a * (p[:, 0] + 1j * p[:, 1]) + t - (q[:, 0] + 1j * q[:, 1]))[keep]
    # scale's standard error by bootstrap over inliers
    pk, qk = p[keep], q[keep]
    ms = []
    for _ in range(200):
        ix = rng.integers(0, len(pk), len(pk))
        ab, _ = sim_lsq(pk[ix], qk[ix])
        ms.append(1.0 / abs(ab))
    M = np.array([[a.real, -a.imag, t.real], [a.imag, a.real, t.imag]])
    info = dict(m=float(1 / abs(a)), m_se=float(np.std(ms)), rotation_deg=float(np.degrees(np.angle(a))),
                matches=len(good), inliers=int(keep.sum()), residual_rms_wide_px=float(np.sqrt(np.mean(r ** 2))))
    return M, info


# ---------------------------------------------------------------- depth maps (the product's result.depth.tif)
def depth_cells(tif, js):
    dm = tifffile.imread(tif)
    meta = json.loads(pathlib.Path(js).read_text())
    n = len(meta['frames'])
    cell = meta['cell_plane_px'] * meta['plane_px_sensor_px']
    focus, contrast = dm[0], dm[1]
    ok = (contrast > 0) & (focus >= 0.5) & (focus <= n - 1.5)
    return ok, cell, focus


def frac_in(ok, cell, cy, cx, half):
    y0, y1 = max(0, int((cy - half) // cell)), int((cy + half) // cell) + 1
    x0, x1 = max(0, int((cx - half) // cell)), int((cx + half) // cell) + 1
    s = ok[y0:y1, x0:x1]
    return float(s.mean()) if s.size else 0.0


# ---------------------------------------------------------------- spectra
_win = {}


def hann(T):
    if T not in _win:
        w = np.hanning(T)
        _win[T] = np.outer(w, w)
    return _win[T]


def cut(img, cy, cx, T, margin):
    h = T // 2 + margin
    return img[int(cy) - h:int(cy) - h + T + 2 * margin, int(cx) - h:int(cx) - h + T + 2 * margin]


def measure_shift(ta, tb):
    """Shift d with tb(x) = ta(x - d), sub-pixel (skimage upsampled cross-correlation on low-passed tiles)."""
    # Hann-windowed (the tile edges otherwise pull the peak towards zero), then once more on the shifted b for the
    # remainder. skimage returns the shift that registers moving (b) onto reference (a): the shift to apply to b.
    w = hann(ta.shape[0]) if ta.shape[0] == ta.shape[1] else np.outer(np.hanning(ta.shape[0]), np.hanning(ta.shape[1]))
    la = (ndimage.gaussian_filter(ta, 1.0) - ta.mean()) * w
    d = np.zeros(2)
    lbase = ndimage.gaussian_filter(tb, 1.0)
    for _ in range(2):
        lb = lbase if not d.any() else np.fft.ifft2(ndimage.fourier_shift(np.fft.fft2(lbase), d)).real
        e, _, _ = phase_cross_correlation(la, (lb - tb.mean()) * w, upsample_factor=100, normalization=None)
        d = d + e
    return d


def tile_SN(a, b, cy, cx, T, scale, shift=None):
    """Radial S, N (per bin, sums and counts) of the tile centred (cy, cx). shift (dy, dx) is applied to b."""
    ca = cut(a, cy, cx, T, MARGIN).astype(np.float64)
    cb = cut(b, cy, cx, T, MARGIN).astype(np.float64)
    if shift is not None and (shift[0] or shift[1]):
        cb = np.fft.ifft2(ndimage.fourier_shift(np.fft.fft2(cb), shift)).real
    ta = ca[MARGIN:MARGIN + T, MARGIN:MARGIN + T]
    tb = cb[MARGIN:MARGIN + T, MARGIN:MARGIN + T]
    mu = 0.5 * (ta.mean() + tb.mean())
    w = hann(T)
    A = np.fft.fft2((ta / mu - ta.mean() / mu) * w)
    B = np.fft.fft2((tb / mu - tb.mean() / mu) * w)
    S = (A * np.conj(B)).real
    N = 0.5 * np.abs(A - B) ** 2
    f = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.fftfreq(T)[None, :])
    fs = f / scale
    idx = np.digitize(fs, EDGES) - 1
    ok = (idx >= 0) & (idx < len(MID)) & (f <= 0.5)
    cnt = np.bincount(idx[ok], minlength=len(MID))
    s = np.bincount(idx[ok], weights=S[ok], minlength=len(MID)) / np.maximum(cnt, 1)
    n = np.bincount(idx[ok], weights=N[ok], minlength=len(MID)) / np.maximum(cnt, 1)
    return s, n


def halves_model(a, b, T, valid):
    """One similarity between the halves for the whole picture, from tile shifts on a grid: shift(x) = (s - 1) R x +
    rotation + t, fitted robustly. Returns a predictor (cy, cx) -> (dy, dx) and the fit's facts."""
    H, W = a.shape
    pts, sh = [], []
    for cy in range(T, H - T, T // 2):
        for cx in range(T, W - T, T // 2):
            if not valid(cy, cx):
                continue
            ta = cut(a, cy, cx, T, 0).astype(np.float64)
            tb = cut(b, cy, cx, T, 0).astype(np.float64)
            if ta.mean() <= 0 or ta.std() / ta.mean() < 0.1:
                continue
            d = measure_shift(ta / ta.mean(), tb / tb.mean())
            pts.append((cy, cx))
            sh.append(d)
    pts, sh = np.float64(pts), np.float64(sh)
    # model: dy = c0 + c1*y + c2*x ; dx = c3 + c1*x - c2*y  (small similarity: scale c1, rotation c2)
    G = np.zeros((2 * len(pts), 4))
    G[0::2] = np.c_[np.ones(len(pts)), pts[:, 0], pts[:, 1], np.zeros(len(pts))]
    G[1::2] = np.c_[np.zeros(len(pts)), pts[:, 1], -pts[:, 0], np.ones(len(pts))]
    y = sh.reshape(-1)
    keep = np.ones(len(pts), bool)
    for _ in range(6):
        rows = np.repeat(keep, 2)
        c, *_ = np.linalg.lstsq(G[rows], y[rows], rcond=None)
        r = np.hypot(*(G @ c - y).reshape(-1, 2).T)
        keep = r < max(3 * np.median(r[keep]), 0.15)
    info = dict(tiles=len(pts), kept=int(keep.sum()), scale_ppm=float(c[1] * 1e6), rotation_urad=float(c[2] * 1e6),
                residual_rms_px=float(np.sqrt(np.mean(r[keep] ** 2))),
                shift_median_px=float(np.median(np.hypot(sh[:, 0], sh[:, 1]))))

    def predict(cy, cx):
        return (c[0] + c[1] * cy + c[2] * cx, c[3] + c[1] * cx - c[2] * cy)
    return predict, info


def crossing(snr, nyq, thr, lo=0.02):
    js = np.nonzero((MID > lo) & (MID < nyq))[0]
    prev = None
    for j in js:
        if not snr[j] > 0 or snr[j] < thr:
            if prev is None:
                return float(MID[j]), 'below at the first bin'
            s0, s1 = np.log(max(snr[prev], 1e-9)), np.log(max(snr[j], 1e-9))
            t = (np.log(thr) - s0) / (s1 - s0)
            return float(MID[prev] + t * (MID[j] - MID[prev])), 'crossed'
        prev = j
    return float(nyq), 'censored'


def read(Sc, Nc, Sw, Nw, nyq_c, nyq_w, thr, how, ix=None):
    if ix is not None:
        Sc, Nc, Sw, Nw = Sc[ix], Nc[ix], Sw[ix], Nw[ix]
    agg = np.mean if how == 'mean' else np.median
    sc = agg(Sc, 0) / np.maximum(agg(Nc, 0), 1e-30)
    sw = agg(Sw, 0) / np.maximum(agg(Nw, 0), 1e-30)
    fc, wc = crossing(sc, nyq_c, thr)
    fw, ww = crossing(sw, nyq_w, thr)
    return fc, fw, wc, ww, sc, sw


# ---------------------------------------------------------------- plants (failing inputs)
def pil_resize(x, w, h):
    return np.asarray(Image.fromarray(np.ascontiguousarray(x, np.float32), mode='F').resize((w, h), Image.LANCZOS),
                      dtype=np.float32)


def main(job_path, out_path):
    t0 = time.time()
    job = json.loads(pathlib.Path(job_path).read_text())
    log_lines = []

    def log(s):
        log_lines.append(s)
        print(s, flush=True)

    C, Wd = job['close'], job['wide']
    T = job.get('tile', 512)
    ca, cb = luma_of(C['a']), luma_of(C['b'])
    wa, wb = luma_of(Wd['a']), luma_of(Wd['b'])
    if job.get('M_close_to_wide') is not None:
        M = np.asarray(job['M_close_to_wide'], np.float64)
        reg = dict(given=True)
    else:
        rc = luma_of(C['full']) if C.get('full') else 0.5 * (ca + cb)
        rw = luma_of(Wd['full']) if Wd.get('full') else 0.5 * (wa + wb)
        M, reg = register(rc, rw, job['m0'])
        del rc, rw
    m = 1.0 / np.sqrt(abs(np.linalg.det(M[:, :2])))
    log('registration: %s; m used %.4f' % (json.dumps(reg), m))
    Tw = int(round(T / m))
    okc = depth_cells(C['depth'], C['depth_json'])[:2] if C.get('depth') else None
    okw = depth_cells(Wd['depth'], Wd['depth_json'])[:2] if Wd.get('depth') else None

    # ---- failing inputs that replace the close-up halves (built before pairing, so pairing is unchanged)
    plant = job.get('plant', 'none')
    if plant == 'wide-enlarged':
        # truth 1.0: the wide halves themselves brought onto the close grid (Lanczos4 through the similarity)
        H, W = ca.shape
        ca = cv2.warpAffine(wa, M, (W, H), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
        cb = cv2.warpAffine(wb, M, (W, H), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP)
    elif plant.startswith('reduce'):
        # the close-up reduced m times and enlarged again; 'reduce-noise:k' adds shot-like noise at the reduced scale
        H, W = ca.shape
        w2, h2 = int(round(W / m)), int(round(H / m))
        k = float(plant.split(':')[1]) if ':' in plant else 0.0
        rng = np.random.default_rng(5)
        out = []
        smalls = [pil_resize(x, w2, h2) for x in (ca, cb)]
        lev = np.maximum(cv2.GaussianBlur(0.5 * (smalls[0] + smalls[1]), (0, 0), 3.0), 0)
        for s in smalls:
            if k > 0:
                s = s + (rng.standard_normal(s.shape) * np.sqrt(k * lev)).astype(np.float32)
            out.append(pil_resize(s, W, H))
        ca, cb = out
    log('plant: %s' % plant)

    # ---- pairs
    H, W = ca.shape
    if job.get('pairs_from'):
        src = json.loads(pathlib.Path(job['pairs_from']).read_text())
        cand = [(int(cy), int(cx)) for cy, cx, _, _ in src['pair_list']]
        log('pairs: the lane\'s %d close-up tile centres from %s' % (len(cand), job['pairs_from']))
    else:
        cand = [(cy, cx) for cy in range(T // 2 + MARGIN, H - T // 2 - MARGIN, T // 2)
                for cx in range(T // 2 + MARGIN, W - T // 2 - MARGIN, T // 2)]
    cmax = max(float(ca.max()), float(cb.max()))
    wmax = max(float(wa.max()), float(wb.max()))
    means = [cut(ca, cy, cx, T, 0).mean() for cy, cx in cand]
    lit = float(np.percentile(means, 90)) if job.get('pairs_from') is None else None
    pairs = []
    rej = {}
    min_frac = job.get('min_depth_frac', 0.5)
    for cy, cx in cand:
        wx, wy = M @ np.array([cx, cy, 1.0])
        why = None
        if not (Tw // 2 + MARGIN <= wx < wa.shape[1] - Tw // 2 - MARGIN and
                Tw // 2 + MARGIN <= wy < wa.shape[0] - Tw // 2 - MARGIN):
            why = 'edge'
        elif job.get('pairs_from') is None:
            tc = cut(ca, cy, cx, T, 0)
            twa = cut(wa, wy, wx, Tw, 0)
            if okc is not None and frac_in(okc[0], okc[1], cy, cx, T / 2) < min_frac:
                why = 'depth_close'
            elif okw is not None and frac_in(okw[0], okw[1], wy, wx, Tw / 2) < min_frac:
                why = 'depth_wide'
            elif tc.max() >= 0.98 * cmax or cut(cb, cy, cx, T, 0).max() >= 0.98 * cmax or twa.max() >= 0.98 * wmax:
                why = 'clipped'
            elif tc.mean() < 0.05 * lit:
                why = 'dark'
        if why:
            rej[why] = rej.get(why, 0) + 1
            continue
        pairs.append((cy, cx, float(wy), float(wx)))
    log('pairs kept %d (close %d px, wide %d px); rejected %s' % (len(pairs), T, Tw, rej))

    # ---- shift corrections
    corr = job.get('corrections', ['none', 'model', 'free'])
    models = {}
    if 'model' in corr:
        def valid_c(cy, cx):
            return okc is None or frac_in(okc[0], okc[1], cy, cx, T / 2) >= 0.3
        def valid_w(cy, cx):
            return okw is None or frac_in(okw[0], okw[1], cy, cx, Tw / 2) >= 0.3
        models['close'] = halves_model(ca, cb, T, valid_c)
        models['wide'] = halves_model(wa, wb, max(Tw, 128), valid_w)
        log('halves model close: %s' % json.dumps(models['close'][1]))
        log('halves model wide: %s' % json.dumps(models['wide'][1]))

    res = dict(job=job, registration=reg, M=M.tolist(), m=m, tile_close=T, tile_wide=Tw, pairs=pairs, rejected=rej,
               readings={}, bin=BIN)
    nyq_c, nyq_w = 0.5, 0.5 / m
    rng = np.random.default_rng(17)
    boot = [rng.integers(0, len(pairs), len(pairs)) for _ in range(job.get('boot', 400))]
    level = []
    for cy, cx, wy, wx in pairs:
        level.append(cut(ca, cy, cx, T, 0).mean() / cut(wa, wy, wx, Tw, 0).mean())
    res['level_close_over_wide_median'] = float(np.median(level))
    for c in corr:
        Sc, Nc, Sw, Nw, shifts = [], [], [], [], []
        for cy, cx, wy, wx in pairs:
            if c == 'none':
                dc = dw = None
            elif c == 'model':
                dc = models['close'][0](cy, cx)
                dw = models['wide'][0](wy, wx)
            else:
                dc = measure_shift(cut(ca, cy, cx, T, 0).astype(np.float64), cut(cb, cy, cx, T, 0).astype(np.float64))
                dw = measure_shift(cut(wa, wy, wx, Tw, 0).astype(np.float64), cut(wb, wy, wx, Tw, 0).astype(np.float64))
            s, n = tile_SN(ca, cb, cy, cx, T, 1.0, dc)
            Sc.append(s), Nc.append(n)
            s, n = tile_SN(wa, wb, round(wy), round(wx), Tw, m, dw)
            Sw.append(s), Nw.append(n)
            shifts.append((0.0 if dc is None else float(np.hypot(*dc)), 0.0 if dw is None else float(np.hypot(*dw))))
        Sc, Nc, Sw, Nw = map(np.array, (Sc, Nc, Sw, Nw))
        shifts = np.array(shifts)
        for how in job.get('aggregate', ['mean', 'median']):
            for thr in job.get('thresholds', [10.0]):
                fc, fw, wc, ww, sc, sw = read(Sc, Nc, Sw, Nw, nyq_c, nyq_w, thr, how)
                bt = np.array([read(Sc, Nc, Sw, Nw, nyq_c, nyq_w, thr, how, ix)[:2] for ix in boot])
                rr = bt[:, 0] / bt[:, 1]
                key = '%s/%s/T%g' % (c, how, thr)
                res['readings'][key] = dict(f_close=fc, f_wide=fw, why=[wc, ww], ratio=fc / fw,
                                            p05=float(np.percentile(rr, 5)), p95=float(np.percentile(rr, 95)),
                                            snr_close=sc.tolist(), snr_wide=sw.tolist(),
                                            S_close=np.mean(Sc, 0).tolist(), S_wide=np.mean(Sw, 0).tolist(),
                                            N_close=np.mean(Nc, 0).tolist(), N_wide=np.mean(Nw, 0).tolist(),
                                            shift_median=[float(np.median(shifts[:, 0])),
                                                          float(np.median(shifts[:, 1]))])
                log('%-22s f close %.4f (%s) f wide %.4f (%s) ratio %.3f [%.3f, %.3f]; shift median close %.2f, wide '
                    '%.2f px' % (key, fc, wc, fw, ww, fc / fw, np.percentile(rr, 5), np.percentile(rr, 95),
                                 np.median(shifts[:, 0]), np.median(shifts[:, 1])))
        if job.get('per_pair') and c == job.get('per_pair'):
            res['per_pair'] = dict(S_close=Sc.tolist(), N_close=Nc.tolist(), S_wide=Sw.tolist(), N_wide=Nw.tolist())
    res['log'] = log_lines
    res['seconds'] = time.time() - t0
    pathlib.Path(out_path).write_text(json.dumps(res))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
