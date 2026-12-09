"""Contour treads in smooth areas, product 8-bit view without and with STREHL_DITHER=tpdf.

python banding_fix.py <out.json> <label> <dump-off> <dump-on>
Both dumps are finish-fix.rs `dump` of the same master and recipe; only the switch differs, so
disp.f32 is the same and disp8.u8 is the product's codes in each arm. Smooth mask and tread
measure as the audit's banding.py (experiments/audit-2026-12-08/finish): green channel, local
gradient < 0.5 code/px, fine noise < 0.5 code rms, level above code 2; treads = runs of one code
along every 8th row inside the mask, and along every 8th column of each 512-row band. Also the review lane's estimator: the quantisation error (code minus float) low-passed (Gaussian
sigma 2, 4, 8 and 16 px; white noise of rms s low-passed reads s / (2 sigma sqrt(pi))) over the eroded smooth mask, rms, and the total error rms (added noise); tread
shares are pixel-weighted over strips. Also: the share of exactly-black pixels kept black and of
255 kept 255, and the mean code difference (dither must not move the level).
Control (run first, `controls`): the product path cannot be fed a synthetic ramp here, so the
tread measure is checked on the audit's noise-free ramp (treads ~10 px) and the dither's own
unit test covers the ramp through the product function.
"""
import sys, json, pathlib
import numpy as np
from scipy import ndimage as ndi

def treads(codes, mask, step=8):
    runs = []
    for y in range(0, codes.shape[0], step):
        v = np.where(mask[y], codes[y].astype(np.int64), -1)
        ch = np.flatnonzero(np.diff(v) != 0) + 1
        st, en = np.r_[0, ch], np.r_[ch, len(v)]
        for s0, e0 in zip(st, en):
            if v[s0] >= 0 and e0 - s0 < codes.shape[1]:
                runs.append(e0 - s0)
    r = np.array(runs) if runs else np.array([0])
    w = r.astype(np.float64)
    return {'mean': float(r.mean()), 'frac_px_in_ge8': float(w[r >= 8].sum() / max(w.sum(), 1)), 'n': int(r.size),
            'px': float(w.sum()), 'px_ge8': float(w[r >= 8].sum())}

if __name__ == '__main__':
    if sys.argv[1] == 'controls':
        x = np.tile(np.arange(2000) / 10.0, (64, 1)) + 20
        print(json.dumps({'ramp_clean': treads(np.round(x), np.ones_like(x, bool), 1)})); sys.exit()
    out_path, label = sys.argv[1], sys.argv[2]
    def load(d):
        d = pathlib.Path(d); m = json.loads((d / 'meta.json').read_text())
        return d, m, m['width'], m['height']
    d0, m0, W, H = load(sys.argv[3]); d1, m1, _, _ = load(sys.argv[4])
    disp = np.memmap(d0 / 'disp.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
    c0 = np.memmap(d0 / 'disp8.u8', dtype=np.uint8, mode='r').reshape(H, W, 3)
    c1 = np.memmap(d1 / 'disp8.u8', dtype=np.uint8, mode='r').reshape(H, W, 3)
    acc = {'off': [], 'tpdf': [], 'off_cols': [], 'tpdf_cols': []}
    lf = {k: {'tot': 0.0, 'n': 0, 'lp2': 0.0, 'n2': 0, 'lp4': 0.0, 'n4': 0, 'lp8': 0.0, 'n8': 0, 'lp16': 0.0, 'n16': 0} for k in ('off', 'tpdf')}; mask_px = 0
    blk = {'zero_kept': [0, 0], 'white_kept': [0, 0]}; dmean = 0.0
    for y0 in range(0, H, 512):
        g = np.asarray(disp[y0:y0 + 512, :, 1], np.float32) * 255
        sm = ndi.gaussian_filter(g, 3)
        grad = np.hypot(*np.gradient(sm))
        noise = np.sqrt(np.maximum(ndi.uniform_filter((g - ndi.gaussian_filter(g, 1.5)) ** 2, 15), 0))
        mask = (grad < 0.5) & (noise < 0.5) & (sm > 2.0)
        mask_px += int(mask.sum())
        a = np.asarray(c0[y0:y0 + 512]); b = np.asarray(c1[y0:y0 + 512])
        acc['off'].append(treads(a[..., 1], mask)); acc['tpdf'].append(treads(b[..., 1], mask))
        # the same along columns (the review lane: row runs alone are direction-dependent)
        acc['off_cols'].append(treads(a[..., 1].T, mask.T)); acc['tpdf_cols'].append(treads(b[..., 1].T, mask.T))
        # Low-frequency quantisation error (the review lane's estimator): code minus the float view,
        # low-passed by a Gaussian (sigma 2 px: about -6 dB near 0.1 cy/px; and sigma 4), rms over the
        # smooth mask eroded by 3 sigma; plus the total error rms (what the dither adds).
        for arm, c in (('off', a), ('tpdf', b)):
            e = c[..., 1].astype(np.float32) - g
            lf[arm]['tot'] += float((e[mask] ** 2).sum()); lf[arm]['n'] += int(mask.sum())
            for sg in (2, 4, 8, 16):
                inner = ndi.binary_erosion(mask, iterations=3 * sg)
                el = ndi.gaussian_filter(e, sg)
                lf[arm][f'lp{sg}'] += float((el[inner] ** 2).sum()); lf[arm][f'n{sg}'] += int(inner.sum())
        z = a == 0; blk['zero_kept'][0] += int(z.sum()); blk['zero_kept'][1] += int((b[z] == 0).sum())
        wt = a == 255; blk['white_kept'][0] += int(wt.sum()); blk['white_kept'][1] += int((b[wt] == 255).sum())
        dmean += float((b.astype(np.float64) - a).sum())
    res = {'label': label, 'smooth_mask_frac': mask_px / (W * H), 'switches': [m0['switches'], m1['switches']]}
    for k, rows in acc.items():
        n = sum(r['n'] for r in rows)
        res[k] = {'tread_mean': sum(r['mean'] * r['n'] for r in rows) / max(n, 1),
                  # pixel-weighted over all strips (the review lane: not run-count weighted)
                  'frac_px_in_tread_ge8': sum(r['px_ge8'] for r in rows) / max(sum(r['px'] for r in rows), 1)}
    for k, v in lf.items():
        res[k]['err_rms_codes'] = (v['tot'] / max(v['n'], 1)) ** 0.5
        res[k]['lowpass_err_rms_codes_sigma2'] = (v['lp2'] / max(v['n2'], 1)) ** 0.5
        for sg in (4, 8, 16):
            res[k][f'lowpass_err_rms_codes_sigma{sg}'] = (v[f'lp{sg}'] / max(v[f'n{sg}'], 1)) ** 0.5
            res[k][f'lowpass_px_sigma{sg}'] = v[f'n{sg}']
    res['black_px_kept_black'] = blk['zero_kept'][1] / max(blk['zero_kept'][0], 1)
    res['white_px_kept_white'] = blk['white_kept'][1] / max(blk['white_kept'][0], 1)
    res['black_px'] = blk['zero_kept'][0]; res['white_px'] = blk['white_kept'][0]
    res['mean_code_shift'] = dmean / (W * H * 3)
    print(json.dumps(res), flush=True)
    p = pathlib.Path(out_path); allr = json.loads(p.read_text()) if p.exists() else {}
    allr[label] = res; p.write_text(json.dumps(allr, indent=1))
