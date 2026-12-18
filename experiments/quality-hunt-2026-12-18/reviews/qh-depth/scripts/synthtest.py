"""Synthetic controls for qh-depth-01 (the aperture views), run through the lane's own lfview.synth and
lftest.blockshift, unchanged.

usage: python synthtest.py <out.txt> [crops prefix]

A. Slope. A textured surface whose depth ramps 0..31 frames down the crop (the lane's scape crop
   covered 0..31), a 64-frame stack (k0 32), Lambertian, no occlusion, blurred exactly by the model
   the views assume (uniform disc of radius rho |k - z| times the Gaussian of sigma 0.5), rho 0.51.
   The views at u = +-0.7 and +-0.35 with one kernel at zc 11.4 (the lane's scape setting) and with
   the five-kernel blend by depth of lfpair.py. The model is exact here, so any shortfall of the slope
   below 2 u rho is the estimator's, not the optics'.
B. Occlusion. An opaque textured bar (depth 44) over a textured ground (depth 14), K 48 frames,
   rho 0.5; frames rendered ray by ray (pupil sampled on a dense grid, each ray takes the bar if it
   hits the bar, else the ground), so the stack is physically correct at the bar's edges. Truth: pinhole
   views from pupil positions -+0.7 (all in focus). Compared on the strip of ground a side view
   uncovers (hidden in the centre view): the lane's aperture view, and a depth-map warp of the true
   centre view (the lane's dibrpair.warp, holes from the deeper neighbour).
C. A glint seen from one side of the pupil only. Ground at depth 20 plus 40 small bright dots whose
   radiance is nonzero only for rays through the left 35 % of the pupil (u_x < -0.3); truth: the
   view from u = -0.7 shows them, the view from +0.7 does not. Read: dot amplitude in the aperture
   views from either side.
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\qh-depth\scripts")
from lfview import synth, disc_spec  # noqa: E402
from lftest import blockshift  # noqa: E402
from dibrpair import warp  # noqa: E402

rng = np.random.default_rng(11)


def texture(n, m=None):
    m = m or n
    t = rng.normal(0, 1, (n, m))
    F = np.fft.fft2(t)
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(m)[None, :]
    f = np.hypot(fy, fx)
    t = np.real(np.fft.ifft2(F / np.maximum(f, 1 / 64.0) ** 0.8))
    t = (t - t.min()) / np.ptp(t)
    return (0.2 + 0.8 * t).astype(np.float32)


def blend(cube, rho, k0, u, lam, zmap, zcs):
    outs = [synth(cube, rho, k0, u, lam, zc)[0][..., 0] for zc in zcs]
    z = np.clip(zmap, zcs[0], zcs[-1])
    step = zcs[1] - zcs[0]
    out = np.zeros_like(outs[0])
    for i, zc in enumerate(zcs):
        out += outs[i] * np.clip(1 - np.abs(z - zc) / step, 0, 1)
    return out


def part_a(lines):
    n, K, k0, rho = 640, 64, 32.0, 0.51
    T = texture(n)
    strip = 20
    zs = np.arange(0, n, strip) * 31.0 / n
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    g0 = np.exp(-2 * (np.pi * 0.5) ** 2 * (fx * fx + fy * fy))
    layers = []
    for j, z in enumerate(zs):
        m = np.zeros((n, n), np.float32)
        m[j * strip:(j + 1) * strip] = 1
        layers.append(np.fft.fft2(T * m))
    cube = np.zeros((K, n, n, 1), np.float32)
    for k in range(K):
        acc = np.zeros((n, n), complex)
        for L, z in zip(layers, zs):
            acc += L * disc_spec(rho * abs(k - z), fy, fx)
        cube[k, :, :, 0] = np.real(np.fft.ifft2(acc * g0))
    dep = np.repeat(zs, strip)[:, None] * np.ones((1, n))
    con = np.full((n, n), 100.0)
    lines.append("A. slope on an exact-model stack (Lambertian, no occlusion, disc blur, rho 0.51, K 64, k0 32, depth 0..31)")
    for u in (0.7, 0.35):
        for mode in ("one kernel zc 11.4", "five-kernel blend by depth"):
            if mode.startswith("one"):
                L = synth(cube, rho, k0, (-u, 0), 1e-3, 11.4)[0][..., 0]
                R = synth(cube, rho, k0, (u, 0), 1e-3, 11.4)[0][..., 0]
            else:
                zcs = [6, 18, 30, 42, 54]
                L = blend(cube, rho, k0, (-u, 0), 1e-3, dep, zcs)
                R = blend(cube, rho, k0, (u, 0), 1e-3, dep, zcs)
            r = blockshift(L, R, dep, con)
            A = np.stack([r[:, 0] - k0, np.ones(len(r))], 1)
            sl = np.linalg.lstsq(A, r[:, 1], rcond=None)[0][0]
            lines.append(f"   u +-{u}, {mode}: slope {abs(sl):.3f} px a frame against 2 u rho = {2 * u * rho:.3f} "
                         f"(ratio {abs(sl) / (2 * u * rho):.3f}), blocks {len(r)}")


def render_rays(n, K, rho, scene, pupil_pts):
    """scene(u) -> (list of (image, alpha, depth)) front to back; frame k = mean over pupil samples of
    the composite of layers each shifted by u rho (k - z)."""
    cube = np.zeros((K, n, n, 1), np.float32)
    for k in range(K):
        acc = np.zeros((n, n), np.float32)
        for (ux, uy) in pupil_pts:
            vis = np.ones((n, n), np.float32)
            img = np.zeros((n, n), np.float32)
            for im, al, z in scene(ux, uy):
                M = np.float32([[1, 0, ux * rho * (k - z)], [0, 1, uy * rho * (k - z)]])
                ims = cv2.warpAffine(im, M, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                als = cv2.warpAffine(al, M, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                img += vis * als * ims
                vis *= 1 - als
            acc += img
        cube[k, :, :, 0] = cv2.GaussianBlur(acc / len(pupil_pts), (0, 0), 0.5)
    return cube


def pinhole(n, rho, k0, scene, ux):
    vis = np.ones((n, n), np.float32)
    img = np.zeros((n, n), np.float32)
    zimg = np.zeros((n, n), np.float32)
    for im, al, z in scene(ux, 0.0):
        M = np.float32([[1, 0, ux * rho * (k0 - z)], [0, 1, 0]])
        ims = cv2.warpAffine(im, M, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        als = cv2.warpAffine(al, M, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        img += vis * als * ims
        zimg += vis * als * z
        vis *= 1 - als
    return img, zimg


def pupil(step=0.06):
    g = np.arange(-1, 1 + 1e-9, step)
    return [(x, y) for x in g for y in g if x * x + y * y <= 1]


def ncc(a, b):
    a = a - a.mean()
    b = b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-12))


def part_b(lines, pre):
    n, K, k0, rho, u = 256, 48, 24.0, 0.5, 0.7
    zb, zf = 14.0, 44.0
    B = texture(n)
    F = texture(n) * 0.6 + 0.4
    al = np.zeros((n, n), np.float32)
    al[:, 110:150] = 1

    def scene(ux, uy):
        return [(F, al, zf), (B, np.ones((n, n), np.float32), zb)]
    pts = pupil(0.06)
    cube = render_rays(n, K, rho, scene, pts)
    centre, zc_img = pinhole(n, rho, k0, scene, 0.0)
    m = 24
    res = []
    for side, uv in (("left", -u), ("right", u)):
        # the lane's view at u corresponds to the pinhole at -u (lfview's sign)
        truth, ztrue = pinhole(n, rho, k0, scene, uv)
        lf1 = synth(cube, rho, k0, (-uv, 0), 1e-3, (zb + zf) / 2)[0][..., 0]
        lfb = blend(cube, rho, k0, (-uv, 0), 1e-3, zc_img, [8, 20, 32, 44])
        img3 = np.repeat(centre[..., None], 3, 2)
        dib, hole = warp(img3, zc_img.astype(np.float32), -uv * rho, k0)
        dib = dib[..., 0]
        # strip: ground visible in the side view whose ground point is hidden in the centre view
        xs = np.arange(n)[None, :] * np.ones((n, 1))
        Xb = xs - uv * rho * (k0 - zb)
        hidden = (Xb >= 110) & (Xb < 150)
        strip = (ztrue == zb) & hidden
        strip[:, :m] = False
        strip[:, -m:] = False
        sd = B[:, 100:160].std()
        for name, v in (("aperture view, one kernel", lf1), ("aperture view, blend by depth", lfb),
                        ("depth-map warp of the centre view", dib)):
            a, t = v[strip], truth[strip]
            gain = np.polyfit(t, a, 1)[0]
            res.append(f"   {side} view, {name}: uncovered strip {strip.sum()} px ({strip.sum() // n} px wide); "
                       f"NCC with the true ground {ncc(a, t):+.3f}, gain {gain:+.2f}, rms error / ground sd "
                       f"{np.sqrt(np.mean((a - t - (a - t).mean()) ** 2)) / sd:.2f}")
        if side == "left" and pre:
            def show(v):
                return np.clip(v * 255, 0, 255).astype(np.uint8)
            x0, x1 = 60, 200
            tiles = [show(centre), show(truth), show(lf1), show(lfb), show(dib)]
            gap = np.full((n, 4), 96, np.uint8)
            row = []
            for i, t in enumerate(tiles):
                row.append(t[:, x0:x1])
                if i < len(tiles) - 1:
                    row.append(gap)
            cv2.imwrite(pre + "-occlusion.png", np.concatenate(row, 1))
    lines.append("B. occlusion: opaque textured bar (depth 44) over textured ground (depth 14), ray-rendered stack "
                 f"(K {K}, rho {rho}, {len(pts)} pupil samples); side views at 0.7 of the pupil")
    lines.extend(res)


def part_c(lines):
    n, K, k0, rho, u, zg = 256, 40, 20.0, 0.5, 0.7, 20.0
    B = texture(n) * 0.3
    dots = np.zeros((n, n), np.float32)
    ys = rng.integers(30, n - 30, 40)
    xs = rng.integers(30, n - 30, 40)
    dots[ys, xs] = 1
    dots = cv2.GaussianBlur(dots, (0, 0), 0.7) * 6

    def scene(ux, uy):
        g = dots if ux < -0.3 else np.zeros_like(dots)
        return [(B + g, np.ones((n, n), np.float32), zg)]
    pts = pupil(0.06)
    cube = render_rays(n, K, rho, scene, pts)
    amp = {}
    for side, uv in (("left (u -0.7)", -u), ("right (u +0.7)", u), ("centre", 0.0)):
        truth, _ = pinhole(n, rho, k0, scene, uv)
        v = synth(cube, rho, k0, (-uv, 0), 1e-3, zg)[0][..., 0]
        base, _ = pinhole(n, rho, k0, lambda a, b: [(B, np.ones((n, n), np.float32), zg)], uv)
        a_t = (truth - base)[ys, xs].mean()
        amp[side] = (a_t, v[ys, xs].mean() - B[ys, xs].mean())
    lines.append("C. a glint seen through the left 35 % of the pupil only (ground and dots at depth 20, in focus "
                 "at k0); dot amplitude above the ground, truth / aperture view")
    for s, (t, v) in amp.items():
        lines.append(f"   {s}: truth {t:.3f}, aperture view {v:.3f}")


def main():
    out = sys.argv[1]
    pre = sys.argv[2] if len(sys.argv) > 2 else None
    lines = []
    part_a(lines)
    print("\n".join(lines), flush=True)
    part_b(lines, pre)
    print("\n".join(lines[-4:]), flush=True)
    part_c(lines)
    open(out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
