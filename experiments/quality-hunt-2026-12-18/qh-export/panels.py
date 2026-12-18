"""Side-by-side crop panels with one fixed display transform.

    python panels.py <out.png> <transform> <x0> <y0> <size> <zoom> <label>=<image-spec> ...

image-spec: `<path>.f32:<w>x<h>:<sdr|hdr>` (renditions), `<path>.avif` (libavif
decode; 8-bit = sRGB SDR, 10-bit = PQ Rec.2020), `<path>.png` (sRGB).
transform: `view203` (HDR nits to BT.709, 203 nits = white, clip; SDR as is),
`lift4` (the same, then +4 stops, for dark gradients), `view1000` (HDR: 1000
nits = white, to see highlights). Each crop is `size` px square from (x0, y0)
in that image's own pixels, enlarged `zoom` times by pixel repetition.
A 2 px grey rule separates the crops; labels are written to <out>.txt.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from qhx import avif_decode, hdr_to_sdr_view, lifted, pq_decode, read_f32, srgb_decode, srgb_encode  # noqa: E402


def load(spec):
    if ".npy:" in spec:
        path, kind = spec.rsplit(":", 1)
        return kind, np.load(path, mmap_mode="r")
    if ".f32:" in spec:
        # Windows drive letters: rebuild the path.
        parts = spec.split(":")
        kind = parts[-1]
        dims = parts[-2]
        path = ":".join(parts[:-2])
        w, h = (int(v) for v in dims.split("x"))
        return kind, read_f32(path, w, h)
    if spec.endswith(".avif"):
        a = avif_decode(spec)
        if a.dtype == np.uint16:
            return "hdr", pq_decode(a.astype(np.float64) / 1023.0)
        return "sdr", a.astype(np.float64) / 255.0
    a = np.asarray(Image.open(spec).convert("RGB"), dtype=np.float64) / 255.0
    return "sdr", a


def view(kind, crop, transform):
    if kind == "hdr":
        white = 1000.0 if transform == "view1000" else 203.0
        v = hdr_to_sdr_view(crop, white)
    else:
        v = np.clip(np.asarray(crop, dtype=np.float64), 0, 1)
    if transform == "lift4":
        v = lifted(v, 4.0)
    return v


def main():
    out, transform = Path(sys.argv[1]), sys.argv[2]
    x0, y0, size, zoom = (int(v) for v in sys.argv[3:7])
    tiles, labels = [], []
    for arg in sys.argv[7:]:
        label, spec = arg.split("=", 1)
        kind, img = load(spec)
        crop = np.asarray(img[y0:y0 + size, x0:x0 + size], dtype=np.float64)
        v = view(kind, crop, transform)
        t = np.repeat(np.repeat(v, zoom, axis=0), zoom, axis=1)
        tiles.append(t)
        tiles.append(np.full((t.shape[0], 2, 3), 0.5))
        labels.append(label)
    panel = np.concatenate(tiles[:-1], axis=1)
    Image.fromarray(np.round(panel * 255).astype(np.uint8)).save(out)
    out.with_suffix(".txt").write_text(
        f"left to right: {', '.join(labels)}\norigin ({x0}, {y0}), size {size} px, zoom {zoom}x by pixel "
        f"repetition, transform {transform}\n"
    )


if __name__ == "__main__":
    main()
