"""Native-scale crops of what the focus evidence rescues: unkeyed | level L | hybrid L, the develop's own
transform above and linear x 16 below. Places are chosen automatically: the centres of the largest
groups of pixels over 0.5 nit that the level cut zeroes and the hybrid keeps.

usage: python armcrops.py <tag> <stream.npz> <unkeyed.tiff> <out dir> <L> <n crops> [size]
"""
import os
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(__file__))
from matte import lin, nits, enc, build  # noqa: E402
from mattearms import fill, up  # noqa: E402
from mattecrops import lift  # noqa: E402


def main():
    tag, spath, upath, od = sys.argv[1:5]
    L, ncrop = float(sys.argv[5]), int(sys.argv[6])
    S = int(sys.argv[7]) if len(sys.argv) > 7 else 256
    os.makedirs(od, exist_ok=True)
    con = np.load(spath)["con"]
    import dcommon as dc
    aff, _ = dc.page_to_stream_affine(os.path.join(dc.ATLAS, os.environ.get("RTAG", tag.split("-")[0])), con)
    con = dc.to_master(con, aff)          # onto the master's grid (see mattearms.py)
    h2, w2 = con.shape
    raw = tifffile.imread(upath)[:2 * h2, :2 * w2]
    un = lin(raw)
    n_un = nits(un)
    lev = n_un.reshape(h2, 2, w2, 2).mean((1, 3))
    lvl = up(fill(lev > L))
    hyb = up(fill(build(con, 20.0, 3) | (lev > L)))
    resc = (lvl < 0.5) & (hyb >= 0.5) & (n_un > 0.5)
    dens = cv2.boxFilter(resc.astype(np.float32), -1, (S, S), normalize=False)
    picks = []
    for _ in range(ncrop):
        y, x = np.unravel_index(np.argmax(dens), dens.shape)
        if dens[y, x] <= 0:
            break
        picks.append((max(0, x - S // 2), max(0, y - S // 2), int(dens[y, x])))
        dens[max(0, y - S):y + S, max(0, x - S):x + S] = 0
    for x, y, cnt in picks:
        tiles = [raw[y:y + S, x:x + S],
                 enc(un[y:y + S, x:x + S] * lvl[y:y + S, x:x + S, None]),
                 enc(un[y:y + S, x:x + S] * hyb[y:y + S, x:x + S, None])]
        top = np.concatenate([(t / 257).astype(np.uint8) for t in tiles], 1)
        bot = np.concatenate([lift(t) for t in tiles], 1)
        sep = np.full((4, top.shape[1], 3), 128, np.uint8)
        cv2.imwrite(os.path.join(od, f"{tag}-rescue-L{L:g}-x{x}-y{y}-{S}px.png"),
                    np.concatenate([top, sep, bot], 0)[..., ::-1])
        print(f"crop ({x}, {y}) {S} px: {cnt} rescued px over 0.5 nit")


if __name__ == "__main__":
    main()
