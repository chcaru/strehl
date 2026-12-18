"""Reviewer's helpers for the qh-export review (quality hunt of 2026-12-18). Research only.

Reuses the lane's transfer functions and resampler (qhx.py, read, not edited) and adds an independent
YCbCr path, so the reviewer's encodes do not depend on ffmpeg's colour negotiation.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import imagecodecs
import numpy as np

LANE = Path(__file__).resolve().parents[2] / "qh-export"
sys.path.insert(0, str(LANE))
from qhx import (  # noqa: E402,F401
    M2020_TO_709, TOOLS, hdr_to_sdr_view, pq_decode, pq_encode, resize, srgb_decode, srgb_encode,
)

SCRATCH = Path(r"C:\strehl-scratch\impl\qh-review-export")
KR, KB = 0.2627, 0.0593
KG = 1 - KR - KB


def decode_pq(path) -> np.ndarray:
    """libavif decode of a 10-bit PQ AVIF: PQ-coded RGB 0..1 (BT.2020), float32."""
    a = imagecodecs.avif_decode(Path(path).read_bytes())
    assert a.dtype == np.uint16, a.dtype
    return (a.astype(np.float32) / 1023.0)


def rgb_to_yuv10(pq: np.ndarray) -> np.ndarray:
    """PQ-coded RGB -> planar Y'CbCr BT.2020 NCL, full range, 10-bit (3, h, w) uint16."""
    r, g, b = (np.clip(pq[..., i], 0, 1).astype(np.float64) for i in range(3))
    y = KR * r + KG * g + KB * b
    cb = (b - y) / (2 * (1 - KB))
    cr = (r - y) / (2 * (1 - KR))
    out = np.stack([y * 1023, cb * 1023 + 512, cr * 1023 + 512])
    return np.clip(np.round(out), 0, 1023).astype(np.uint16)


def yuv10_to_rgb(yuv: np.ndarray) -> np.ndarray:
    y = yuv[0].astype(np.float64) / 1023
    cb = (yuv[1].astype(np.float64) - 512) / 1023
    cr = (yuv[2].astype(np.float64) - 512) / 1023
    r = y + 2 * (1 - KR) * cr
    b = y + 2 * (1 - KB) * cb
    g = (y - KR * r - KB * b) / KG
    return np.clip(np.dstack([r, g, b]), 0, 1).astype(np.float32)


def encode_pq(pq: np.ndarray, out: Path, crf: int, cpu: int, extra=()) -> int:
    """Encode PQ-coded RGB with libaom through ffmpeg from my own raw Y'CbCr (no swscale)."""
    h, w = pq.shape[:2]
    raw = out.with_suffix(".yuv")
    rgb_to_yuv10(pq).tofile(raw)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv444p10le",
           "-s", f"{w}x{h}", "-color_range", "pc", "-colorspace", "bt2020nc", "-color_primaries", "bt2020",
           "-color_trc", "smpte2084", "-i", str(raw), "-frames:v", "1", "-c:v", "libaom-av1",
           "-still-picture", "1", "-cpu-used", str(cpu), "-crf", str(crf), "-b:v", "0", "-threads", "4",
           "-row-mt", "1", *extra, "-pix_fmt", "yuv444p10le", "-color_primaries", "bt2020",
           "-color_trc", "smpte2084", "-colorspace", "bt2020nc", "-color_range", "pc", str(out)]
    subprocess.run(cmd, check=True)
    raw.unlink()
    return out.stat().st_size


def ffmpeg_raw_yuv(src: Path, vf: str, w: int, h: int) -> np.ndarray:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-threads", "2", "-i", str(src),
                        "-vf", vf, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv444p10le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype="<u2").reshape(3, h, w)


def png16(path: Path, rgb01: np.ndarray) -> Path:
    a = np.round(np.clip(rgb01, 0, 1) * 65535.0).astype(np.uint16)
    path.write_bytes(imagecodecs.png_encode(np.ascontiguousarray(a)))
    return path


def png8(path: Path, rgb01: np.ndarray) -> Path:
    a = np.round(np.clip(rgb01, 0, 1) * 255.0).astype(np.uint8)
    path.write_bytes(imagecodecs.png_encode(np.ascontiguousarray(a)))
    return path


def ssim2(ref: Path, dist: Path) -> float:
    p = subprocess.run([str(TOOLS / "ssimulacra2_rs.exe"), "image", str(ref), str(dist)],
                       capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[:300])
    return round(float(p.stdout.strip().split()[-1]), 2)


def butter(ref: Path, dist: Path) -> tuple[float, float]:
    p = subprocess.run([str(TOOLS / "butteraugli.exe"), "--json", "--pnorm", "--intensity-target", "80",
                        str(ref), str(dist)], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[:300])
    j = json.loads(p.stdout)
    return j


def view(nits: np.ndarray, white: float = 203.0) -> np.ndarray:
    """Mapping M1 (the lane's): Rec.2020 nits -> BT.709 linear, white nits = 1, clip, sRGB-coded."""
    return hdr_to_sdr_view(nits, white)


def pqview(nits: np.ndarray) -> np.ndarray:
    """Mapping M2: the PQ code values themselves shown as display codes (a perceptually uniform
    coding of absolute light, the PU-style practice for SDR metrics on HDR content). Rec.2020
    primaries kept, so colour is read slightly wrong but identically for every arm."""
    return np.clip(pq_encode(nits), 0, 1)


def ssim_pq_luma(a_nits: np.ndarray, b_nits: np.ndarray) -> float:
    from skimage.metrics import structural_similarity
    ya = pq_encode(a_nits @ np.array([KR, KG, KB]))
    yb = pq_encode(b_nits @ np.array([KR, KG, KB]))
    return round(float(structural_similarity(ya, yb, data_range=1.0, gaussian_weights=True, sigma=1.5,
                                             use_sample_covariance=False)), 4)
