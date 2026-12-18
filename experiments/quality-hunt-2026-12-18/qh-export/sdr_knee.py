"""Q3: the knee of the site's SDR AVIF on a real picture.

    python sdr_knee.py <ref.npy> <out-dir>

<ref.npy> is the float SDR reference (sRGB-coded, Strehl's SDR rendition resized
in linear light with Mitchell to 3200 px). Arms:
  pil-qN     8-bit, the site's encoder call (Pillow AVIF, aom, 4:4:4, speed 4),
             from the reference rounded to 8 bits (no dither)
  pil-dith-qN  the same from the reference with the triangular dither of
             strehl-edit's dither.rs before the 8-bit rounding
  aom10-crfN 10-bit 4:4:4 from the 16-bit reference, ffmpeg libaom cpu-used 4,
             tagged BT.709 / sRGB / BT.709 matrix / full range
All decoded with libavif and scored against the 16-bit reference: whole frame
and the four crops of site_compare.py.
"""
from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import imagecodecs
import numpy as np
import pillow_avif  # noqa: F401
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from qhx import avif_decode  # noqa: E402
from site_compare import CROPS, crop_box, scores  # noqa: E402


def tpdf(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.uint32)
    hsh = (x * np.uint32(0x9E3779B1)) ^ (y * np.uint32(0x85EBCA77)) ^ np.uint32(0x2545F491)
    hsh ^= hsh >> 16
    hsh = hsh * np.uint32(0x7FEB352D)
    hsh ^= hsh >> 15
    hsh = hsh * np.uint32(0x846CA68B)
    hsh ^= hsh >> 16
    a = (hsh & 0xFFFF).astype(np.float64)
    b = (hsh >> 16).astype(np.float64)
    return (a + b + 1.0) / 65536.0 - 1.0


def main():
    ref = np.load(sys.argv[1]).astype(np.float64)
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    h, w = ref.shape[:2]
    s = np.clip(ref, 0, 1) * 255
    plain8 = np.floor(s + 0.5).astype(np.uint8)
    amp = np.clip(np.minimum(s - 0.5, 254.5 - s), 0, 1)
    dith8 = np.clip(np.floor(s + 0.5 + amp * tpdf(h, w)[..., None]), 0, 255).astype(np.uint8)
    arms = {}
    for tag, src in (("pil", plain8), ("pil-dith", dith8)):
        for q in (72, 80, 84, 90, 95, 100):
            if tag == "pil-dith" and q not in (84, 95):
                continue
            buf = io.BytesIO()
            Image.fromarray(src, "RGB").save(buf, format="AVIF", quality=q, subsampling="4:4:4", speed=4)
            p = out / f"{tag}-q{q}.avif"
            p.write_bytes(buf.getvalue())
            arms[f"{tag}-q{q}"] = p
    png = out / "ref16.png"
    png.write_bytes(imagecodecs.png_encode(np.round(np.clip(ref, 0, 1) * 65535).astype(np.uint16)))
    for crf in (20, 12, 6):
        p = out / f"aom10-crf{crf}.avif"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(png), "-frames:v", "1",
             "-c:v", "libaom-av1", "-still-picture", "1", "-cpu-used", "4", "-crf", str(crf), "-b:v", "0",
             "-row-mt", "1", "-pix_fmt", "yuv444p10le", "-color_primaries", "bt709", "-color_trc",
             "iec61966-2-1", "-colorspace", "bt709", "-color_range", "pc", str(p)],
            check=True,
        )
        arms[f"aom10-crf{crf}"] = p
    png.unlink()
    table = {}
    for name, p in arms.items():
        a = avif_decode(p)
        dec = a.astype(np.float64) / (1023.0 if a.dtype == np.uint16 else 255.0)
        row = {"bytes": p.stat().st_size, "whole": scores(ref, dec, out, name)}
        for c in ("scales-green", "hairs-body", "falloff-dark"):
            x0, y0, sz = crop_box(c, w, h)
            sl = np.s_[y0:y0 + sz, x0:x0 + sz]
            row[c] = scores(ref[sl], dec[sl], out, f"{name}-{c}")
        table[name] = row
        print(name, json.dumps(row), flush=True)
        if name not in ("pil-q84", "pil-q95", "pil-dith-q84", "aom10-crf12"):
            p.unlink()
    (out / "sdr-knee.json").write_text(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
