"""Sidecars with 0, 8 and 50 ground spots for the frame-time runs (lane spot-tool).

8: the first 8 of the 17 cleared through the desktop. 50: the 17, plus 33 copies of them moved onto bare
ground (every pixel of the copy's box black in the export without spots). The copies exist for timing only.
"""
import copy
import json

import numpy as np
import tifffile

base = json.load(open("sidecar-a-17.json", encoding="utf-8"))
spots = base["ground_spots"]
image = tifffile.imread("keep/export.tiff")
shown = image[..., :3].max(axis=2) >= 129
eight = copy.deepcopy(base)
eight["ground_spots"] = spots[:8]
json.dump(eight, open("sidecar-a-8.json", "w", encoding="utf-8"), indent=2)
fifty = copy.deepcopy(base)
extra = []
y = 200
x = 200
i = 0
while len(extra) < 33:
    s = copy.deepcopy(spots[i % len(spots)])
    xs = [s["origin"][0] + r[2] for r in s["lit"] + s["edge"]]
    ys = [s["origin"][1] + r[0] for r in s["lit"] + s["edge"]]
    w, h = max(xs) - s["origin"][0] + 1, max(ys) - s["origin"][1] + 1
    if not shown[y:y + h + 40, x:x + w + 40].any():
        s["origin"] = [x + 20, y + 20]
        extra.append(s)
        i += 1
    x += 240
    if x > 9000:
        x = 200
        y += 240
fifty["ground_spots"] = spots + extra
json.dump(fifty, open("sidecar-a-50.json", "w", encoding="utf-8"), indent=2)
print(len(eight["ground_spots"]), len(fifty["ground_spots"]), "last row y", y)
