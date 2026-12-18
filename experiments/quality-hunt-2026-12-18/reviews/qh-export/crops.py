"""Matched native crops for the qh-export review. Research only.

    python crops.py <tag> <arrays-dir> <out-dir> <arms,comma-separated> <name:x:y:size>... [--disp W]
            [--white N] [--single]

Arrays are the float nits saved by hdr_review.py (<tag>-<arm>.npy, Rec.2020). Every tile uses one display
transform: view<white> (Rec.2020 nits to BT.709, <white> nits = 1, clipped, sRGB-coded, 8-bit). Tiles sit
6 px apart on mid grey, left to right in the order of the arms. With --disp W, each full image (reference
and arms alike) is first reduced to width W in linear light (Lanczos 3), the crop origin is scaled to it,
and the size is used as given: what a screen of that width shows, with no browser step modelled.
With --single, each tile is also written as its own PNG (for the owner's pairs).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from rv import png8, resize, view  # noqa: E402


def main():
    tag, src, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    arms = sys.argv[4].split(",")
    specs = [a for a in sys.argv[5:] if a.count(":") == 3]
    disp = int(sys.argv[sys.argv.index("--disp") + 1]) if "--disp" in sys.argv else None
    white = float(sys.argv[sys.argv.index("--white") + 1]) if "--white" in sys.argv else 203.0
    single = "--single" in sys.argv
    out.mkdir(parents=True, exist_ok=True)
    imgs = {}
    for a in arms:
        im = np.load(src / f"{tag}-{a}.npy", mmap_mode="r")
        if disp:
            h, w = im.shape[:2]
            im = np.maximum(resize(np.asarray(im), (disp, round(h * disp / w)), "lanczos3"), 0)
        imgs[a] = im
    full_w = np.load(src / f"{tag}-{arms[0]}.npy", mmap_mode="r").shape[1]
    for spec in specs:
        name, x, y, s = spec.split(":")
        x, y, s = int(x), int(y), int(s)
        if disp:
            k = disp / full_w
            x, y = round(x * k), round(y * k)
        tiles = [view(np.asarray(imgs[a][y:y + s, x:x + s]), white) for a in arms]
        gap = np.full((s, 6, 3), 0.5)
        panel = np.concatenate(sum(([t, gap] for t in tiles), [])[:-1], axis=1)
        suffix = f"-disp{disp}" if disp else ""
        png8(out / f"{tag}-{name}{suffix}.png", panel)
        cap = (f"{tag} {name}: left to right {', '.join(arms)}; origin ({x}, {y}) size {s} px in the "
               f"{'%d px wide linear-light reduction' % disp if disp else '3200 px site size'}; "
               f"transform view{int(white)} (Rec.2020 nits to BT.709, {int(white)} nits = white, clipped, "
               "sRGB, 8-bit), 1x, no resampling of the tile")
        (out / f"{tag}-{name}{suffix}.txt").write_text(cap + "\n")
        if single:
            for a, t in zip(arms, tiles):
                png8(out / f"{tag}-{name}{suffix}-{a}.png", t)
        print(cap)


if __name__ == "__main__":
    main()
