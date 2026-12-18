"""Build an aligned focal volume at plane px (one px per Bayer quad) from a capture's member-1 frames.

usage: python volume.py <capture> <render dir with result.depth.json> <warpmap> <out .f16> [step] [x0,y0,w,h]

The frame list is the render's own (result.depth.json `frames`, index order = the warp map's index).
Each frame: restored ARW -> active CFA, black subtracted -> (R, mean G, B) per quad -> pulled onto
the reference frame's grid through the engine's placement (bicubic, cv2.remap) -> float16 memmap of
shape (frames, h, w, 3). A sidecar <out>.json records the shape, frames and focus positions.
"""
import json
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402


def main():
    cap, rdir, wpath, out = sys.argv[1:5]
    step = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    crop = [int(v) for v in sys.argv[6].split(",")] if len(sys.argv) > 6 else None
    meta = json.load(open(os.path.join(rdir, "result.depth.json")))
    frames = meta["frames"]
    warps, (w, h) = dc.read_warpmap(wpath)
    assert len(warps) == len(frames), (len(warps), len(frames))
    idx = list(range(0, len(frames), step))
    x0, y0, cw, ch = crop if crop else (0, 0, w, h)
    vol = np.lib.format.open_memmap(out, mode="w+", dtype=np.float16, shape=(len(idx), ch, cw, 3))
    t0 = time.time()
    for j, k in enumerate(idx):
        arw = dc.restore(os.path.join(cap, frames[k]))
        cfa, pat = dc.read_cfa(arw)
        os.remove(arw)
        rgb = dc.quad_rgb(cfa, pat)
        del cfa
        assert rgb.shape[:2] == (h, w), rgb.shape
        a, b = warps[k]
        mx, my = dc.pull_maps(a, b, w, h, x0, y0, cw, ch)
        for c in range(3):
            vol[j, :, :, c] = cv2.remap(rgb[..., c], mx, my, cv2.INTER_CUBIC,
                                        borderMode=cv2.BORDER_REPLICATE).astype(np.float16)
        print(f"{j + 1}/{len(idx)} frame {frames[k]} {time.time() - t0:.0f} s", flush=True)
    vol.flush()
    json.dump(dict(shape=list(vol.shape), frames=[frames[k] for k in idx], index=idx,
                   capture=cap, warpmap=wpath, plane=[w, h], pattern=pat, crop=[x0, y0, cw, ch]),
              open(out + ".json", "w"), indent=1)


if __name__ == "__main__":
    main()
