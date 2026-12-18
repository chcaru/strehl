"""Native-scale crops of the full render and the step arms at the same subject place (qh-capture, entry 06).

Each arm's `result.tiff` (the engine's own sRGB render, 16-bit) is registered locally to the full render's
at the crop (phase correlation on green, a 512 px window), shifted by the whole-pixel part (no resampling:
the sub-pixel remainder, under half a pixel, is left and stated), cut to `size` px, and the three crops
are placed side by side with no scaling, 16-bit to 8-bit by the top byte (identical transform for all).

Usage: python -I crops.py <out dir> <size> <full result.tiff> <label>=<arm result.tiff> ... -- y,x [y,x ...]
"""
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

args = sys.argv[1:]
cut = args.index("--")
out, size, full = Path(args[0]), int(args[1]), args[2]
arms = [a.split("=", 1) for a in args[3:cut]]
places = [tuple(int(v) for v in p.split(",")) for p in args[cut + 1:]]
out.mkdir(parents=True, exist_ok=True)
F = tifffile.imread(full)
A = [(lab, tifffile.imread(p)) for lab, p in arms]


def shift(a, b):
    n = a.shape[0]
    win = np.outer(np.hanning(n), np.hanning(n))
    R = np.fft.fft2((a - a.mean()) * win) * np.conj(np.fft.fft2((b - b.mean()) * win))
    R /= np.maximum(np.abs(R), 1e-12)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)
    return (iy - n if iy > n / 2 else iy), (ix - n if ix > n / 2 else ix)


lines = []
for (y, x) in places:
    cy, cx = y + 128, x + 128
    y0, x0 = cy - size // 2, cx - size // 2
    tiles = [("full (step 17)", F[y0:y0 + size, x0:x0 + size])]
    for lab, X in A:
        wy0, wx0 = cy - 256, cx - 256
        dy, dx = shift(F[wy0:wy0 + 512, wx0:wx0 + 512, 1].astype(np.float32),
                       X[wy0:wy0 + 512, wx0:wx0 + 512, 1].astype(np.float32))
        tiles.append((f"{lab} (shift {dy:+d},{dx:+d})", X[y0 - dy:y0 - dy + size, x0 - dx:x0 - dx + size]))
    row = np.concatenate([(t[1] >> 8).astype(np.uint8) for t in tiles], axis=1)
    name = f"step-{y0}-{x0}-{size}.png"
    Image.fromarray(row).save(out / name)
    lines.append(f"{name}: origin (y {y0}, x {x0}) of the full render, {size} x {size} px each, native scale, left to right: "
                 + "; ".join(t[0] for t in tiles) + "; transform: result.tiff (sRGB 16-bit) top byte")
(out / "captions.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
