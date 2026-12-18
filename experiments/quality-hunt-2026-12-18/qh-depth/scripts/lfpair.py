"""A stereo pair from inside the lens's aperture (focal-stack synthesis, lfview.py) over a large region,
coloured and toned like the render's own picture, plus the depth-map warp (DIBR) of the same region
for comparison.

usage: python lfpair.py <vol.npy> <finedepth.npz> <render dir> <x0> <y0> <size> <rho> <k0> <u> <lam>
                        <slope> <out prefix>

- Aperture views at pupil positions +u and -u (horizontal): the sheared sum over frames, divided by
  the depth-invariant kernel computed for five kernel depths (zc 6 .. 54) and blended per pixel by the
  fine depth (smoothed, sigma 6 px; filled by normalised convolution where the contrast is under 20).
- Colour: camera RGB to the master's linear RGB by a 3 x 3 least-squares fit on 16 px-blurred
  copies (insensitive to the views' parallax of under 20 px); tone: per-channel monotone curves
  fitted from the master to the render's own result.tiff (quantile mapping), so the views look like
  the finished picture. Both fits are reported.
- DIBR: the render's own result.tiff (reduced to plane px by 2 x 2 means) forward-warped by
  +-slope/2 (z - k0) plane px with a depth test (near = higher frame index wins), holes filled
  from the far side (the deeper of the two neighbours along the row), hole share reported.
Left-eye image: the one in which near content sits further right (crossed disparity).
"""
import json
import os
import sys
import time

import cv2
import numpy as np
import scipy.fft as sfft
import tifffile
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(__file__))
from lfview import h_spec  # noqa: E402

ZC = [6, 18, 30, 42, 54]


def raw_sum(vol, x0, y0, n, rho, k0, u):
    K = vol.shape[0]
    fy = sfft.fftfreq(n)[:, None]
    fx = sfft.rfftfreq(n)[None, :]
    acc = np.zeros((3, n, n // 2 + 1), np.complex128)
    for k in range(K):
        fr = np.asarray(vol[k, y0:y0 + n, x0:x0 + n, :], np.float32)
        ph = np.exp(-2j * np.pi * fx * u * rho * (k - k0))
        for c in range(3):
            acc[c] += sfft.rfft2(fr[..., c], workers=8) * ph
    return acc


def views_from(acc, n, rho, u, lam, K, zmap):
    fy = sfft.fftfreq(n)[:, None]
    fx = sfft.rfftfreq(n)[None, :]
    outs = []
    for zc in ZC:
        H = h_spec(K, zc, rho, (u, 0.0), fy, fx)
        W = np.conj(H) / (np.abs(H) ** 2 + lam * K * K)
        outs.append(np.stack([sfft.irfft2(acc[c] * W, s=(n, n), workers=8) for c in range(3)], -1))
    z = np.clip(zmap, ZC[0], ZC[-1])
    out = np.zeros_like(outs[0])
    step = ZC[1] - ZC[0]
    for i, zc in enumerate(ZC):
        wgt = np.clip(1 - np.abs(z - zc) / step, 0, 1)
        out += outs[i] * wgt[..., None]
    return out.astype(np.float32)


def fill_depth(dep, con, sig=40):
    w = (con >= 20).astype(np.float32)
    num = gaussian_filter(dep * w, sig)
    den = gaussian_filter(w, sig)
    f = np.where(den > 1e-4, num / np.maximum(den, 1e-6), np.nan)
    f = np.where(np.isfinite(f), f, np.nanmedian(dep[con >= 20]))
    return np.where(con >= 20, dep, f)


def tone_luts(master, result):
    """Per channel, quantile mapping from the master to the render's result (monotone by
    construction; the render's develop acts per pixel almost everywhere)."""
    luts = []
    p = np.linspace(0, 1, 2049)
    for c in range(3):
        x = np.quantile(master[..., c], p)
        y = np.quantile(result[..., c], p)
        x, i = np.unique(x, return_index=True)
        luts.append((x, y[i]))
    return luts


def apply_luts(img, luts):
    out = np.zeros_like(img)
    for c in range(3):
        x, y = luts[c]
        out[..., c] = np.interp(img[..., c], x, y)
    return out


def dibr(img, z, k0, s):
    """Forward warp by s (z - k0) px along x with a depth test; holes filled from the far side."""
    h, w, _ = img.shape
    out = np.zeros_like(img)
    zb = np.full((h, w), -np.inf, np.float32)
    xs = np.arange(w)[None, :] + s * (z - k0)
    xi = np.round(xs).astype(np.int64)
    order = np.argsort(z, axis=None)            # far first, near overwrites
    yy, xx = np.unravel_index(order, z.shape)
    tx = xi[yy, xx]
    ok = (tx >= 0) & (tx < w)
    yy, xx, tx = yy[ok], xx[ok], tx[ok]
    out[yy, tx] = img[yy, xx]
    zb[yy, tx] = z[yy, xx]
    hole = ~np.isfinite(zb)
    # fill: per row, from the deeper neighbour
    for y in np.where(hole.any(1))[0]:
        row, zr, hr = out[y], zb[y], hole[y]
        idx = np.arange(w)
        lft = np.maximum.accumulate(np.where(~hr, idx, -1))
        rgt = np.minimum.accumulate(np.where(~hr, idx, w)[::-1])[::-1]
        for x in np.where(hr)[0]:
            a, b = lft[x], rgt[x]
            if a < 0 and b >= w:
                continue
            if a < 0:
                src = b
            elif b >= w:
                src = a
            else:
                src = a if zr[a] < zr[b] else b
            row[x] = row[src]
    return out, hole


def main():
    vpath, fpath, rdir = sys.argv[1:4]
    x0, y0, n = (int(v) for v in sys.argv[4:7])
    rho, k0, u, lam, slope = (float(v) for v in sys.argv[7:12])
    pre = sys.argv[12]
    t0 = time.time()
    vol = np.load(vpath, mmap_mode="r")
    K = vol.shape[0]
    fd = np.load(fpath)
    dep = fd["depth"][y0:y0 + n, x0:x0 + n]
    con = fd["con"][y0:y0 + n, x0:x0 + n]
    zf = gaussian_filter(fill_depth(dep, con), 6)
    master = tifffile.imread(os.path.join(rdir, "master.tiff"))[2 * y0:2 * (y0 + n), 2 * x0:2 * (x0 + n)]
    master = master.reshape(n, 2, n, 2, 3).mean((1, 3))
    result = tifffile.imread(os.path.join(rdir, "result.tiff"))[2 * y0:2 * (y0 + n), 2 * x0:2 * (x0 + n)]
    result = result.astype(np.float32).reshape(n, 2, n, 2, 3).mean((1, 3))
    luts = tone_luts(master, result)
    rep = {}
    V = {}
    for name, uu in (("right", -u), ("left", u)):
        acc = raw_sum(vol, x0, y0, n, rho, k0, uu)
        V[name] = views_from(acc, n, rho, uu, lam, K, zf)
        print(f"{name} view {time.time() - t0:.0f} s", flush=True)
    # colour matrix on blurred copies
    bl = lambda a: np.stack([gaussian_filter(a[..., c], 16) for c in range(3)], -1)
    vb = bl(0.5 * (V["left"] + V["right"])).reshape(-1, 3)
    mb = bl(master).reshape(-1, 3)
    M = np.linalg.lstsq(vb, mb, rcond=None)[0]
    rep["colour_matrix"] = M.tolist()
    rep["colour_fit_r2"] = float(1 - np.sum((vb @ M - mb) ** 2) / np.sum((mb - mb.mean(0)) ** 2))
    for name in ("left", "right"):
        lin = np.clip(V[name] @ M, 0, None)
        img = apply_luts(lin, luts)
        cv2.imwrite(f"{pre}-lf-{name}.png", np.clip(img / 257, 0, 255).astype(np.uint8)[..., ::-1])
    # DIBR of the same region from the finished picture
    zr = zf.astype(np.float32)
    for name, sg in (("left", +1), ("right", -1)):
        img, hole = dibr(result, zr, k0, sg * slope / 2)
        rep[f"dibr_{name}_hole_share"] = float(hole.mean())
        cv2.imwrite(f"{pre}-dibr-{name}.png", np.clip(img / 257, 0, 255).astype(np.uint8)[..., ::-1])
    cv2.imwrite(f"{pre}-picture.png", np.clip(result / 257, 0, 255).astype(np.uint8)[..., ::-1])
    rep.update(dict(region=[x0, y0, n], rho=rho, k0=k0, u=u, lam=lam, slope=slope, zc=ZC,
                    seconds=time.time() - t0))
    json.dump(rep, open(f"{pre}-report.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
