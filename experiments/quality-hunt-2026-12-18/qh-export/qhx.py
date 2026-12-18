"""Shared helpers for lane qh-export (quality hunt of 2026-12-18).

Transfer functions, decoders, linear-light resampling kernels, PNG writers and
crop rendering with fixed display transforms. Research only.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import imagecodecs
import numpy as np

SCRATCH = Path(r"C:\strehl-scratch\impl\qh-export")
TOOLS = SCRATCH / "tools" / "bin"
FFMPEG = "ffmpeg"

# --------------------------------------------------------------------------
# Transfer functions
# --------------------------------------------------------------------------


def srgb_decode(v):
    v = np.asarray(v, dtype=np.float64)
    return np.where(v <= 0.04045, v / 12.92, ((np.maximum(v, 0) + 0.055) / 1.055) ** 2.4)


def srgb_encode(y):
    y = np.clip(np.asarray(y, dtype=np.float64), 0.0, None)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * np.power(y, 1 / 2.4) - 0.055)


def bt709_oetf(y):
    y = np.clip(np.asarray(y, dtype=np.float64), 0.0, None)
    return np.where(y < 0.018, 4.5 * y, 1.099 * np.power(y, 0.45) - 0.099)


M1, M2 = 2610 / 16384, 2523 / 32
C1, C2, C3 = 3424 / 4096, 2413 / 128, 2392 / 128


def pq_encode(nits):
    l = np.power(np.clip(np.asarray(nits, dtype=np.float64), 0, 10000) / 10000.0, M1)
    return np.power((C1 + C2 * l) / (1 + C3 * l), M2)


def pq_decode(code):
    e = np.power(np.clip(np.asarray(code, dtype=np.float64), 0, 1), 1 / M2)
    return 10000.0 * np.power(np.maximum(e - C1, 0) / (C2 - C3 * e), 1 / M1)


# Rec.2020 -> BT.709 linear (D65).
M2020_TO_709 = np.array(
    [
        [1.6604910, -0.5876411, -0.0728499],
        [-0.1245505, 1.1328999, -0.0083494],
        [-0.0181508, -0.1005789, 1.1187297],
    ]
)
Y709 = np.array([0.2126, 0.7152, 0.0722])
Y2020 = np.array([0.2627, 0.6780, 0.0593])

# --------------------------------------------------------------------------
# I/O
# --------------------------------------------------------------------------


def avif_decode(path) -> np.ndarray:
    """libavif decode (as a browser's AVIF path): RGB codes, uint8 or uint16."""
    return imagecodecs.avif_decode(Path(path).read_bytes())


def avif_info(path) -> dict:
    out = subprocess.run(
        [
            "ffprobe", "-hide_banner", "-v", "error", "-show_entries",
            "stream=width,height,pix_fmt,color_range,color_space,color_transfer,color_primaries",
            "-of", "json", str(path),
        ],
        capture_output=True, text=True,
    )
    try:
        return json.loads(out.stdout)["streams"][0]
    except Exception:  # noqa: BLE001
        return {"error": out.stderr.strip()[:200]}


def read_f32(path, width, height) -> np.ndarray:
    return np.memmap(path, dtype="<f4", mode="r", shape=(height, width, 3))


def write_png16(path, rgb01):
    """sRGB-coded values 0..1 to a 16-bit PNG (the metrics read it as sRGB)."""
    a = np.round(np.clip(rgb01, 0, 1) * 65535.0).astype(np.uint16)
    Path(path).write_bytes(imagecodecs.png_encode(np.ascontiguousarray(a)))


def write_png8(path, rgb01):
    a = np.round(np.clip(rgb01, 0, 1) * 255.0).astype(np.uint8)
    Path(path).write_bytes(imagecodecs.png_encode(np.ascontiguousarray(a)))


# --------------------------------------------------------------------------
# Resampling (separable, centre-aligned like strehl-edit's resample.rs)
# --------------------------------------------------------------------------


def _mitchell(x, b=1 / 3, c=1 / 3):
    x = np.abs(x)
    out = np.zeros_like(x)
    m1 = x < 1
    m2 = (x >= 1) & (x < 2)
    out[m1] = ((12 - 9 * b - 6 * c) * x[m1] ** 3 + (-18 + 12 * b + 6 * c) * x[m1] ** 2 + (6 - 2 * b)) / 6
    out[m2] = (
        (-b - 6 * c) * x[m2] ** 3 + (6 * b + 30 * c) * x[m2] ** 2 + (-12 * b - 48 * c) * x[m2] + (8 * b + 24 * c)
    ) / 6
    return out


def _lanczos(x, a=3):
    x = np.abs(x)
    out = np.where(x < a, np.sinc(x) * np.sinc(x / a), 0.0)
    return out


def _catrom(x):
    return _mitchell(x, 0.0, 0.5)


def _box(x):
    return (np.abs(x) < 0.5).astype(np.float64)


KERNELS = {
    "mitchell": (_mitchell, 2.0),
    "catrom": (_catrom, 2.0),
    "lanczos3": (_lanczos, 3.0),
    "lanczos2": (lambda x: _lanczos(x, 2), 2.0),
    "box": (_box, 0.5),
}


def _matrix(src, dst, kernel):
    f, support = KERNELS[kernel]
    ratio = src / dst
    scale = max(ratio, 1.0)
    m = np.zeros((dst, src))
    for o in range(dst):
        centre = (o + 0.5) * ratio
        left = max(int(np.floor(centre - support * scale)), 0)
        right = min(int(np.ceil(centre + support * scale)), src)
        i = np.arange(left, right)
        w = f((i + 0.5 - centre) / scale)
        s = w.sum()
        if abs(s) < 1e-12:
            continue
        m[o, left:right] = w / s
    return m


def resize(img, size, kernel="mitchell"):
    """img (h, w, c) float -> (size[1], size[0], c). No clamping."""
    h, w = img.shape[:2]
    mx = _matrix(w, size[0], kernel).astype(np.float32)
    my = _matrix(h, size[1], kernel).astype(np.float32)
    out = np.empty((size[1], size[0], img.shape[2]), dtype=np.float32)
    for c in range(img.shape[2]):
        out[..., c] = my @ (np.asarray(img[..., c], dtype=np.float32) @ mx.T)
    return out


def target_size(w, h, long_edge):
    s = long_edge / max(w, h)
    return (max(1, round(w * s)), max(1, round(h * s)))


# --------------------------------------------------------------------------
# Display transforms for crops
# --------------------------------------------------------------------------


def lifted(srgb01, stops=4.0):
    """Fixed lifted transform for dark gradients: decode sRGB, multiply the
    light by 2**stops, re-encode sRGB, clip."""
    return np.clip(srgb_encode(srgb_decode(srgb01) * 2.0 ** stops), 0, 1)


def hdr_to_sdr_view(nits2020, white=203.0):
    """Fixed view of HDR nits (Rec.2020): to BT.709 linear, white at
    `white` nits = 1.0, clip, sRGB-coded. Highlights over white clip."""
    lin = np.asarray(nits2020, dtype=np.float64) @ M2020_TO_709.T / white
    return np.clip(srgb_encode(lin), 0, 1)


def run(cmd, **kw):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed ({p.returncode}): {p.stderr[:500]}")
    return p.stdout


def ssimulacra2(ref_png, dist_png) -> float:
    out = run([TOOLS / "ssimulacra2_rs.exe", "image", ref_png, dist_png])
    return float(out.strip().split()[-1])


def butteraugli(ref_png, dist_png, intensity=80.0) -> tuple[float, float]:
    out = run([TOOLS / "butteraugli.exe", "--json", "--pnorm", "--intensity-target", str(intensity), ref_png, dist_png])
    j = json.loads(out)
    return j
