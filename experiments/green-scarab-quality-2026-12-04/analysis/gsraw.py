"""Small RAW helpers for the green-scarab investigation (rawpy; visible area copied inside the context)."""
import numpy as np
import rawpy
from PIL import Image

BLACK = 512.0


def load(path):
    """Return (cfa float32 minus black, pattern 2x2 of colour indices 0=R 1=G 2=B, white level, wb)."""
    with rawpy.imread(path) as r:
        cfa = r.raw_image_visible.astype(np.float32).copy()
        pat = np.array(r.raw_pattern).copy()
        cdesc = r.color_desc.decode()
        white = float(r.white_level)
        wb = np.array(r.camera_whitebalance, dtype=np.float32).copy()
        blk = np.array(r.black_level_per_channel, dtype=np.float32).copy()
    idx = np.vectorize(lambda i: "RGB".index(cdesc[i]) if cdesc[i] in "RGB" else 1)(pat)
    cfa -= float(blk[0])
    return cfa, idx, white - float(blk[0]), wb


def planes(cfa, idx):
    """Four CFA planes keyed by position: returns dict {(dy,dx): (colour, plane)}."""
    out = {}
    for dy in range(2):
        for dx in range(2):
            out[(dy, dx)] = (int(idx[dy, dx]), cfa[dy::2, dx::2])
    return out


def half_rgb(cfa, idx):
    """Half-resolution RGB (one sample per quad per colour, greens averaged)."""
    h, w = cfa.shape[0] // 2, cfa.shape[1] // 2
    rgb = np.zeros((h, w, 3), np.float32)
    n = np.zeros(3, np.float32)
    for dy in range(2):
        for dx in range(2):
            c = int(idx[dy, dx])
            rgb[..., c] += cfa[dy::2, dx::2][:h, :w]
            n[c] += 1
    return rgb / n


def lin_to_srgb8(v):
    v = np.clip(v, 0, 1)
    s = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


def show(rgb, white, wb, gain=1.0):
    """Camera RGB (black-subtracted) -> display 8-bit: white balance, normalise, gain, sRGB curve. No matrix."""
    w = wb[:3] / wb[1]
    v = rgb / white * w[None, None, :] * gain
    return lin_to_srgb8(v)


def save(arr8, path, zoom=1):
    im = Image.fromarray(arr8)
    if zoom != 1:
        im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
    im.save(path)
