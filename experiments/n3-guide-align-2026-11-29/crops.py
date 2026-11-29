"""Matched native crops of two renders where they differ most, content-registered.

    python crops.py <a.tif> <b.tif> <out-dir> <label-a> <label-b> [count] [size]

Both renders are 16-bit sRGB TIFFs of one stack. A different warp map moves
the output frame itself (reference placement, cover fit), so equal pixel
coordinates are not equal content. Candidate windows on a grid (`size` px,
default 400) are registered by phase correlation of luma (integer shift,
within +-96 px), and scored after registration by mean |a - b| weighted by
the local structure of `a` (plain ground does not win). The `count` best are
cropped at native scale from both renders with one display transform (16 bit
to 8 bit by /257, nothing else), plus their difference x8 about mid-grey.
Origins, shifts and sizes go to <out-dir>/crops.json.
"""
import json
import os
import sys

import numpy as np
import tifffile
from PIL import Image


def luma(img):
    return 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]


def shift_of(pa, pb, lim):
    """Integer (dy, dx) such that pb[y + dy, x + dx] ~ pa[y, x]."""
    wa = (pa - pa.mean()) * np.hanning(pa.shape[0])[:, None] * np.hanning(pa.shape[1])[None, :]
    wb = (pb - pb.mean()) * np.hanning(pb.shape[0])[:, None] * np.hanning(pb.shape[1])[None, :]
    fa, fb = np.fft.rfft2(wa), np.fft.rfft2(wb)
    r = fb * np.conj(fa)
    r /= np.abs(r) + 1e-9
    c = np.fft.irfft2(r, s=pa.shape)
    c = np.fft.fftshift(c)
    cy, cx = pa.shape[0] // 2, pa.shape[1] // 2
    win = c[cy - lim:cy + lim + 1, cx - lim:cx + lim + 1]
    dy, dx = np.unravel_index(np.argmax(win), win.shape)
    return int(dy - lim), int(dx - lim)


def main():
    a_path, b_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
    la, lb = sys.argv[4], sys.argv[5]
    count = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    size = int(sys.argv[7]) if len(sys.argv) > 7 else 400
    lim = 96
    os.makedirs(out, exist_ok=True)
    a = tifffile.imread(a_path)
    b = tifffile.imread(b_path)
    assert a.shape == b.shape, (a.shape, b.shape)
    ya, yb = luma(a.astype(np.float32)), luma(b.astype(np.float32))
    h, w = ya.shape
    cands = []
    pad = lim + 8
    big = size + 2 * pad
    for y0 in range(pad, h - size - pad, size // 2):
        for x0 in range(pad, w - size - pad, size // 2):
            pa = ya[y0 - pad:y0 - pad + big, x0 - pad:x0 - pad + big]
            pb = yb[y0 - pad:y0 - pad + big, x0 - pad:x0 - pad + big]
            if pa.std() < 1.0:
                continue
            dy, dx = shift_of(pa, pb, lim)
            ca = ya[y0:y0 + size, x0:x0 + size]
            cb = yb[y0 + dy:y0 + dy + size, x0 + dx:x0 + dx + size]
            gy, gx = np.gradient(ca)
            struct = float(np.hypot(gx, gy).mean())
            d = float(np.abs(ca - cb).mean())
            cands.append({"x": x0, "y": y0, "shift_b": [dx, dy], "struct": struct, "diff": d})
    smean = np.mean([c["struct"] for c in cands])
    for c in cands:
        c["score"] = c["diff"] * np.sqrt(c["struct"] / smean)
    cands.sort(key=lambda c: -c["score"])
    picks = []
    for c in cands:
        if all(abs(c["x"] - p["x"]) >= size or abs(c["y"] - p["y"]) >= size for p in picks):
            picks.append(c)
        if len(picks) == count:
            break
    to8 = lambda c: np.clip(np.round(c.astype(np.float32) / 257.0), 0, 255).astype(np.uint8)
    rows = []
    for k, p in enumerate(picks):
        x0, y0 = p["x"], p["y"]
        dx, dy = p["shift_b"]
        ca = a[y0:y0 + size, x0:x0 + size]
        cb = b[y0 + dy:y0 + dy + size, x0 + dx:x0 + dx + size]
        names = {}
        for lab, c in ((la, ca), (lb, cb)):
            n = f"crop{k}-{lab}.png"
            Image.fromarray(to8(c)).save(os.path.join(out, n), optimize=True)
            names[lab] = n
        d = (cb.astype(np.float32) - ca.astype(np.float32)) / 257.0 * 8.0 + 128.0
        n = f"crop{k}-diff-x8.png"
        Image.fromarray(np.clip(np.round(d), 0, 255).astype(np.uint8)).save(os.path.join(out, n), optimize=True)
        names["diff_x8"] = n
        rows.append({"origin_a": [x0, y0], "origin_b": [x0 + dx, y0 + dy], "size": size,
                     "mean_abs_diff_8bit": float(np.abs(to8(ca).astype(int) - to8(cb).astype(int)).mean()),
                     "files": names})
    shifts = np.array([c["shift_b"] for c in cands])
    json.dump({"a": a_path, "b": b_path, "labels": [la, lb], "shape": list(a.shape),
               "candidates": len(cands),
               "registration_shift_median_px": np.median(shifts, axis=0).tolist(),
               "registered_mean_abs_luma_diff_8bit_median": float(np.median([c["diff"] for c in cands]) / 257.0),
               "crops": rows},
              open(os.path.join(out, "crops.json"), "w"), indent=1)
    print(json.dumps({"candidates": len(cands), "shift_median": np.median(shifts, axis=0).tolist(),
                      "crops": [(r["origin_a"], r["origin_b"], round(r["mean_abs_diff_8bit"], 2)) for r in rows]}))


if __name__ == "__main__":
    main()
