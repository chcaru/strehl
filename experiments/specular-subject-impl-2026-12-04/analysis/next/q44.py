"""Q44: is part of the scarab's out-of-sRGB blue the daylight matrix applied under halogen light?

usage: q44.py <run>   (runs under $NEXT_ROOT/runs; its master.tiff is linear BT.709 from the D65 matrix)

The master is R_D65 . cam_wb, R = camera_to_srgb (strehl-core color.rs: cam_from_srgb = M . SRGB_TO_XYZ,
rows normalised to sum 1, inverted). cam_wb = C_D65 . master; master' = R_mix . cam_wb. M_mix interpolates the
decoder's illuminant-A and D65 matrices for the A7CR (printed by crates/strehl-raw/examples/q44-matrices.rs from
frame-000001 of the scarab) in 1/CCT, the CCT found where the matrix's white for the as-shot neutral lands (the DNG
specification's method; McCamy's CCT). Reports negative-channel shares in the elytra crop and the hue of its
brightest 1 %, for D65, the interpolated matrix and pure A.
"""
import os
import sys

import numpy as np
import tifffile

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
A = np.array([[0.9185, -0.4857, 0.0505], [-0.3651, 1.1061, 0.2982], [-0.0161, 0.0698, 0.6769]])
D65 = np.array([[0.82, -0.2976, -0.0719], [-0.4296, 1.2053, 0.2532], [-0.0429, 0.1282, 0.5774]])
SRGB_TO_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
AS_SHOT = np.array([1 / 1.7842, 1.0, 1 / 2.5732])  # camera neutral from the as-shot gains R 1.7842 B 2.5732


def cam_from_srgb(m):
    c = m @ SRGB_TO_XYZ
    return c / c.sum(axis=1, keepdims=True)


def cct(xyz):
    x, y = xyz[0] / xyz.sum(), xyz[1] / xyz.sum()
    n = (x - 0.3320) / (0.1858 - y)
    return 449 * n ** 3 + 3525 * n ** 2 + 6823.3 * n + 5520.33


def interpolated():
    t = 5000.0
    for _ in range(30):
        g = np.clip((1 / t - 1 / 6504) / (1 / 2856 - 1 / 6504), 0, 1)
        m = g * A + (1 - g) * D65
        t = cct(np.linalg.solve(m, AS_SHOT))
    return m, t, g


run = sys.argv[1]
mm = tifffile.memmap(f"{ROOT}/{run}/master.tiff")
x, y, w, h = 4600, 2700, 900, 600
rgb = np.asarray(mm[y:y + h, x:x + w, :3]).reshape(-1, 3).astype(np.float64)
cam = rgb @ cam_from_srgb(D65).T
mix, t, g = interpolated()
print(f"as-shot white: CCT {t:.0f} K by the interpolated matrix (weight of A {g:.3f}); D65 matrix alone puts it at "
      f"{cct(np.linalg.solve(D65, AS_SHOT)):.0f} K, A alone at {cct(np.linalg.solve(A, AS_SHOT)):.0f} K")
lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
lit = lum > np.percentile(lum, 50)
top = lum >= np.percentile(lum, 99)


def hue(v):
    r, gg, b = v[:, 0], v[:, 1], v[:, 2]
    return np.degrees(np.arctan2(np.sqrt(3) * (gg - b), 2 * r - gg - b))


for name, m in (("D65 (as rendered)", D65), ("interpolated", mix), ("A", A)):
    out = cam @ np.linalg.inv(cam_from_srgb(m)).T
    neg = out < 0
    h0 = np.median(hue(out[top]))
    print(f"{name:18s}: negative R/G/B {neg[:, 0].mean() * 100:5.1f}/{neg[:, 1].mean() * 100:5.1f}/"
          f"{neg[:, 2].mean() * 100:5.1f} % of the elytra; brighter half {neg[lit].any(axis=1).mean() * 100:5.1f} % "
          f"with any channel negative; brightest 1 % hue {h0:6.1f} deg, any negative {neg[top].any(axis=1).mean() * 100:5.1f} %")
