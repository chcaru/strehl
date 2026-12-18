"""Review of qh-shadow, test 1: choose the darkest in-focus body tones myself, then look at today's finished master
against the same pixels with the lane's variance-told Wiener denoiser, under two display transforms.

    python -I dark_pick.py <today master> <depth.tif> <dn model json> <n_eff> <outdir> [count]

Choice (never the lane's list): 16 px cells (the depth map's grid) whose in-focus contrast (depth page 2) is in the
top half of the subject's contrasted cells, and whose mean luminance is in the lowest 10 % of those cells. Windows
of 256 px are ranked by how many such cells they hold (non-overlapping, greedy). Each window, with a 32 px margin, is
denoised per channel with the lane's model (var = a G + b per single group, G the green level smoothed 2 px)
divided by n_eff (1.9 = the lane's lower bound, the strongest), kappa 3 (denoise.wiener, the lane's code, run as is).
Readings per window: mean level, rms change (linear) and the rms change in 8-bit codes under
  A: the lane's fixed transform (v - 0.00025) / (1.1539 - 0.00025), sRGB curve (the develop's slope is close),
  B: the same with 4x lift (2 stops: a stand-in, deliberately generous, for an HDR display showing shadows brighter
     than an sRGB screen does);
and the past-cutoff (0.45-0.50 cycles/px, noise only) amplitude of today over the unrestored master, to show how much
the restoration raises the grain the lane's figure was derived without.
Panels (PNG): native 256 px and 2x of the central 128 px, today | denoised | difference x16 about mid grey, for A
and for B.
"""
import json
import os
import sys

import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts')
import denoise as DN  # noqa: E402
import shadow as S  # noqa: E402

UNRESTORED = r'C:\strehl-scratch\impl\qh-compute\render\cu-off\master.tiff'


def view(c, lift):
    return S.srgb_enc(lift * (c - 0.00025) / (1.1539 - 0.00025))


def main():
    mp, dp, dnj, neff, outdir = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5]
    count = int(sys.argv[6]) if len(sys.argv) > 6 else 3
    os.makedirs(outdir, exist_ok=True)
    m = tifffile.memmap(mp)
    off = tifffile.memmap(UNRESTORED)
    with tifffile.TiffFile(dp) as t:
        focus = t.pages[0].asarray().astype(np.float64)
        con = t.pages[1].asarray().astype(np.float64)
    lv = S.block_mean_lum(m, 16)
    h, w = min(lv.shape[0], con.shape[0]), min(lv.shape[1], con.shape[1])
    lv, con = lv[:h, :w], con[:h, :w]
    subj = (con > 0) & (lv > 0.0015)
    cthr = np.median(con[subj])
    infocus = subj & (con >= cthr)
    lthr = np.percentile(lv[infocus], 10)
    dark = infocus & (lv <= lthr)
    print('cells: subject %d, in focus %d, dark in focus %d; level threshold %.4f' % (subj.sum(), infocus.sum(),
                                                                                       dark.sum(), lthr), flush=True)
    model = json.load(open(dnj))['model']
    prof = np.array(json.load(open(dnj))['shape'])
    pf = np.arange(len(prof)) / 32.0

    def shape_of_f(f):
        return np.interp(f, pf, prof / prof[1:12].mean())

    taken = np.zeros_like(dark)
    res = {'level_threshold': lthr, 'contrast_threshold': cthr, 'n_eff': neff, 'windows': []}
    for _ in range(count):
        # 16 x 16 cells = 256 px windows; count dark cells not yet taken
        cnt = np.zeros((h - 16, w - 16))
        d = (dark & ~taken).astype(float)
        cs = d.cumsum(0).cumsum(1)
        cs = np.pad(cs, ((1, 0), (1, 0)))
        cnt = cs[16:, 16:] - cs[:-16, 16:] - cs[16:, :-16] + cs[:-16, :-16]
        cy, cx = np.unravel_index(np.argmax(cnt), cnt.shape)
        taken[max(cy - 8, 0):cy + 24, max(cx - 8, 0):cx + 24] = True
        y, x = cy * 16, cx * 16
        M = 32
        blk = np.asarray(m[y - M:y + 256 + M, x - M:x + 256 + M, :3], np.float64)
        g = gaussian_filter(blk[..., 1], 2.0)
        dn = np.empty_like(blk)
        for c in range(3):
            a, b = model[c]
            dn[..., c] = DN.wiener(blk[..., c], (a * np.maximum(g, 0) + b) / neff, shape_of_f, 3.0)
        today, den = blk[M:-M, M:-M], dn[M:-M, M:-M]
        o = np.asarray(off[y:y + 256, x:x + 256, 1], np.float64)
        past = float(np.sqrt(S.band_power(today[..., 1], 0.45, 0.50) / S.band_power(o, 0.45, 0.50)))
        row = dict(x=int(x), y=int(y), size=256, dark_cells=int(cnt[cy, cx]),
                   focus_index_median=round(float(np.median(focus[cy:cy + 16, cx:cx + 16])), 1),
                   mean_level_RGB=np.round(today.reshape(-1, 3).mean(0), 5).tolist(),
                   green_p10_p50=np.round(np.percentile(today[..., 1], [10, 50]), 5).tolist(),
                   rms_change_linear_RGB=np.round(np.sqrt(((den - today) ** 2).mean((0, 1))), 6).tolist(),
                   past_cutoff_amp_today_over_unrestored=round(past, 3))
        for name, lift in (('A', 1.0), ('B', 4.0)):
            va, vb = view(today, lift), view(den, lift)
            row['rms_change_codes_' + name] = np.round(255 * np.sqrt(((va - vb) ** 2).mean((0, 1))), 3).tolist()
            row['max_change_codes_' + name] = round(float(255 * np.abs(va - vb).max()), 2)
            diff = np.clip(0.5 + 16 * (va - vb), 0, 1)
            S.save_png(S.row([va, vb, diff]), os.path.join(outdir, 't1-dark-%s-x%d-y%d-256px.png' % (name, x, y)))
            c0 = 64
            z = lambda v: np.repeat(np.repeat(v[c0:c0 + 128, c0:c0 + 128], 2, 0), 2, 1)  # noqa: E731
            S.save_png(S.row([z(va), z(vb), z(diff)]), os.path.join(outdir, 't1-dark-%s-2x-x%d-y%d-128px.png' % (
                name, x + c0, y + c0)))
        res['windows'].append(row)
        print(json.dumps(row), flush=True)
    json.dump(res, open(os.path.join(outdir, 't1-dark.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
