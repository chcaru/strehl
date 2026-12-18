"""Re-implementation, in scratch, of the site's derivative step (read-only study).

The site's own scripts are not run: their settings are copied here, from
tools/photos/build_photos.py (main and the local branch site/sdr-from-strehl-export)
and tools/photos/build_travel_assets.py in the monorepo, so that every output
goes to this lane's scratch folder and nothing touches the site's staging trees,
its manifest or any remote.

    python site_chain.py <hdr.avif> <out-dir> [--sdr <strehl-sdr.avif>]

Writes, for long edges 640 / 1600 / 3200:
  main-<size>.avif      main: ffmpeg zscale PQ->linear (npl=100), BT.2020->709,
                        tonemap=hable:desat=0, zscale t=bt709, scale lanczos to
                        3200 (8-bit rgb24), then Pillow LANCZOS to each size and
                        Pillow AVIF (aom) q 72/80/84, 4:4:4, speed 4
  main-frame3200.png    the 8-bit frame main encodes from (before the AVIF)
  branch-<size>.avif    branch: the Strehl SDR AVIF read by Pillow (8-bit),
                        linear BICUBIC per channel, rounded to 8-bit, same AVIF
  branch-pre-<size>.png the branch's 8-bit frame before the AVIF
  hdr-<size>.avif       HDR sizes: ffmpeg scale lanczos on the decoded PQ
                        YUV, libaom crf 25 cpu-used 8, yuv444p10le, BT.2020 PQ
"""
from __future__ import annotations

import io
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pillow_avif  # noqa: F401  (as the site imports it)
from PIL import Image

SIZES = [("thumb", 640, 72), ("medium", 1600, 80), ("large", 3200, 84)]
AVIF_SUBSAMPLING = "4:4:4"
AVIF_SPEED = 4
TONEMAP = "hable"


def encode_avif(im: Image.Image, long_edge: int, quality: int):
    w, h = im.size
    scale = long_edge / max(w, h)
    if scale < 1:
        size = (max(1, round(w * scale)), max(1, round(h * scale)))
        im = im.resize(size, Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="AVIF", quality=quality, subsampling=AVIF_SUBSAMPLING, speed=AVIF_SPEED)
    return buf.getvalue(), im


def main_frame(src: Path, long_edge: int) -> Image.Image:
    with Image.open(src) as probe:
        w, h = probe.size
    target = f"{min(long_edge, w)}:-2" if w >= h else f"-2:{min(long_edge, h)}"
    vf = (
        "zscale=tin=smpte2084:min=bt2020nc:pin=bt2020:t=linear:npl=100,"
        "format=gbrpf32le,zscale=p=bt709,"
        f"tonemap={TONEMAP}:desat=0,"
        "zscale=t=bt709:m=bt709:r=pc,"
        f"scale={target}:flags=lanczos,format=rgb24"
    )
    p = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vf", vf,
         "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
        capture_output=True,
    )
    if p.returncode or not p.stdout:
        raise RuntimeError(p.stderr.decode(errors="replace")[:400])
    return Image.open(io.BytesIO(p.stdout)).convert("RGB")


def branch_sizes(sdr: Path) -> dict[str, Image.Image]:
    with Image.open(sdr) as raw:
        frame = raw.convert("RGB")
    w, h = frame.size
    lut = np.arange(256, dtype=np.float64) / 255.0
    lut = np.where(lut <= 0.04045, lut / 12.92, ((lut + 0.055) / 1.055) ** 2.4).astype(np.float32)
    linear = lut[np.asarray(frame)]
    out = {}
    for name, long_edge, _ in SIZES:
        scale = long_edge / max(w, h)
        size = (max(1, round(w * scale)), max(1, round(h * scale))) if scale < 1 else (w, h)
        planes = [
            np.asarray(Image.fromarray(np.ascontiguousarray(linear[..., c]), "F").resize(size, Image.BICUBIC))
            for c in range(3)
        ]
        y = np.clip(np.dstack(planes), 0.0, 1.0)
        coded = np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(y, 1 / 2.4) - 0.055)
        out[name] = Image.fromarray(np.round(coded * 255.0).astype(np.uint8), "RGB")
    return out


def hdr_size(src: Path, edge: int, out: Path):
    scale = f"scale=w='if(gte(iw,ih),min({edge},iw),-2)':h='if(gte(iw,ih),-2,min({edge},ih))':flags=lanczos"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "2", "-i", str(src), "-vf", scale,
         "-frames:v", "1", "-c:v", "libaom-av1", "-still-picture", "1", "-cpu-used", "8", "-crf", "25",
         "-b:v", "0", "-threads", "2", "-row-mt", "1", "-pix_fmt", "yuv444p10le", "-color_primaries", "bt2020",
         "-color_trc", "smpte2084", "-colorspace", "bt2020nc", "-color_range", "pc", str(out)],
        check=True,
    )


def main():
    src = Path(sys.argv[1])
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    sdr = Path(sys.argv[sys.argv.index("--sdr") + 1]) if "--sdr" in sys.argv else None
    log = {}
    t = time.time()
    frame = main_frame(src, 3200)
    frame.save(out / "main-frame3200.png")
    for name, edge, q in SIZES:
        data, im = encode_avif(frame, edge, q)
        (out / f"main-{name}.avif").write_bytes(data)
        im.save(out / f"main-pre-{name}.png")
        log[f"main-{name}"] = len(data)
    log["main_s"] = round(time.time() - t, 1)
    if sdr:
        t = time.time()
        for name, im in branch_sizes(sdr).items():
            q = dict((n, qq) for n, _, qq in SIZES)[name]
            edge = dict((n, e) for n, e, _ in SIZES)[name]
            data, _ = encode_avif(im, edge, q)
            (out / f"branch-{name}.avif").write_bytes(data)
            im.save(out / f"branch-pre-{name}.png")
            log[f"branch-{name}"] = len(data)
        log["branch_s"] = round(time.time() - t, 1)
    if "--no-hdr" not in sys.argv:
        t = time.time()
        for name, edge, _ in SIZES:
            hdr_size(src, edge, out / f"hdr-{name}.avif")
            log[f"hdr-{name}"] = (out / f"hdr-{name}.avif").stat().st_size
        log["hdr_s"] = round(time.time() - t, 1)
    print(log)


if __name__ == "__main__":
    main()
