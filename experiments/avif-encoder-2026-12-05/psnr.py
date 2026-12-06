"""PSNR of a decoded yuv444p10le frame against the reference, per plane.

Usage: python psnr.py ref.yuv test.yuv
Peak is 1023 (10-bit full range). Also prints the max absolute error and the
fraction of samples that differ. Both files are read as native decoder output
(no range or format conversion).
"""

import sys

import numpy as np

ref = np.fromfile(sys.argv[1], dtype="<u2").astype(np.int32)
test = np.fromfile(sys.argv[2], dtype="<u2").astype(np.int32)
assert ref.size == test.size, (ref.size, test.size)
n = ref.size // 3
out = []
mse_all = 0.0
for i, name in enumerate("yuv"):
    d = ref[i * n : (i + 1) * n] - test[i * n : (i + 1) * n]
    mse = float(np.mean(d.astype(np.float64) ** 2))
    mse_all += mse / 3
    psnr = float("inf") if mse == 0 else 10 * np.log10(1023**2 / mse)
    out.append(f"{name}={psnr:.3f}")
out.append(f"all={10 * np.log10(1023**2 / mse_all) if mse_all else float('inf'):.3f}")
d = np.abs(ref - test)
out.append(f"maxerr={int(d.max())}")
out.append(f"changed={float(np.mean(d > 0)):.4f}")
print("psnr " + " ".join(out))
