"""Which parts of the subject the stack did not cover: subject cells with no interior focus peak.

usage: python coverage.py <out dir> tag [tag ...]

Subject: cells of the render's result.tiff (8 plane px = 16 master px) whose mean luminance is over
2 % of the picture's 99.9th percentile (a level, so dark subject parts can be missed: ARGUED).
Uncovered: subject cells whose depth page contrast is 0 (the engine found no interior peak and filled
the cell from neighbours: the cell was never in focus inside the stack, or it carries no texture).
A second reading separates the two: uncovered cells whose stream map (if given as tag=stream.npz)
holds a peak in the first or last two frames (in focus at or beyond an end of the stack).
Writes an orientation overlay (resized): the picture with uncovered subject cells tinted magenta.
"""
import os
import sys

import cv2
import numpy as np
import tifffile

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402


def main():
    od = sys.argv[1]
    os.makedirs(od, exist_ok=True)
    for spec in sys.argv[2:]:
        tag = spec.split("=")[0]
        d, c, m = dc.depth_map(os.path.join(dc.ATLAS, tag))
        ch, cw = c.shape
        res = tifffile.imread(os.path.join(dc.ATLAS, tag, "result.tiff")).astype(np.float32)
        y = res[: ch * 16, : cw * 16].mean(2).reshape(ch, 16, cw, 16).mean((1, 3))
        sub = y > 0.02 * np.percentile(res.mean(2), 99.9)
        unc = sub & (c == 0)
        line = f"{tag}: frames {len(m['frames'])}; subject cells {sub.mean() * 100:.1f} % of the frame; " \
               f"uncovered {unc.sum() / max(sub.sum(), 1) * 100:.1f} % of them"
        if "=" in spec:
            f = np.load(spec.split("=")[1])
            K = int(f["K"]) if "K" in f else len(m["frames"])
            dep = f["depth"]
            h2, w2 = dep.shape
            endp = ((dep < 2) | (dep > K - 3)).astype(np.float32)
            endc = endp[: ch * 8, : cw * 8].reshape(ch, 8, cw, 8).mean((1, 3)) > 0.5
            line += f"; of the uncovered, peaking at an end of the stack {np.mean(endc[unc]) * 100:.1f} %"
        print(line)
        small = cv2.resize((res / 257).clip(0, 255).astype(np.uint8), (cw, ch), interpolation=cv2.INTER_AREA)
        small[unc] = (0.5 * small[unc] + 0.5 * np.array([255, 0, 255])).astype(np.uint8)
        cv2.imwrite(os.path.join(od, f"{tag}-uncovered-resized.png"), small[..., ::-1])


if __name__ == "__main__":
    main()
