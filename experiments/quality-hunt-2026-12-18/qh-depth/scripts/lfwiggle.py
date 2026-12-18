"""A rocking loop of true aperture views (01) around the lens's pupil, for the close-up.

usage: python lfwiggle.py <vol.npy> <finedepth.npz> <render dir> <x0> <y0> <n> <rho> <k0> <u> <views>
                          <affine a,b,c,d,e,f (master -> volume)> <out.gif>

The region is reduced 2 x 2 (area means) frame by frame, so rho halves; views at pupil positions
u (cos t, sin t) for `views` angles t; each is the sheared sum over frames divided by the kernel for
five depths blended by the fine depth (lfpair.py), coloured by a 3 x 3 fit to the master and toned by
quantile mapping to the render's picture, both brought onto the volume's grid by the given affine.
The loop is written at the reduced size (a third of the Web size, near enough: 0.5 x the plane px).
"""
import sys

import cv2
import numpy as np
import scipy.fft as sfft
import tifffile
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, __import__("os").path.dirname(__file__))
from lfpair import ZC, fill_depth, tone_luts, apply_luts  # noqa: E402
from lfview import h_spec  # noqa: E402


def main():
    vpath, fpath, rdir = sys.argv[1:4]
    x0, y0, n = (int(v) for v in sys.argv[4:7])
    rho, k0, u = (float(v) for v in sys.argv[7:10])
    nv = int(sys.argv[10])
    aff = np.array([float(v) for v in sys.argv[11].split(",")], np.float32).reshape(2, 3)
    out = sys.argv[12]
    vol = np.load(vpath, mmap_mode="r")
    K = vol.shape[0]
    m = n // 2
    r2 = rho / 2
    frames = np.empty((K, m, m, 3), np.float32)
    for k in range(K):
        f = np.asarray(vol[k, y0:y0 + n, x0:x0 + n, :], np.float32)
        frames[k] = f.reshape(m, 2, m, 2, 3).mean((1, 3))
    F = np.stack([np.stack([sfft.rfft2(frames[k, ..., c], workers=8) for c in range(3)]) for k in range(K)])
    fy = sfft.fftfreq(m)[:, None]
    fx = sfft.rfftfreq(m)[None, :]
    fd = np.load(fpath)
    dep, con = fd["depth"][y0:y0 + n, x0:x0 + n], fd["con"][y0:y0 + n, x0:x0 + n]
    z = gaussian_filter(fill_depth(dep, con), 6)[::2, ::2][:m, :m]
    H0, W0 = fd["depth"].shape
    mast = tifffile.imread(f"{rdir}/master.tiff")[: 2 * H0, : 2 * W0].reshape(H0, 2, W0, 2, 3).mean((1, 3))
    mast = cv2.warpAffine(mast.astype(np.float32), aff, (W0, H0))[y0:y0 + n, x0:x0 + n].reshape(m, 2, m, 2, 3).mean((1, 3))
    res = tifffile.imread(f"{rdir}/result.tiff")[: 2 * H0, : 2 * W0].astype(np.float32).reshape(H0, 2, W0, 2, 3).mean((1, 3))
    res = cv2.warpAffine(res, aff, (W0, H0))[y0:y0 + n, x0:x0 + n].reshape(m, 2, m, 2, 3).mean((1, 3))
    luts = tone_luts(mast, res)
    views = []
    M = None
    for i in range(nv):
        t = 2 * np.pi * i / nv
        uu = (u * np.cos(t), u * np.sin(t))
        acc = np.zeros((3, m, m // 2 + 1), np.complex128)
        for k in range(K):
            ph = np.exp(-2j * np.pi * (fx * uu[0] + fy * uu[1]) * r2 * (k - k0))
            acc += F[k] * ph
        outs = []
        for zc in ZC:
            Hk = h_spec(K, zc, r2, uu, fy, fx, sigma0=0.25)
            Wf = np.conj(Hk) / (np.abs(Hk) ** 2 + 1e-3 * K * K)
            outs.append(np.stack([sfft.irfft2(acc[c] * Wf, s=(m, m), workers=8) for c in range(3)], -1))
        zz = np.clip(z, ZC[0], ZC[-1])
        v = np.zeros_like(outs[0])
        for j, zc in enumerate(ZC):
            v += outs[j] * np.clip(1 - np.abs(zz - zc) / (ZC[1] - ZC[0]), 0, 1)[..., None]
        if M is None:
            bl = lambda a: np.stack([gaussian_filter(a[..., c], 8) for c in range(3)], -1).reshape(-1, 3)
            M = np.linalg.lstsq(bl(v), bl(mast), rcond=None)[0]
        img = apply_luts(np.clip(v @ M, 0, None), luts)
        views.append(np.clip(img[12:-12, 12:-12] / 257, 0, 255).astype(np.uint8))
        print(f"view {i + 1}/{nv}", flush=True)
    ims = [Image.fromarray(a) for a in views]
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=120, loop=0)


if __name__ == "__main__":
    main()
