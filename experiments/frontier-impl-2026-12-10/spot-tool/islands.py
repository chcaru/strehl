"""Visible islands on an export (lane spot-tool): candidate dust dots to click.

usage: python -I islands.py EXPORT.tiff OUT.json

An island is an 8-connected set of pixels that shows on an 8-bit display (some channel at code 1 or more,
the 16-bit code reduced as the JPEG path does); the largest is the subject. Every other island no larger
than 80 px each way, with its brightest code, size, bounding box and brightest pixel (normalized), nearest
first to the subject's bounding box. Writes OUT.json (list) and prints a table.
"""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage


def main():
    image = tifffile.imread(sys.argv[1])
    if image.ndim == 3 and image.shape[0] in (3, 4) and image.shape[-1] not in (3, 4):
        image = np.moveaxis(image, 0, -1)
    rgb = image[..., :3].astype(np.uint32)
    code8 = ((rgb + 128) // 257).astype(np.uint8)
    peak = code8.max(axis=2)
    shown = peak >= 1
    labels, count = ndimage.label(shown, structure=np.ones((3, 3), bool))
    sizes = ndimage.sum_labels(shown, labels, index=np.arange(1, count + 1))
    subject = int(np.argmax(sizes)) + 1
    boxes = ndimage.find_objects(labels)
    h, w = peak.shape
    sb = boxes[subject - 1]
    found = []
    for index, box in enumerate(boxes, start=1):
        if index == subject or box is None:
            continue
        bh, bw = box[0].stop - box[0].start, box[1].stop - box[1].start
        if bh > 80 or bw > 80:
            continue
        window = np.where(labels[box] == index, peak[box], 0)
        y, x = np.unravel_index(np.argmax(window), window.shape)
        y, x = y + box[0].start, x + box[1].start
        dy = max(sb[0].start - y, 0, y - sb[0].stop)
        dx = max(sb[1].start - x, 0, x - sb[1].stop)
        found.append({"brightest": int(peak[y, x]), "pixels": int(sizes[index - 1]), "box": [bw, bh],
                      "at_px": [int(x), int(y)], "uv": [(x + 0.5) / w, (y + 0.5) / h],
                      "from_subject_box": int(max(dx, dy))})
    found.sort(key=lambda f: -f["brightest"])
    print(f"{w} x {h}; islands besides the subject: {len(found)} (subject {int(sizes[subject - 1])} px)")
    for f in found[:80]:
        print(f["brightest"], f["pixels"], f["box"], f["at_px"], f["from_subject_box"])
    with open(sys.argv[2], "w", encoding="utf-8") as out:
        json.dump(found, out, indent=1)


if __name__ == "__main__":
    main()
