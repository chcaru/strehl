"""The rollback exports: the old build's shows the dots, this branch's after the old build's edit clears them.

usage: python -I rollback-check.py ROLLBACK_DIR [REFERENCE.tiff]
REFERENCE: base spot-export of edits-n1.json (no dots), for pixel equality with the old build's export.
"""
import json
import sys
from pathlib import Path

import numpy as np
import tifffile


def code8(path):
    image = tifffile.imread(str(path))
    return ((image[..., :3].astype(np.uint32) + 128) // 257).astype(np.uint8)


def main():
    root = Path(sys.argv[1])
    spots = json.loads((root / "spots-n1.json").read_text(encoding="utf-8"))["ground_spots"]
    old, new = code8(root / "export-o1.tiff"), code8(root / "export-n2.tiff")
    print("old export", old.shape, "new export", new.shape)
    x0, y0 = round(0.05 * 9504), round(0.05 * 6336)
    rows = []
    for s in spots:
        ox, oy = s["origin"]
        lit = [(oy + r[0], ox + c) for r in s["lit"] for c in range(r[1], r[2])]
        lit = [(y, x) for y, x in lit if 0 <= y - y0 < old.shape[0] and 0 <= x - x0 < old.shape[1]]
        if not lit:
            continue
        o = max(int(old[y - y0, x - x0].max()) for y, x in lit)
        n = max(int(new[y - y0, x - x0].max()) for y, x in lit)
        rows.append((o, n))
    print("brightest code over each dot's lit pixels, old build -> this branch:",
          " ".join(f"{o}->{n}" for o, n in rows))
    print("dots visible in the old build's export:", sum(o > 0 for o, _ in rows), "of", len(rows),
          "; black in this branch's:", sum(n == 0 for _, n in rows))
    if len(sys.argv) > 2:
        ref = code8(sys.argv[2])
        print("old build's export equals the no-dot reference:", ref.shape == old.shape and bool((ref == old).all()),
              "differing pixels:", int((ref != old).any(axis=2).sum()) if ref.shape == old.shape else "shape")


if __name__ == "__main__":
    main()
