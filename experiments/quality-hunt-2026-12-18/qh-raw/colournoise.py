"""DERIVED: how much of the developed picture's noise comes from each camera channel, and what a bluer
light would change. dcraw-style pipeline: camera RGB (white balanced) -> linear sRGB through the A7CR's
xyz_to_cam (LibRaw table, read from the frame) with rows normalised; photon noise only (read noise is
under 0.1 % of the subject's variance, fact 241 and frames.csv readlim_share).

A neutral patch whose green sits at G DN gives R = G * rg, B = G * bg in the RAW (rg, bg: the light's
neutral ratios). Per output pixel of a four-shot assembly: one R, two G, one B sample. Variances in DN^2:
g*S per sample. White balance multiplies R by 1/rg and B by 1/bg so the patch is grey.

Scenarios: (a) the owner's lamp, neutral ratios from the camera's as-shot white balance in the frames
(R 1827/1024, B 2635/1024); (b) the butterfly's measured subject medians (R/G 0.67, B/G 0.27) as the
lamp's ratios (an upper bound on the blue deficit for a neutral); (c) a daylight source (the camera's
daylight multipliers from LibRaw: R 2.478/0.932, B 1.396/0.932). Green held at the same DN in all.
"""
import numpy as np

xyz_to_cam = np.array([[0.8200, -0.2976, -0.0719], [-0.4296, 1.2053, 0.2532], [-0.0429, 0.1282, 0.5774]])
srgb_to_xyz = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
cam_rgb = xyz_to_cam @ srgb_to_xyz
cam_rgb = cam_rgb / cam_rgb.sum(axis=1, keepdims=True)
rgb_cam = np.linalg.inv(cam_rgb)
g = 0.404
G = 1000.0  # green DN of a mid-shadow patch on the subject (tile p10 is about 1100 on the butterfly)
Y = np.array([0.2126, 0.7152, 0.0722])

print("rgb_cam (white-balanced camera -> linear sRGB):")
print(np.round(rgb_cam, 3))
for label, rg, bg in (("(a) lamp, as-shot WB", 1024 / 1827, 1024 / 2635),
                      ("(b) lamp, butterfly medians", 0.67, 0.27),
                      ("(c) daylight", 0.932 / 2.478, 0.932 / 1.396)):
    S = np.array([G * rg, G, G * bg])
    n = np.array([1, 2, 1])  # samples per output pixel
    var_wb = g * S / n / np.array([rg, 1, bg]) ** 2 / G ** 2  # relative to the grey level 1
    contrib = rgb_cam ** 2 * var_wb[None, :]  # output channel x camera channel
    out = contrib.sum(axis=1)
    yv = (Y @ rgb_cam) ** 2 * var_wb
    print(f"\n{label}: R/G {rg:.3f}  B/G {bg:.3f}")
    print("  output sd (R, G, B) relative to grey:", np.round(np.sqrt(out), 4),
          " luminance sd:", round(float(np.sqrt(yv.sum())), 4))
    print("  share of luminance variance from camera R, G, B:", np.round(yv / yv.sum(), 3))
    print("  share of output-blue variance from camera R, G, B:", np.round(contrib[2] / out[2], 3))
    # chroma: Cb-like difference B - Y and R - Y
    cb = (np.array([0, 0, 1]) - Y) @ rgb_cam
    cr = (np.array([1, 0, 0]) - Y) @ rgb_cam
    print("  sd of (B - Y), (R - Y):", round(float(np.sqrt((cb ** 2 * var_wb).sum())), 4),
          round(float(np.sqrt((cr ** 2 * var_wb).sum())), 4))
