"""Reproduce the site's published derivatives in scratch, byte for byte if the tools agree.

Reviewer's script (read-only study). The site's own scripts are not run. The commands are copied from
the monorepo's main: tools/photos/build_travel_assets.py (HDR sizes) and tools/photos/build_photos.py
(SDR sizes). Every output goes to the folder given; nothing in the site's tree is touched.

    python repro_site.py <published original.avif> <out-dir> [--sdr]

Prints each output's sha256[:8] (the site's manifest names files by that prefix) and bytes.
"""
from __future__ import annotations

import hashlib
import io
import subprocess
import sys
from pathlib import Path

from PIL import Image
import pillow_avif  # noqa: F401

SIZES = [("thumb", 640, 72), ("medium", 1600, 80), ("large", 3200, 84)]


def h8(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:8]


def hdr_size(src: Path, edge: int, out: Path) -> None:
    scale = (f"scale=w='if(gte(iw,ih),min({edge},iw),-2)':h='if(gte(iw,ih),-2,min({edge},ih))'"
             ":flags=lanczos")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "2", "-i", str(src),
                    "-vf", scale, "-frames:v", "1", "-c:v", "libaom-av1", "-still-picture", "1",
                    "-cpu-used", "8", "-crf", "25", "-b:v", "0", "-threads", "2", "-row-mt", "1",
                    "-pix_fmt", "yuv444p10le", "-color_primaries", "bt2020", "-color_trc", "smpte2084",
                    "-colorspace", "bt2020nc", "-color_range", "pc", str(out)], check=True)


def sdr_frame(src: Path, long_edge: int) -> Image.Image:
    with Image.open(src) as probe:
        w, h = probe.size
    target = f"{min(long_edge, w)}:-2" if w >= h else f"-2:{min(long_edge, h)}"
    vf = ("zscale=tin=smpte2084:min=bt2020nc:pin=bt2020:t=linear:npl=100,"
          "format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=pc,"
          f"scale={target}:flags=lanczos,format=rgb24")
    p = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vf", vf,
                        "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if p.returncode or not p.stdout:
        raise RuntimeError(p.stderr.decode(errors="replace")[:400])
    return Image.open(io.BytesIO(p.stdout)).convert("RGB")


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for name, edge, _ in SIZES:
        dst = out / f"hdr-{name}.avif"
        hdr_size(src, edge, dst)
        b = dst.read_bytes()
        print(f"hdr-{name} {h8(b)} {len(b)}")
    if "--sdr" in sys.argv:
        frame = sdr_frame(src, 3200)
        for name, edge, q in SIZES:
            w, h = frame.size
            s = edge / max(w, h)
            im = frame.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS) if s < 1 else frame
            buf = io.BytesIO()
            im.save(buf, format="AVIF", quality=q, subsampling="4:4:4", speed=4)
            b = buf.getvalue()
            (out / f"sdr-{name}.avif").write_bytes(b)
            print(f"sdr-{name} {h8(b)} {len(b)}")


if __name__ == "__main__":
    main()
