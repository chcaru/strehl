"""Where the exports changed, and the cleared dots in each format (lane spot-tool).

usage: python -I check-after.py BEFORE_DIR AFTER_DIR SIDECAR.json

Full TIFF: every changed pixel must lie within the key's reach (17 px at 9504) of some spot's mask; every
lit pixel must be 0 after. Then per spot, the brightest 8-bit code in its lit box before and after, in the
full TIFF, PNG, JPEG, the reduced TIFF (box scaled) and both AVIFs when Pillow decodes them.
"""
import json
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage


def code8(path):
    path = str(path)
    if path.endswith(".tiff"):
        image = tifffile.imread(path)
        if image.ndim == 3 and image.shape[0] in (3, 4) and image.shape[-1] not in (3, 4):
            image = np.moveaxis(image, 0, -1)
        return ((image[..., :3].astype(np.uint32) + 128) // 257).astype(np.uint8)
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def main():
    before_dir, after_dir = Path(sys.argv[1]), Path(sys.argv[2])
    spots = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))["ground_spots"]
    b = code8(before_dir / "export.tiff")
    a = code8(after_dir / "export.tiff")
    h, w = b.shape[:2]
    lit = np.zeros((h, w), bool)
    mask = np.zeros((h, w), bool)
    boxes = []
    for s in spots:
        ox, oy = s["origin"]
        for row, first, end in s["lit"]:
            lit[oy + row, ox + first:ox + end] = True
        for row, first, end in s["lit"] + s.get("edge", []):
            mask[oy + row, ox + first:ox + end] = True
        ys = [oy + r[0] for r in s["lit"]]
        xs0 = [ox + r[1] for r in s["lit"]]
        xs1 = [ox + r[2] for r in s["lit"]]
        boxes.append((min(xs0), min(ys), max(xs1), max(ys) + 1))
    near = ndimage.binary_dilation(mask, iterations=17)
    changed = (a != b).any(axis=2)
    print(f"full TIFF: changed {int(changed.sum())} px; outside the masks' reach {int((changed & ~near).sum())}; "
          f"lit pixels non-zero after {int((a[lit] != 0).any(axis=1).sum())} of {int(lit.sum())}")
    formats = ["export.tiff", "export.png", "export.jpg", "export-reduced.tiff", "export-sdr.avif",
               "export-hdr.avif"]
    rows = {}
    for name in formats:
        try:
            pb, pa = code8(before_dir / name), code8(after_dir / name)
        except Exception as error:  # noqa: BLE001 - report a format Pillow cannot read
            print(name, "not decoded:", error)
            continue
        sy, sx = pb.shape[0] / h, pb.shape[1] / w
        vals = []
        for x0, y0, x1, y1 in boxes:
            X0, Y0 = int(x0 * sx), int(y0 * sy)
            X1, Y1 = max(int(np.ceil(x1 * sx)), X0 + 1), max(int(np.ceil(y1 * sy)), Y0 + 1)
            vals.append((int(pb[Y0:Y1, X0:X1].max()), int(pa[Y0:Y1, X0:X1].max())))
        rows[name] = vals
        print(f"{name:20s} {pb.shape[1]}x{pb.shape[0]} brightest code in each dot's box, before -> after:",
              " ".join(f"{p}->{q}" for p, q in vals))


if __name__ == "__main__":
    main()
