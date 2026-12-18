"""Review of qh-capture entry 06: is the coarser step's loss local, and is it the optics' loss between planes?

Renders: night 11's product stack as shot (step 17) and as every second (step 34) and every third (step 51)
plane, lane qh-capture's masters (linear float, green channel used). Per 256 px tile the arm is registered
to the full render locally (phase correlation on a 512 px window, Fourier sub-pixel shift; the lane's
method), then per 16 px cell (one depth-map cell) the fine band (difference of Gaussians, sigma 0.5 / 1.0 px,
the lane's band 0) gives sums of full^2, arm^2 and arm x full.

The test the lane did not run: the PHASE of each cell's depth against the arm's planes. The full render's
depth map gives each cell's sharpest plane (fractional, 0-based). Every second plane keeps planes 0, 2, 4,
...: a cell at an even plane is ON an arm plane and should lose nothing to the step; a cell at an odd plane
lies midway (17 units from the nearest arm plane) and carries the step's optical loss. Every third keeps
0, 3, 6, ...: offsets 0 to 1.5 planes. If the measured loss does not depend on the phase, it is not the
step's (noise, registration or the metric). Also per class: steep cells (the depth changes by more than
0.5 plane per cell) against flat ones.

Outputs: per arm and class, "kept" (sum arm x full over sum full^2) and the power ratio (sum arm^2 over sum
full^2); a loss map (PNG, 64 px blocks) and the worst detailed blocks with their phase and slope.

Usage: python -I steplocal.py <full dir> <out prefix> <label>=<arm dir>:<k> ...
"""
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

full, pre = Path(sys.argv[1]), sys.argv[2]
arms = []
for a in sys.argv[3:]:
    lab, rest = a.split("=", 1)
    d, k = rest.rsplit(":", 1)
    arms.append((lab, Path(d), int(k)))
F = tifffile.memmap(str(full / "master.tiff"))
dep = tifffile.imread(str(full / "result.depth.tif"))
idx, con = dep[0], dep[1]
H, W = F.shape[:2]
C, T, M = 16, 256, 128
ch, cw = idx.shape
gy, gx = np.gradient(idx)
slope = np.hypot(gy, gx)  # planes per cell


def band(x):
    return ndi.gaussian_filter(x, 0.5) - ndi.gaussian_filter(x, 1.0)


def local_shift(a, b):
    n0, n1 = a.shape
    win = np.outer(np.hanning(n0), np.hanning(n1))
    A = np.fft.fft2((a - a.mean()) * win)
    B = np.fft.fft2((b - b.mean()) * win)
    R = A * np.conj(B)
    R /= np.maximum(np.abs(R), 1e-12)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)

    def sub(m, c, p):
        d = m - 2 * c + p
        return 0.0 if d == 0 else 0.5 * (m - p) / d
    dy = iy + sub(r[iy - 1, ix], r[iy, ix], r[(iy + 1) % n0, ix])
    dx = ix + sub(r[iy, ix - 1], r[iy, ix], r[iy, (ix + 1) % n1])
    return (dy - n0 if dy > n0 / 2 else dy), (dx - n1 if dx > n1 / 2 else dx)


def fshift(x, dy, dx):
    ky = np.fft.fftfreq(x.shape[0])[:, None]
    kx = np.fft.fftfreq(x.shape[1])[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(x) * np.exp(-2j * np.pi * (ky * dy + kx * dx))))


L = []
for lab, d, k in arms:
    X = tifffile.memmap(str(d / "master.tiff"))
    ff = np.full((ch, cw), np.nan)
    aa = np.full((ch, cw), np.nan)
    af = np.full((ch, cw), np.nan)
    shifts = {}
    for ty in range(H // T):
        for tx in range(W // T):
            y0, x0 = ty * T, tx * T
            ya, xa, yb, xb = y0 - M, x0 - M, y0 + T + M, x0 + T + M
            if ya < 0 or xa < 0 or yb > H or xb > W:
                continue
            a = np.asarray(F[ya:yb, xa:xb, 1], dtype=np.float64)
            b = np.asarray(X[ya:yb, xa:xb, 1], dtype=np.float64)
            dy, dx = local_shift(a, b)
            if abs(dy) > 20 or abs(dx) > 20:
                continue
            shifts[(ty, tx)] = (dy, dx)
            bs = fshift(b, dy, dx)
            fa, fb = band(a)[M:M + T, M:M + T], band(bs)[M:M + T, M:M + T]
            n = T // C
            r = lambda z: z.reshape(n, C, n, C).sum(axis=(1, 3))
            cy, cx = y0 // C, x0 // C
            ff[cy:cy + n, cx:cx + n] = r(fa * fa)
            aa[cy:cy + n, cx:cx + n] = r(fb * fb)
            af[cy:cy + n, cx:cx + n] = r(fa * fb)
    ok = np.isfinite(ff) & (con > 0)
    lvl = np.asarray(F[::C, ::C, 1])[:ch, :cw]
    subj = ok & (lvl > 4 * np.percentile(lvl[ok], 10))
    det = subj & (ff > np.percentile(ff[subj], 70))
    if k == 2:
        off = np.abs(idx - 2 * np.round(idx / 2))  # 0 on an arm plane, 1 midway
        classes = [("on an arm plane (offset < 0.25 plane)", off < 0.25), ("between (0.25-0.75)", (off >= 0.25) & (off <= 0.75)),
                   ("midway (offset > 0.75 plane, 13-17 units)", off > 0.75)]
    else:
        off = np.abs(idx - 3 * np.round(idx / 3))  # 0 to 1.5
        classes = [("on an arm plane (offset < 0.3)", off < 0.3), ("0.3-0.9 plane", (off >= 0.3) & (off < 0.9)),
                   ("0.9-1.5 plane (15-25 units)", off >= 0.9)]
    L.append(f"== {lab} (every {k}th plane, {d.name}); detailed cells {det.sum()}, subject cells {subj.sum()}")

    def stat(m):
        return af[m].sum() / ff[m].sum(), aa[m].sum() / ff[m].sum(), int(m.sum())
    for name, m in classes:
        for sname, sm in (("all", np.ones_like(m)), ("flat (slope < 0.2 plane/cell)", slope < 0.2),
                          ("steep (slope > 0.5 plane/cell)", slope > 0.5)):
            mm = det & m & sm
            if mm.sum() < 20:
                continue
            kept, pw, n = stat(mm)
            L.append(f"  {name}, {sname}: kept {kept:.3f}, power {pw:.3f}, cells {n}")
    # bootstrap the on-plane against midway difference by 4 x 4 cell blocks
    on, mid = classes[0][1] & det, classes[-1][1] & det
    rng = np.random.default_rng(2)
    bl = (np.arange(ch)[:, None] // 4) * 1000 + (np.arange(cw)[None, :] // 4)
    ub = np.unique(bl[det])
    diffs = []
    for _ in range(500):
        pick = rng.choice(ub, len(ub))
        wts = np.bincount(np.searchsorted(ub, pick), minlength=len(ub))
        wmap = np.zeros_like(ff)
        sel = np.isin(bl, ub)
        wmap[sel] = wts[np.searchsorted(ub, bl[sel])]
        k_on = (af * wmap)[on].sum() / (ff * wmap)[on].sum()
        k_mid = (af * wmap)[mid].sum() / (ff * wmap)[mid].sum()
        diffs.append(k_on - k_mid)
    L.append(f"  on-plane minus midway, kept: {stat(on)[0] - stat(mid)[0]:+.3f}, block bootstrap 95 % "
             f"[{np.percentile(diffs, 2.5):+.3f}, {np.percentile(diffs, 97.5):+.3f}]")
    # 64 px block map of kept on detailed cells
    B = 4
    hb, wb = ch // B, cw // B
    s_af = np.nan_to_num(np.where(det, af, 0))[: hb * B, : wb * B].reshape(hb, B, wb, B).sum(axis=(1, 3))
    s_ff = np.nan_to_num(np.where(det, ff, 0))[: hb * B, : wb * B].reshape(hb, B, wb, B).sum(axis=(1, 3))
    cnt = det[: hb * B, : wb * B].reshape(hb, B, wb, B).sum(axis=(1, 3))
    kmap = np.where(cnt >= 8, s_af / np.maximum(s_ff, 1e-30), np.nan)
    img = np.full((hb, wb, 3), 40, np.uint8)
    v = np.clip((kmap - 0.4) / 0.6, 0, 1)
    good = np.isfinite(kmap)
    img[good, 0] = (255 * (1 - v[good])).astype(np.uint8)
    img[good, 1] = (255 * v[good]).astype(np.uint8)
    img[good, 2] = 60
    Image.fromarray(np.kron(img, np.ones((4, 4, 1), np.uint8))).save(f"{pre}-{lab}-map.png")
    order = np.argsort(np.where(good, kmap, 9).ravel())[:10]
    L.append("  worst 64 px blocks (pixel origin y, x; kept; median plane offset; median slope; median plane):")
    for o in order:
        y, x = divmod(int(o), wb)
        cells = (slice(y * B, y * B + B), slice(x * B, x * B + B))
        L.append(f"    {y * B * C},{x * B * C}; {kmap[y, x]:.3f}; {np.median(off[cells]):.2f}; "
                 f"{np.median(slope[cells]):.2f}; {np.median(idx[cells]):.1f}")
    sv = np.array(list(shifts.values()))
    L.append(f"  local shifts: median ({np.median(sv[:, 0]):+.2f}, {np.median(sv[:, 1]):+.2f}) px, tiles {len(sv)}")
    np.savez_compressed(f"{pre}-{lab}-cells.npz", ff=ff, aa=aa, af=af, det=det, off=off)
txt = "\n".join(L) + "\n"
Path(pre + "-steplocal.txt").write_text(txt, encoding="utf-8")
print(txt)
