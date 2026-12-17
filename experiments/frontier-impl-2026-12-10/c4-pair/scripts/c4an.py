"""Lane c4-pair: detail, noise and detail at equal noise for G1 (f/8), G2 (f/7.1) and G3 (f/8, the null).

    python -I c4an.py select <ref>                     tile classes, chosen on <ref> alone before any pair is read
    python -I c4an.py pair <Z> <X> [<X> ...]           per-tile band sums of X against the probe Z (saved, no verdict)
    python -I c4an.py plants <ref>                     the planted arms made from <ref> (blur, unsharp mask, noise)
    python -I c4an.py report <set name> <A> <B> <C>    the tables for one set of three renders (A f/8, B f/7.1, C null)

Masters: C:/strehl-scratch/impl/c4-pair/render/<tag>/master.tiff (linear RGB float32), green only. Tiles, window,
placement (affine, local field, own refinement) and spectra: lane step-pair's an.py, copied unchanged beside this
file. Bands in cycles per master px: B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41 (an.py's), and B4 0.41-0.50 (added
here for noise only).

THE SELECTION (fixed before any pair was read, on the reference, the rig lane's G1 master):
- focus from G1's depth map (an.py's rule: at least half the tile's 16 px cells measured), focus = 24175 + 8 x index;
  in band: at least 48 units inside the band (24 223 to 24 367), step-pair's margin;
- level lv = the tile's mean green; mx = its brightest green sample; floor = the 10th percentile of B2 power in 20
  log-level bins, interpolated (an.py);
- visible: at least 75 % of the tile above the look's dark key (luminance 0.0015878617, the weevil look's backdrop
  threshold; step-pair's rule);
- detail: B2 power over 100 x floor, in band, visible; glint: the 5 % of detail tiles with the brightest sample;
  terciles of the non-glint detail tiles by mx (dim, middle, bright);
- flat (for noise): visible, B2 power under 3 x floor (the flattest at their level), any focus (most are out of the
  band's focus: soft subject), split into terciles by lv (flat-dim, flat-mid, flat-bright); ground: lv under 0.01 x
  the 99th-percentile tile level, every 7th position (a fixed subsample), the dark ground the look develops black.

THE MEASURES (per tile, per band b; all sums over the band's frequency bins, Hann-windowed 64 px tiles):
- C_b(Z, X) = Re sum F_Z conj F_X after placing X on Z; P_b(Z), P_b(X) the powers.
- Coherent gain of X over Y through an independent probe Z: g_b(X : Y | Z) = C_b(Z, X) / C_b(Z, Y). Expected value:
  the ratio of X's and Y's transfers of the scene (the noise of X, Y and Z is independent and averages out of C).
  Fooled UP by any gain on X (sharpening or a stronger restoration raises it as much as optics); fooled DOWN by X's
  misplacement against Z; noisy where C is small. Read as the median of per-tile ratios and as the ratio of sums.
- Noise N_b(X) = P_b(X) on flat and ground tiles (B3, B4). Fooled UP by scene structure left in "flat" tiles (more
  resolved texture reads as noise) and DOWN by smoothing; it is spatial, not temporal: compared only like with like
  (the same tiles, the same levels, across arms).
- Detail at equal noise (per band): SNR ratio Q_b(X : Y | Z) = g_b^2 x N_b(Y) / N_b(X), with N from the flat tiles
  nearest in level (flat-dim / -mid / -bright by the detail tile's tercile). A linear filter on Y (blur, unsharp
  mask, a restoration made stronger) scales signal and noise alike inside a narrow band and leaves Q near 1:
  sharpening alone cannot pass it. Fooled by noise measured in places the fold treats unlike detail (flat tiles are
  mostly out of focus, where the fold averages more frames than where it selects).
- T_b and rho_b against a reference (an.py's measures), kept for continuity with step-pair.
"""
import json
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SCR = pathlib.Path('C:/strehl-scratch/impl/c4-pair')
os.environ['STEP_PAIR_RENDER'] = str(SCR / 'render')
os.environ['STEP_PAIR_AN'] = str(SCR / 'an')
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import scipy.fft as sfft  # noqa: E402
import tifffile  # noqa: E402

import an  # noqa: E402

RENDER = SCR / 'render'
AN = SCR / 'an'
PL = SCR / 'plants'
START, STEP, END = 24175, 8, 24415
MARGIN = 48
KEY = 0.0015878617
S, G, EDGE = an.S, an.G, an.EDGE
BANDS = dict(an.BANDS)
BANDS['B4'] = (0.41, 0.50)
MASK = {k: (an.FR >= lo) & (an.FR < hi) for k, (lo, hi) in BANDS.items()}
if 'B4' in MASK:
    MASK['B4'] = (an.FR >= 0.41) & (np.abs(an.FY) <= 0.5) & (np.abs(an.FX) <= 0.5) & (an.FR <= 0.5)


def busy(on):
    p = SCR / 'analysis.busy'
    if on:
        p.write_text('c4an %d\n' % os.getpid())
        # then wait until no render of this lane holds the GPU lock (the batch starts none while the flag stands)
        import time
        owner = pathlib.Path('C:/strehl-scratch/impl/locks/gpu.lock/owner.txt')
        while True:
            try:
                if not owner.read_text().startswith('c4-pair'):
                    break
            except OSError:
                if not owner.parent.exists():
                    break
            time.sleep(5)
    else:
        p.unlink(missing_ok=True)


def green(tag):
    p = PL / (tag + '.npy')
    if p.exists():
        return np.load(p, mmap_mode='r')
    return an.green(tag)


def bandsums(F):
    return {k: (np.abs(F[:, m]) ** 2).sum(1) for k, m in MASK.items()}


def spectra_chunked(img, ys, xs, fn):
    out = []
    for i0 in range(0, len(ys), 4096):
        F = an.spectra(img, ys[i0:i0 + 4096], xs[i0:i0 + 4096])
        out.append(fn(F))
        del F
    return out


def select(ref):
    AN.mkdir(parents=True, exist_ok=True)
    g = an.green(ref)
    H, W = g.shape
    ys, xs = np.meshgrid(np.arange(EDGE, H - S - EDGE + 1, G), np.arange(EDGE, W - S - EDGE + 1, G), indexing='ij')
    ys, xs = ys.ravel(), xs.ravel()
    parts = spectra_chunked(g, ys, xs, bandsums)
    P = {k: np.concatenate([p[k] for p in parts]) for k in MASK}
    lv = np.array([max(float(g[y:y + S, x:x + S].mean()), 1e-7) for y, x in zip(ys, xs)])
    mx = np.array([float(g[y:y + S, x:x + S].max()) for y, x in zip(ys, xs)])
    edges = np.quantile(np.log(lv), np.linspace(0, 1, 21))
    b = np.clip(np.searchsorted(edges, np.log(lv)) - 1, 0, 19)
    cen = np.array([np.log(lv[b == k]).mean() if np.any(b == k) else np.nan for k in range(20)])
    flo = np.array([np.percentile(P['B2'][b == k], 10) if np.any(b == k) else np.nan for k in range(20)])
    ok = np.isfinite(cen) & np.isfinite(flo)
    floor = np.exp(np.interp(np.log(lv), cen[ok], np.log(flo[ok])))
    d = tifffile.imread(str(RENDER / ref / 'result.depth.tif')).astype(np.float64)
    meta = json.loads((RENDER / ref / 'result.depth.json').read_text())
    cell = meta['cell_plane_px'] * meta['plane_px_sensor_px']
    idx, con = d[0], d[1]
    foc = np.full(len(ys), np.nan)
    for i, (y, x) in enumerate(zip(ys, xs)):
        c = idx[y // cell:(y + S) // cell + 1, x // cell:(x + S) // cell + 1]
        k = con[y // cell:(y + S) // cell + 1, x // cell:(x + S) // cell + 1] > 0
        if k.mean() >= 0.5:
            foc[i] = START + STEP * float(np.median(c[k]))
    top = np.percentile(lv, 99)
    subject = lv > 0.05 * top
    inband = np.isfinite(foc) & (foc >= START + MARGIN) & (foc <= END - MARGIN)
    m = tifffile.memmap(str(RENDER / ref / 'master.tiff'))
    lum = np.nan_to_num(0.2126 * m[..., 0] + 0.7152 * m[..., 1] + 0.0722 * m[..., 2]).astype(np.float32)
    del m
    vis = np.array([float((lum[y:y + S, x:x + S] > KEY).mean()) for y, x in zip(ys, xs)])
    del lum
    visible = vis >= 0.75
    detail = (P['B2'] > 100 * floor) & inband & visible
    gl_thr = np.percentile(mx[detail], 95)
    glint = detail & (mx >= gl_thr)
    det = detail & ~glint
    t1, t2 = np.percentile(mx[det], [100 / 3, 200 / 3])
    flat = visible & (P['B2'] < 3 * floor) & subject
    f1, f2 = np.percentile(lv[flat], [100 / 3, 200 / 3])
    ground = (lv < 0.01 * top) & (np.arange(len(ys)) % 7 == 0)
    cls = dict(detail=det, glint=glint, dim=det & (mx < t1), middle=det & (mx >= t1) & (mx < t2), bright=det & (mx >= t2),
               flat_dim=flat & (lv < f1), flat_mid=flat & (lv >= f1) & (lv < f2), flat_bright=flat & (lv >= f2),
               ground=ground)
    rec = dict(ref=ref, band=[START + MARGIN, END - MARGIN], counts={k: int(v.sum()) for k, v in cls.items()},
               glint_threshold=float(gl_thr), tercile_mx=[float(t1), float(t2)], flat_lv_terciles=[float(f1), float(f2)],
               top_level=float(top), positions=int(len(ys)), inband=int(inband.sum()),
               flat_focus_measured=int(np.isfinite(foc[flat]).sum()))
    np.savez(AN / 'select.npz', ys=ys, xs=xs, lv=lv, mx=mx, floor=foc * 0 + floor, foc=foc, vis=vis,
             **{'P_' + k: v for k, v in P.items()}, **{'c_' + k: v for k, v in cls.items()})
    (AN / 'select.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps(rec))


def load_sel():
    z = np.load(AN / 'select.npz')
    return {k: z[k] for k in z.files}


def used(sel):
    return sel['c_detail'] | sel['c_glint'] | sel['c_flat_dim'] | sel['c_flat_mid'] | sel['c_flat_bright'] | \
        sel['c_ground']


def box_of(sel):
    k = sel['c_detail'] | sel['c_glint']
    ys, xs = sel['ys'][k], sel['xs'][k]
    return (max(0, int(ys.min()) - 256), int(ys.max()) + S + 256, max(0, int(xs.min()) - 256), int(xs.max()) + S + 256)


def pair(Z, Xs):
    sel = load_sel()
    u = used(sel)
    ys, xs = sel['ys'][u], sel['xs'][u]
    est = (sel['c_detail'] | sel['c_glint'])[u]
    Zimg = np.asarray(green(Z), dtype=np.float32)
    FZ = an.spectra(Zimg, ys, xs)
    box = box_of(sel)
    (AN / 'pairs').mkdir(parents=True, exist_ok=True)
    for X in Xs:
        Ximg = np.asarray(green(X), dtype=np.float32)
        gm = an.geom(Zimg, Ximg, box)
        field = an.local_field(Zimg, Ximg, gm, ys, xs, est)
        FX = an.cut(Ximg, gm, ys, xs, field[:2])
        ry, rx = an.refine(FZ, FX)
        FX *= np.exp(2j * np.pi * (an.FY[None] * ry[:, None, None] + an.FX[None] * rx[:, None, None])).astype(
            np.complex64)
        out = dict(ys=ys, xs=xs, ry=ry, rx=rx, fy=field[0], fx=field[1])
        Cr = (FZ * np.conj(FX)).real
        for k, m in MASK.items():
            out['C_' + k] = Cr[:, m].sum(1)
            out['PZ_' + k] = (np.abs(FZ[:, m]) ** 2).sum(1)
            out['PX_' + k] = (np.abs(FX[:, m]) ** 2).sum(1)
        del Cr, FX
        np.savez(AN / 'pairs' / ('%s__%s.npz' % (Z, X)), **out)
        info = dict(Z=Z, X=X, geom=gm, field=field[2], refine_rms=float(np.sqrt(np.mean((ry ** 2 + rx ** 2)[est]))),
                    refine_p90=float(np.percentile(np.hypot(ry, rx)[est], 90)))
        (AN / 'pairs' / ('%s__%s.json' % (Z, X))).write_text(json.dumps(info, indent=1) + '\n')
        print('%s vs probe %s: affine rms %.3f (%d/%d), field shift rms %.3f scatter %.3f, refine rms %.3f p90 %.3f' % (
            X, Z, gm['rms'], gm['used'], gm['of'], field[2]['smoothed_rms'], field[2]['scatter_rms'],
            info['refine_rms'], info['refine_p90']), flush=True)
        del Ximg


def gauss_filter(img, sigma, box):
    y0, y1, x0, x1 = box
    crop = np.asarray(img[y0:y1, x0:x1], dtype=np.float64)
    fy = np.fft.fftfreq(crop.shape[0])[:, None]
    fx = np.fft.fftfreq(crop.shape[1])[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(crop) * np.exp(-2 * np.pi ** 2 * sigma ** 2 * (fy ** 2 + fx ** 2))))


def plants(ref, usm=None):
    """Planted arms from ref, written as green .npy in plants/: blur0.2 and blur0.3 (true Gaussians, Fourier); noise
    (independent white Gaussian noise added, its sd chosen so the flat-mid tiles' B3 power doubles); and, given
    usm=(radius, amount), usm<r>_<a> = ref + amount x (ref - Gaussian_radius(ref)) on the analysis box."""
    PL.mkdir(parents=True, exist_ok=True)
    sel = load_sel()
    img = np.asarray(an.green(ref), dtype=np.float32)
    box = box_of(sel)
    y0, y1, x0, x1 = box
    rec = {}
    if usm is None:
        for s in (0.2, 0.3):
            B = img.copy()
            B[y0:y1, x0:x1] = gauss_filter(img, s, box).astype(np.float32)
            np.save(PL / ('%s-blur%.1f.npy' % (ref, s)), B)
            del B
        # noise: white noise of variance v adds v x sum(WIN^2) x (bins in band) / (S*S) ... measured, not modelled:
        fm = sel['c_flat_mid']
        p3 = np.median(sel['P_B3'][fm])
        nb = MASK['B3'].sum()
        w2 = float((an.WIN ** 2).sum())
        v = p3 / (nb * w2)
        rng = np.random.default_rng(20261216)
        Nn = img.copy()
        Nn[y0:y1, x0:x1] += rng.normal(0.0, np.sqrt(v), size=(y1 - y0, x1 - x0)).astype(np.float32)
        np.save(PL / ('%s-noise.npy' % ref), Nn)
        rec['noise_sd'] = float(np.sqrt(v))
    else:
        r, a = usm
        B = img.copy()
        B[y0:y1, x0:x1] = (img[y0:y1, x0:x1] + a * (img[y0:y1, x0:x1] - gauss_filter(img, r, box))).astype(np.float32)
        np.save(PL / ('%s-usm.npy' % ref), B)
        rec['usm'] = [r, a]
    (PL / ('%s-plants.json' % ref)).write_text(json.dumps(rec) + '\n')
    print(rec)


def usm_fit(ref, target_tag, probe):
    """Unsharp mask (radius, amount) that makes ref's detail tiles' band power match target's in B2 and B3 (median of
    per-tile P(target)/P(ref) through the pairs against the probe), searched on a grid using ref's own tile spectra."""
    sel = load_sel()
    det = sel['c_detail']
    zr = np.load(AN / 'pairs' / ('%s__%s.npz' % (probe, ref)))
    zt = np.load(AN / 'pairs' / ('%s__%s.npz' % (probe, target_tag)))
    u = used(sel)
    d = det[u]
    want = {k: float(np.median(zt['PX_' + k][d] / zr['PX_' + k][d])) for k in ('B2', 'B3')}
    img = np.asarray(an.green(ref), dtype=np.float32)
    F = an.spectra(img, sel['ys'][det], sel['xs'][det])
    PW = np.abs(F) ** 2
    del F
    best = None
    for r in np.arange(0.4, 2.01, 0.1):
        Hb = 1 - np.exp(-2 * np.pi ** 2 * r ** 2 * an.FR ** 2)
        for a in np.arange(0.0, 3.001, 0.02):
            H2 = (1 + a * Hb) ** 2
            got = {k: float(np.median((PW[:, MASK[k]] * H2[MASK[k]]).sum(1) / PW[:, MASK[k]].sum(1)))
                   for k in ('B2', 'B3')}
            err = sum((np.log(got[k]) - np.log(want[k])) ** 2 for k in got)
            if best is None or err < best[0]:
                best = (err, float(r), float(a), got)
    print('want', want, 'best radius %.1f amount %.2f got %s' % (best[1], best[2], best[3]))
    return best[1], best[2], want, best[3]


if __name__ == '__main__':
    c = sys.argv[1]
    busy(True)
    try:
        if c == 'select':
            select(sys.argv[2])
        elif c == 'pair':
            pair(sys.argv[2], sys.argv[3:])
        elif c == 'plants':
            plants(sys.argv[2])
        elif c == 'usm':
            r, a, want, got = usm_fit(sys.argv[2], sys.argv[3], sys.argv[4])
            plants(sys.argv[2], usm=(r, a))
            (PL / ('%s-usm-fit.json' % sys.argv[2])).write_text(json.dumps(dict(radius=r, amount=a, want=want,
                                                                                got=got)) + '\n')
        else:
            raise SystemExit(__doc__)
    finally:
        busy(False)
