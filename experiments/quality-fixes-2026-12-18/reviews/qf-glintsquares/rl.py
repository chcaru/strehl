"""Shared helpers of the review of lane qf-glintsquares: crops of masters, camera space, finished pictures in nits."""
import json
import pathlib
import re

import imagecodecs
import numpy as np
import tifffile
from scipy import ndimage as ndi

S = pathlib.Path('C:/strehl-scratch/impl/qf-review-glintsquares')
LANE = pathlib.Path('C:/strehl-scratch/impl/qf-glintsquares')
REST = pathlib.Path('C:/strehl-scratch/impl/restack')
V = np.array([[0.8200, -0.2976, -0.0719], [-0.4296, 1.2053, 0.2532], [-0.0429, 0.1282, 0.5774]])
SRGB2XYZ = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
                     [0.0193339, 0.1191920, 0.9503041]])
CAM_FROM_OUT = V @ SRGB2XYZ
CAM_FROM_OUT = CAM_FROM_OUT / CAM_FROM_OUT.sum(1, keepdims=True)
OUT_FROM_CAM = np.linalg.inv(CAM_FROM_OUT)
MASTERS = {
    'n11': (LANE / 'runs/n11-base/master.tiff', LANE / 'runs/n11-new-rim/master.tiff'),
    'gs': (REST / 'green-scarab/master.tiff', LANE / 'runs/gs-new-rim/master.tiff'),
    'dfly': (REST / 'dragonfly/master.tiff', LANE / 'runs/dfly-new-rim/master.tiff'),
    'gw': (REST / 'glitter-weevil/master.tiff', LANE / 'runs/gw-new-rim/master.tiff'),
}
M2020 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]], np.float32)
Y2020 = np.array([0.2627, 0.6780, 0.0593], np.float32)


def master(path):
    return tifffile.memmap(path, mode='r')


def pq_lut():
    m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    p = np.power(np.arange(1024) / 1023.0, 1 / m2)
    return (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)


LUT = pq_lut()


def finished(avif):
    """The decoded 10-bit codes of an export, kept as .npy in the scratch and memory-mapped."""
    avif = pathlib.Path(avif)
    npy = S / 'work' / ('dec-' + avif.parent.name + '-' + avif.stem + '.npy')
    if not npy.exists():
        a = imagecodecs.avif_decode(avif.read_bytes())[..., :3]
        assert a.dtype == np.uint16 and a.max() < 1024, (a.dtype, a.max())
        np.save(npy, a)
    return np.load(npy, mmap_mode='r')


def nits(codes):
    return LUT[codes]


def show(n, white):
    """Rec.2020 nits to an sRGB picture, `white` nits at 255, clipped."""
    v = np.clip(n / white @ M2020.T, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


def show_hue(n, white):
    """As `show`, but a pixel over the range is scaled down as a whole, so a bright colour keeps its hue."""
    v = n / white @ M2020.T
    v = np.clip(v / np.maximum(v.max(-1, keepdims=True), 1), 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


def up(a, k):
    return np.pad(a.repeat(k, 0).repeat(k, 1), ((0, 4), (0, 4), (0, 0)), constant_values=128)


def body(g):
    h, w = g.shape
    bh, bw = h // 32, w // 32
    b = np.median(g[:bh * 32, :bw * 32].reshape(bh, 32, bw, 32).swapaxes(1, 2).reshape(bh, bw, -1), -1)
    b = ndi.maximum_filter(b, 3).repeat(32, 0).repeat(32, 1)
    return np.pad(b, ((0, h - bh * 32), (0, w - bw * 32)), mode='edge')
