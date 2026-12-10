"""Reduce a developed 16-bit sRGB TIFF by a box of 6 in linear light and write a PNG overview."""
import sys
import numpy as np
import tifffile
import rl

src, dst = sys.argv[1], sys.argv[2]
f = int(sys.argv[3]) if len(sys.argv) > 3 else 6
a = tifffile.memmap(src, mode='r')
H, W = a.shape[0] // f * f, a.shape[1] // f * f
out = np.zeros((H // f, W // f, 3), np.float32)
for y0 in range(0, H, f * 64):
    blk = rl.srgb_decode(np.asarray(a[y0:y0 + f * 64, :W], np.float32) / 65535.0)
    hh = blk.shape[0] // f
    out[y0 // f:y0 // f + hh] = blk[:hh * f].reshape(hh, f, W // f, f, 3).mean((1, 3))
rl.png(dst, rl.srgb_encode(out))
print('wrote', dst, out.shape)
