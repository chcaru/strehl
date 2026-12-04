"""Where rebuilding refused highlight groups changes a render, and what it does there.

  python companion-crops.py REF_MASTER NEW_MASTER OUT_DIR [N]

Both linear masters (RGB float). The N 256-px tiles (non-overlapping, 64 px from the edge)
with the largest summed |difference| in luminance; per tile: the share of the whole
difference it holds, its brightness, and in each arm the luminance high-pass (Laplacian)
energy and the chroma high-pass energy, the latter where the two arms agree in luminance
within 2 % (so a colour change is not read as luminance). A panel per tile, reference left,
new right, one display transform per tile (asinh, scaled by the reference tile's p99.5).
Writes tiles.json and the PNGs into OUT_DIR.
"""
import json
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

TILE = 256


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def lap(x):
    return (4 * x[1:-1, 1:-1] - x[:-2, 1:-1] - x[2:, 1:-1] - x[1:-1, :-2] - x[1:-1, 2:])


def main(ref_path, new_path, out, n):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ref = tifffile.imread(ref_path).astype(np.float32)
    new = tifffile.imread(new_path).astype(np.float32)
    assert ref.shape == new.shape, (ref.shape, new.shape)
    d = np.abs(lum(new) - lum(ref))
    h, w = d.shape
    total = float(d.sum())
    ty, tx = (h - 128) // TILE, (w - 128) // TILE
    sums = d[64:64 + ty * TILE, 64:64 + tx * TILE].reshape(ty, TILE, tx, TILE).sum(axis=(1, 3))
    order = np.argsort(sums, axis=None)[::-1][:n]
    rows = []
    for k, idx in enumerate(order):
        j, i = divmod(int(idx), tx)
        y0, x0 = 64 + j * TILE, 64 + i * TILE
        a, b = ref[y0:y0 + TILE, x0:x0 + TILE], new[y0:y0 + TILE, x0:x0 + TILE]
        la, lb = lum(a), lum(b)
        same = np.abs(lb - la) <= 0.02 * np.maximum(la, 1e-6)
        chroma = lambda t: [lap(t[..., c] - lum(t)) for c in (0, 2)]
        ca, cb = chroma(a), chroma(b)
        m = same[1:-1, 1:-1]
        row = dict(tile=k, x=x0, y=y0, share=float(sums.flat[idx] / total),
                   lum_p50=float(np.median(la)), lum_p995=float(np.percentile(la, 99.5)),
                   lap_ref=float(np.mean(lap(la) ** 2)), lap_new=float(np.mean(lap(lb) ** 2)),
                   chroma_ref=float(np.mean([np.mean(c[m] ** 2) for c in ca])) if m.any() else None,
                   chroma_new=float(np.mean([np.mean(c[m] ** 2) for c in cb])) if m.any() else None,
                   agree_share=float(m.mean()))
        s = max(row['lum_p995'], 1e-6)
        show = lambda t: (np.clip(np.arcsinh(4 * np.clip(t, 0, None) / s) / np.arcsinh(4.0), 0, 1) * 255).astype(np.uint8)
        panel = np.concatenate([show(a), np.full((TILE, 6, 3), 64, np.uint8), show(b)], axis=1)
        name = f'tile-{k:02d}-x{x0}-y{y0}.png'
        Image.fromarray(panel).save(out / name)
        row['png'] = name
        rows.append(row)
        print(json.dumps(row))
    (out / 'tiles.json').write_text(json.dumps(dict(total_abs_diff=total, tiles=rows), indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 8)
