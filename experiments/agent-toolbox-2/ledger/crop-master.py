"""Cut a window out of a Strehl master (read only) and move the recipe's heals
with it, so that a whole-picture probe stays under 4 GB of memory.
  python crop-master.py <master.tiff> <recipe.json> <x0> <y0> <w> <h> <out.tiff> <out.json>
The Adaptive field keeps its own coordinates, so the look is not the look of
the finished picture; the probe only asks which pixels move."""
import json
import sys

import numpy as np
import tifffile

src, recipe, x0, y0, w, h, out, out_recipe = sys.argv[1:]
x0, y0, w, h = map(int, (x0, y0, w, h))
with tifffile.TiffFile(src) as t:
    page = t.pages[0]
    height, width = page.shape[:2]
    text = page.description
    rows = page.rowsperstrip
    a = np.empty((h, w, 3), np.float32)
    with open(src, "rb") as f:
        for r in range(h):
            strip, inside = divmod(y0 + r, rows)
            f.seek(page.dataoffsets[strip] + (inside * width + x0) * 12)
            a[r] = np.frombuffer(f.read(w * 12), "<f4").reshape(w, 3)
tifffile.imwrite(out, a, photometric="rgb", description=text, metadata=None, rowsperstrip=64)
d = json.load(open(recipe))
kept = []
for q in d.get("heals", []):
    c = [(q["center"][0] * width - x0) / w, (q["center"][1] * height - y0) / h]
    if not all(0.02 < v < 0.98 for v in c):
        continue
    q["center"] = c
    q["radius"] = [q["radius"][0] * width / w, q["radius"][1] * height / h]
    q["source_offset"] = [q["source_offset"][0] * width / w, q["source_offset"][1] * height / h]
    kept.append(q)
if "heals" in d:
    d["heals"] = kept
d.pop("scale_bar", None)
json.dump(d, open(out_recipe, "w"))
print(a.shape, "heals", len(kept), "median", np.median(a, axis=(0, 1)))
