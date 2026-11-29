#!/usr/bin/env python3
"""Arms' placement disagreement at the subject, not at the corners.

Usage: python subject-disagreement.py <runs-root> <stack> <overview.png> <out.json>

The subject mask comes from a RESIZED overview of the owner's render of the
stack (orientation-level: block means of luminance above a threshold on a
plane-tile grid; the render's cover crop is ignored, which moves the mask by
at most a few per cent of the frame). For every plane and every subject tile
centre the script evaluates each arm's rebased placement against the free
arm's (both written by `strehl align`) and reports the displacement
difference in plane px. Nothing is re-solved.
"""

from __future__ import annotations

import cmath
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TILE = 128  # plane px, the engine's alignment tile size
# Overview background reads 1/255 (0.0039); the dark membrane 0.01 and up.
THRESHOLD = 0.006


def placements(rep):
    out = {}
    for p in rep["placements"]:
        if p["placed"]:
            a = cmath.rect(1.0 + p["scale_ppm"] * 1e-6, p["rotation_mrad"] * 1e-3)
            out[p["frame"]] = (a, complex(p["tx_px"], p["ty_px"]))
    return out


def main():
    root, stack, overview, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
    reps = {a.name: json.loads((a / "edges.json").read_text("utf-8")) for a in (root / stack).iterdir()
            if (a / "edges.json").is_file()}
    w, h = reps["free"]["plane"]
    img = np.asarray(Image.open(overview).convert("L"), dtype=np.float64) / 255.0
    sy, sx = img.shape[0] / h, img.shape[1] / w
    centres, background = [], []
    for ty in range(h // TILE):
        for tx in range(w // TILE):
            y0, y1 = int(ty * TILE * sy), int((ty + 1) * TILE * sy)
            x0, x1 = int(tx * TILE * sx), int((tx + 1) * TILE * sx)
            m = img[y0:y1, x0:x1].mean()
            c = complex((tx + 0.5) * TILE - w / 2, (ty + 0.5) * TILE - h / 2)
            (centres if m > THRESHOLD else background).append(c)
    free = placements(reps["free"])
    result = {
        "overview": str(overview),
        "tile_px": TILE,
        "threshold": THRESHOLD,
        "subject_tiles": len(centres),
        "background_tiles": len(background),
        "max_subject_radius_px": max(abs(c) for c in centres),
        "corner_radius_px": reps["free"]["corner_radius_px"],
        "arms": {},
    }
    for arm, rep in sorted(reps.items()):
        if arm == "free":
            continue
        pa = placements(rep)
        per_plane_max, all_d = [], []
        for k in sorted(set(pa) & set(free)):
            (aa, ba), (af, bf) = pa[k], free[k]
            d = [abs((aa - af) * z + (ba - bf)) for z in centres]
            per_plane_max.append((max(d), k))
            all_d.extend(d)
        all_d.sort()
        worst = max(per_plane_max)
        result["arms"][arm] = {
            "median_px": all_d[len(all_d) // 2],
            "p90_px": all_d[int(0.9 * len(all_d))],
            "max_px": worst[0],
            "max_at_plane": worst[1],
            "planes_with_a_subject_tile_over_1px": sum(m > 1.0 for m, _ in per_plane_max),
            "planes": len(per_plane_max),
        }
    out.write_text(json.dumps(result, indent=1) + "\n", "utf-8")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
