"""Orientation thumbnails (resized; orientation only): green of member 1 of the base group at given planes,
binned 8x8 on the green lattice, gamma 1/2.2 on [0, p99.9]. Usage: python thumb.py RUN OUTPNG PLANE..."""
import os, sys
import numpy as np
from PIL import Image
import rawio
run, out = sys.argv[1], sys.argv[2]
planes = [int(x) for x in sys.argv[3:]]
fi = rawio.frame_index(run)
ims = []
for pl in planes:
    n = sorted(k for k, d in fi.items() if d["plane"] == pl and d["tier"] == "base" and d["member"] == 1)[-1]
    p = rawio.restore(os.path.join(run, n + ".straw"), os.path.join(rawio.TMP, "thumb"))
    a, info = rawio.read_tiff(p); os.remove(p)
    act, _ = rawio.active(a, info)
    g = (act[0::2, 1::2].astype(np.float32) + act[1::2, 0::2]) / 2 - 512
    h, w = g.shape[0] // 8 * 8, g.shape[1] // 8 * 8
    g = g[:h, :w].reshape(h // 8, 8, w // 8, 8).mean(axis=(1, 3))
    ims.append(g)
top = np.percentile(np.stack(ims), 99.9)
row = np.concatenate([np.clip(i / top, 0, 1) ** (1 / 2.2) for i in ims], axis=1)
Image.fromarray((row * 255).astype(np.uint8)).save(out)
print(out, row.shape)
