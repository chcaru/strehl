"""Q5/Q3: split the site's HDR-size loss into its resize and its encode, and
sweep the encoder (libaom through ffmpeg, as the site's step runs it).

    python hdr_decompose.py <full-renditions-dir> <site-dir> <out-dir> <size-name> <long-edge>

Arms, all at the site derivative's exact size, all against the linear-light
Mitchell reference of hdr.f32 (see site_compare.py), all decoded with libavif:
  site            the site's file (ffmpeg lanczos on decoded PQ YUV, crf 25, cpu-used 8)
  pq-resize-only  Python Lanczos 3 on PQ-coded RGB, no encode (the resize's share)
  lin-crfN-cpuM   linear Mitchell frame, PQ-coded to 16-bit PNG, then ffmpeg libaom
                  yuv444p10le crf N cpu-used M with the site's tags (the encode's share)
Writes `<size>-views/` PNGs (view203) of the reference and the site file for crops.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import imagecodecs
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from qhx import avif_decode, hdr_to_sdr_view, pq_decode, pq_encode, read_f32, resize  # noqa: E402
from site_compare import CROPS, crop_box, scores  # noqa: E402

W, H = 9504, 6336


def encode(pq_rgb, path, crf, cpu):
    png = path.with_suffix(".png")
    a = np.round(np.clip(pq_rgb, 0, 1) * 65535).astype(np.uint16)
    png.write_bytes(imagecodecs.png_encode(np.ascontiguousarray(a)))
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(png), "-frames:v", "1",
         "-c:v", "libaom-av1", "-still-picture", "1", "-cpu-used", str(cpu), "-crf", str(crf), "-b:v", "0",
         "-row-mt", "1", "-pix_fmt", "yuv444p10le", "-color_primaries", "bt2020", "-color_trc", "smpte2084",
         "-colorspace", "bt2020nc", "-color_range", "pc", str(path)],
        check=True,
    )
    png.unlink()
    return path.stat().st_size


def main():
    full, site, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    name = sys.argv[4]
    out.mkdir(parents=True, exist_ok=True)
    sitefile = site / f"hdr-{name}.avif"
    dec_site = pq_decode(avif_decode(sitefile).astype(np.float64) / 1023.0)
    h, w = dec_site.shape[:2]
    hdr = np.asarray(read_f32(full / "hdr.f32", W, H)).astype(np.float32)
    ref = resize(hdr, (w, h), "mitchell")
    pq_full = pq_encode(hdr).astype(np.float32)
    del hdr
    pq_lanczos = resize(pq_full, (w, h), "lanczos3")
    del pq_full
    arms = {"site": (dec_site, sitefile.stat().st_size), "pq-resize-only": (pq_decode(pq_lanczos), None)}
    ref_pq = pq_encode(ref)
    for crf, cpu in ((25, 8), (18, 8), (12, 8), (25, 4), (18, 4), (12, 4), (6, 4)):
        p = out / f"{name}-lin-crf{crf}-cpu{cpu}.avif"
        size = encode(ref_pq, p, crf, cpu)
        arms[f"lin-crf{crf}-cpu{cpu}"] = (pq_decode(avif_decode(p).astype(np.float64) / 1023.0), size)
        p.unlink()
    rv = hdr_to_sdr_view(ref)
    table = {}
    for arm, (img, size) in arms.items():
        dv = hdr_to_sdr_view(img)
        row = {"bytes": size, "whole": scores(rv, dv, out, f"{name}-{arm}")}
        if name == "large":
            for c in CROPS:
                x0, y0, s = crop_box(c, w, h)
                sl = np.s_[y0:y0 + s, x0:x0 + s]
                row[c] = scores(rv[sl], dv[sl], out, f"{name}-{arm}-{c}")
        # Fine bright detail: mean light of the reference's brightest 1 % of
        # pixels (nits, max channel), and the arm's on the same pixels.
        mr = ref.max(axis=2)
        m = mr > np.percentile(mr, 99)
        row["top1pct_light_ratio"] = round(float(img.max(axis=2)[m].mean() / mr[m].mean()), 3)
        table[arm] = row
        print(name, arm, json.dumps(row), flush=True)
    views = out / f"{name}-views"
    views.mkdir(exist_ok=True)
    np.save(views / "ref-nits.npy", ref.astype(np.float32))
    (out / f"hdr-decompose-{name}.json").write_text(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
