"""Lane relief, round 2: shared loaders for relief-dump's raw outputs (the review's rr.py, paths changed).

RELIEF_M selects the dump folder (default r2/m); RELIEF_PICS and RELIEF_RES the outputs."""
import os
import json
import pathlib

import numpy as np

SCR = pathlib.Path('C:/strehl-scratch/impl/relief/r2')
M = pathlib.Path(os.environ.get('RELIEF_M', str(SCR / 'm')))
PICS = pathlib.Path(os.environ.get('RELIEF_PICS', str(SCR / 'pics')))
RES = pathlib.Path(os.environ.get('RELIEF_RES', str(SCR / 'results')))
RES.mkdir(parents=True, exist_ok=True)
PICS.mkdir(parents=True, exist_ok=True)
LANE_PHOTOS = pathlib.Path('C:/strehl-scratch/impl/relief/photos')
W8 = np.array([0.2126, 0.7152, 0.0722], np.float32)


def sizes(tag):
    return json.loads((M / tag / 'sizes.json').read_text())


def u16(tag, name, size):
    w, h = size
    return np.memmap(M / tag / name, np.uint16, 'r', shape=(h, w, 3))


def f32(tag, name, size, ch=3):
    w, h = size
    shape = (h, w, ch) if ch > 1 else (h, w)
    return np.memmap(M / tag / name, np.float32, 'r', shape=shape)


def u8(tag, name, size):
    w, h = size
    return np.memmap(M / tag / name, np.uint8, 'r', shape=(h, w, 3))


def to8(a16):
    return ((np.asarray(a16).astype(np.uint32) + 128) // 257).astype(np.uint8)


def lin16(a16):
    a = np.asarray(a16).astype(np.float32) / 65535.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(np.float32)


def lin8(a8):
    a = np.asarray(a8).astype(np.float32) / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(np.float32)


def light16(a16):
    return lin16(a16) @ W8


def light8(a8):
    return lin8(a8) @ W8


def save_png(path, arr):
    from PIL import Image
    Image.fromarray(np.ascontiguousarray(arr)).save(path)


def panel(path, crops, gap=6):
    """Crops side by side (same height), 6 px dark-grey gaps; no scaling, no labels in the pixels."""
    h = max(c.shape[0] for c in crops)
    w = sum(c.shape[1] for c in crops) + gap * (len(crops) - 1)
    out = np.full((h, w, 3), 40, np.uint8)
    x = 0
    for c in crops:
        out[:c.shape[0], x:x + c.shape[1]] = c
        x += c.shape[1] + gap
    save_png(path, out)
    return path
