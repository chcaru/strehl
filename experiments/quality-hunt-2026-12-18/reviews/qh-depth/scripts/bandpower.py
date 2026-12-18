"""How much softer are the aperture views than the finished picture? Band power, same grid, same tone.

usage: python bandpower.py <out.txt>

Picture: the render's result.tiff (close-up, n11-decode8), reduced to plane px by 2 x 2 means and
brought onto the alignment reference grid by the lane's own fitted affine
(n11-pair-geometry-consistency.json), region (0, 608) 2560 px, 8-bit as the lane wrote its views.
Views: the lane's n11-lf-left.png and -right.png (the same region and grid, toned to the picture by
quantile mapping). Windows of 128 px, Hann tapered, on the green: radial band power in four bands of
cycles per plane px. Subject windows: depth contrast >= 20 on >= 80 % of the window (in focus).
Control first: windows of the smooth out-of-range blur (contrast >= 20 on < 2 %, picture green sd < 6
of 255), where neither image has detail: the ratio there is the views' own noise and ringing floor.
The same at the Web scale (plane px x 0.5358, area reduction).
Fooled by: noise and ringing raise a view's power (so a subject ratio is an upper bound on detail
kept); a residual shift between the two images does not change band power.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

L = r"C:\strehl-scratch\impl\qh-depth\work"
R = r"C:\strehl-scratch\impl\qh-atlas\r\n11-decode8"
J = r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\qh-depth\results\n11-pair-geometry-consistency.json"
BANDS = [(0.03, 0.08), (0.08, 0.16), (0.16, 0.30), (0.30, 0.50)]


def picture():
    res = tifffile.imread(f"{R}/result.tiff")
    H, W = res.shape[0] // 2, res.shape[1] // 2
    res = res[:2 * H, :2 * W].astype(np.float32).reshape(H, 2, W, 2, 3).mean((1, 3))
    w = np.array(json.load(open(J))["affine_master_to_volume"], np.float32)
    resv = cv2.warpAffine(res, w, (W, H), flags=cv2.INTER_LINEAR)
    return np.clip(resv[608:608 + 2560, 0:2560] / 257, 0, 255).astype(np.uint8)[..., ::-1]


def bandpow(img, ws=128):
    win = np.outer(np.hanning(ws), np.hanning(ws))
    f = np.hypot(np.fft.fftfreq(ws)[:, None], np.fft.fftfreq(ws)[None, :])
    P = np.abs(np.fft.fft2((img - img.mean()) * win)) ** 2
    return np.array([P[(f >= a) & (f < b)].mean() for a, b in BANDS])


def transfer(v, p, ws=128):
    """Shift-compensated per-band gain of v relative to p (Re of the cross spectrum over p's power) and
    the coherence squared, over a Hann window."""
    win = np.outer(np.hanning(ws), np.hanning(ws))
    # cv2.phaseCorrelate windows its inputs IN PLACE (found in this review): hand it copies
    p = np.array(p, np.float32, copy=True)
    v = np.array(v, np.float32, copy=True)
    (dx, dy), _ = cv2.phaseCorrelate(p.copy(), v.copy(), win.astype(np.float32))
    M = np.float32([[1, 0, -dx], [0, 1, -dy]])
    v = cv2.warpAffine(v, M, (ws, ws), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    f = np.hypot(np.fft.fftfreq(ws)[:, None], np.fft.fftfreq(ws)[None, :])
    V = np.fft.fft2((v - v.mean()) * win)
    P = np.fft.fft2((p - p.mean()) * win)
    out = []
    for a, b in BANDS:
        m = (f >= a) & (f < b)
        cr = (V[m] * np.conj(P[m])).sum()
        pp, vv = (np.abs(P[m]) ** 2).sum(), (np.abs(V[m]) ** 2).sum()
        out.append((cr.real / pp, abs(cr) ** 2 / (pp * vv)))
    return np.array(out)


def run(pic, views, con, scale, lines, tag):
    if scale != 1:
        n = int(round(pic.shape[0] * scale))
        pic = cv2.resize(pic, (n, n), interpolation=cv2.INTER_AREA)
        views = {k: cv2.resize(v, (n, n), interpolation=cv2.INTER_AREA) for k, v in views.items()}
        con = cv2.resize(con, (n, n), interpolation=cv2.INTER_NEAREST)
    g = pic[..., 1].astype(np.float32)
    ws = 128
    sub, flat, tr, ctl = [], [], [], []
    for y in range(32, g.shape[0] - ws - 32, ws // 2):
        for x in range(32, g.shape[1] - ws - 32, ws // 2):
            c = (con[y:y + ws, x:x + ws] >= 20).mean()
            pw = bandpow(g[y:y + ws, x:x + ws])
            vw = [bandpow(v[y:y + ws, x:x + ws, 1].astype(np.float32)) for v in views.values()]
            r = np.mean(vw, 0) / np.maximum(pw, 1e-9)
            if c >= 0.8:
                sub.append(r)
                pw_ = g[y:y + ws, x:x + ws].copy()
                tr.append(np.mean([transfer(v[y:y + ws, x:x + ws, 1].astype(np.float32), pw_) for v in views.values()], 0))
                bl = cv2.GaussianBlur(pw_, (0, 0), 1.0)
                ctl.append(transfer(np.roll(bl, (2, 3), (0, 1)), pw_))
            elif c < 0.02 and g[y:y + ws, x:x + ws].std() < 6:
                flat.append(r)
    sub, flat, tr, ctl = np.array(sub), np.array(flat), np.array(tr), np.array(ctl)
    lines.append(f"{tag}: bands (cycles per {'plane' if scale == 1 else 'Web'} px) " +
                 ", ".join(f"{a}-{b}" for a, b in BANDS))
    lines.append(f"   control, smooth out-of-range blur ({len(flat)} windows): view / picture power, median "
                 + ", ".join(f"{v:.2f}" for v in np.median(flat, 0)))
    lines.append(f"   in-focus subject ({len(sub)} windows): view / picture power, median "
                 + ", ".join(f"{v:.2f}" for v in np.median(sub, 0))
                 + "; as amplitude (sqrt): " + ", ".join(f"{np.sqrt(v):.2f}" for v in np.median(sub, 0)))
    cen = [0.5 * (a + b) for a, b in BANDS]
    lines.append("   control for the transfer: the picture against itself blurred by a Gaussian of sigma 1 px and "
                 "shifted (2, 3) px: gain median " + ", ".join(f"{v:.2f}" for v in np.median(ctl[..., 0], 0))
                 + " against the true " + ", ".join(f"{np.exp(-2 * np.pi ** 2 * c * c):.2f}" for c in cen))
    lines.append("   shift-compensated transfer of the views relative to the picture (the picture's detail the view "
                 "carries): gain median " + ", ".join(f"{v:.2f}" for v in np.median(tr[..., 0], 0))
                 + "; coherence squared median " + ", ".join(f"{v:.2f}" for v in np.median(tr[..., 1], 0)))


def main():
    pic = picture()
    views = {s: cv2.imread(f"{L}/pair/n11-lf-{s}.png")[..., ::-1] for s in ("left", "right")}
    fd = np.load(f"{L}/n11-fd15.npz")
    con = fd["con"][608:608 + 2560, 0:2560].astype(np.float32)
    lines = []
    run(pic, views, con, 1, lines, "plane px (half the master's linear resolution)")
    run(pic, views, con, 0.5358, lines, "Web scale (2546 px across the master's 9504)")
    open(sys.argv[1], "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
