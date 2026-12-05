"""Shared helpers for the through-focus tile cubes."""
import json
import numpy as np
from scipy import ndimage as ndi

ROOT = "C:/strehl-scratch/gs-quality/cubes"
META = json.load(open(f"{ROOT}/meta.json"))
BLACK = 512.0
PIN = 16383.0 - 512.0
WB = np.array([1827.0, 1024.0, 2635.0]) / 1024.0


def cube(name, kind="base"):
    return np.load(f"{ROOT}/tile-{name}-{kind}.npy", mmap_mode="r")


def small(kind="base"):
    return np.load(f"{ROOT}/small-{kind}.npy", mmap_mode="r")


def green(cfa):
    """Half-resolution green (mean of the two green sites of each quad), black subtracted."""
    c = cfa.astype(np.float32) - BLACK
    return 0.5 * (c[0::2, 1::2] + c[1::2, 0::2])


def rgb_half(cfa):
    c = cfa.astype(np.float32) - BLACK
    return np.stack([c[0::2, 0::2], 0.5 * (c[0::2, 1::2] + c[1::2, 0::2]), c[1::2, 1::2]], axis=-1)


def lin_to_srgb8(v):
    v = np.clip(v, 0, 1)
    s = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


def show(rgb, gain=1.0):
    return lin_to_srgb8(rgb / PIN * WB[None, None, :] * gain)


def fine_energy(g, sigma=1.0, pool=4.0):
    """Fine-band energy of a variance-stabilised image, pooled."""
    s = np.sqrt(np.maximum(g, 0) + 4.0)
    band = ndi.gaussian_filter(s, sigma) - ndi.gaussian_filter(s, 2 * sigma)
    return ndi.gaussian_filter(band * band, pool)
