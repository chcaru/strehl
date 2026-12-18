"""Orientation views (resized): finished picture | depth page | log contrast page, per render.

usage: python overview.py <out dir> tag [tag ...]
The picture is the render's own result.tiff (16-bit, display-encoded) shown /257, box-reduced.
Depth: turbo colour map over the stack's frames (near = low index); contrast: log10, 0..log10(50).
"""
import os
import sys

import cv2
import numpy as np
import tifffile

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402


def small_result(tag, width=594):
    img = tifffile.imread(os.path.join(dc.ATLAS, tag, "result.tiff"))
    h, w = img.shape[:2]
    out = cv2.resize(img.astype(np.float32) / 257.0, (width, int(round(h * width / w))),
                     interpolation=cv2.INTER_AREA)
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    od = sys.argv[1]
    os.makedirs(od, exist_ok=True)
    for tag in sys.argv[2:]:
        d, c, m = dc.depth_map(os.path.join(dc.ATLAS, tag))
        n = len(m["frames"])
        pic = small_result(tag, d.shape[1])
        dd = (np.clip(d / max(n - 1, 1), 0, 1) * 255).astype(np.uint8)
        dcol = cv2.applyColorMap(dd, cv2.COLORMAP_TURBO)[..., ::-1]
        dcol[c == 0] = (dcol[c == 0] * 0.35).astype(np.uint8)
        lc = np.log10(np.maximum(c, 1e-3))
        lc = (np.clip(lc / np.log10(50), 0, 1) * 255).astype(np.uint8)
        lc = np.repeat(lc[..., None], 3, 2)
        panel = np.concatenate([pic[: d.shape[0]], dcol, lc], 1)
        cv2.imwrite(os.path.join(od, f"{tag}-overview-resized.png"), panel[..., ::-1])


if __name__ == "__main__":
    main()
