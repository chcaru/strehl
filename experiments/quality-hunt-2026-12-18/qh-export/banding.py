"""Q2: codes on the synthetic chart's dark ramps, in every delivered file.

    python banding.py <synth-dir> <out-json>

The chart's ramp (source x 600..9000, y 4700..5300) rises from 0 to 0.02
scene-linear; the Gaussian falloff (sigma 500 px, peak 0.06) sits at
(5000, 5750). For each file, decoded with libavif (or Pillow for JPEG), the
green channel's codes along the ramp's central rows are read in the ramp's
darkest third: the number of distinct codes, the median tread (run of one
code along a row, px), the share of pixels in treads of 8 px or wider, the
row-to-row spread of codes at one x (0 = no dither or noise), and the step in
light between the two most common neighbouring codes (ratio, SDR codes via
sRGB, PQ codes via ST 2084). A tread is visible as a band when it is wide and
its step in light is large; the ramp has no noise, so it is the hard case.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from qhx import avif_decode, pq_decode, srgb_decode  # noqa: E402

SW, SH = 9504, 6336


def load(p: Path):
    if p.suffix == ".avif":
        a = avif_decode(p)
        return a, (1023 if a.dtype == np.uint16 else 255), a.dtype == np.uint16
    a = np.asarray(Image.open(p).convert("RGB"))
    return a, 255, False


def analyse(p: Path, pq_hint: bool | None = None):
    a, top, ten = load(p)
    h, w = a.shape[:2]
    rx, ry = SW / w, SH / h
    x0, x1 = int(600 / rx) + 2, int((600 + 8400 / 3) / rx)
    ys = range(int(4900 / ry), int(5100 / ry))
    g = a[list(ys), x0:x1, 1].astype(int)
    runs = []
    for row in g:
        start = 0
        for i in range(1, len(row) + 1):
            if i == len(row) or row[i] != row[start]:
                runs.append(i - start)
                start = i
    runs = np.array(runs)
    long_share = runs[runs >= 8].sum() / runs.sum()
    codes, counts = np.unique(g, return_counts=True)
    is_pq = ten and pq_hint
    # Step in light between neighbouring codes, at the most common code > 0.
    nz = codes[codes > 0]
    step = None
    if len(nz):
        c = int(nz[np.argmax(counts[codes > 0])])
        dec = (lambda v: pq_decode(v / top)) if is_pq else (lambda v: srgb_decode(v / top))
        step = float(dec(c + 1) / max(dec(c), 1e-12))
    return {
        "size": [w, h],
        "bits": 10 if ten else 8,
        "distinct_codes": int(len(codes)),
        "code_range": [int(codes.min()), int(codes.max())],
        "median_tread_px": float(np.median(runs)),
        "share_in_treads_8px_plus": round(float(long_share), 3),
        "row_spread_codes": round(float(g.std(axis=0).mean()), 3),
        "light_step_at_common_code": None if step is None else round(step, 3),
    }


def main():
    d = Path(sys.argv[1])
    files = {
        "strehl-sdr-avif-full": (d / "full/sdr.avif", False),
        "strehl-jpeg-full": (d / "full/sdr.jpg", False),
        "strehl-hdr-avif-full": (d / "full/hdr.avif", True),
        "strehl-web-hdr-2546": (d / "web/web.avif", True),
    }
    for kind in ("main", "branch"):
        for s in ("large", "medium", "thumb"):
            files[f"site-{kind}-{s}"] = (d / f"site/{kind}-{s}.avif", False)
    for s in ("large", "medium", "thumb"):
        files[f"site-hdr-{s}"] = (d / f"site/hdr-{s}.avif", True)
    table = {k: analyse(p, pq) for k, (p, pq) in files.items() if p.exists()}
    Path(sys.argv[2]).write_text(json.dumps(table, indent=1))
    for k, v in table.items():
        print(f"{k:24s} {json.dumps(v)}")


if __name__ == "__main__":
    main()
