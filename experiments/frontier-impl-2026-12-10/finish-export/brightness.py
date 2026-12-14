"""Two more readings of D5's SDR copies (lane finish-export).

  python brightness.py <full.png> <today.png> <new.png>

1. Mean lightness: the mean of coded luma (the sRGB transfer applied to display-linear luminance, 0-1),
   a reading nearer what the eye calls overall brightness than mean display light, for the full-size
   picture and the two reduced copies.
2. The ground where no key blackens it: reduced pixels whose full-size footprint is entirely darker than
   display-linear 0.0005 (about code 1.6 of 255), mean display light there in the full-size picture
   (footprint mean) and in each copy, and the share of the frame.
"""
import json
import sys

import cv2
import numpy as np


def load(p):
    a = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    assert a is not None and a.dtype == np.uint16, p
    lin = a[..., ::-1].astype(np.float32) / 65535.0
    lin = np.where(lin <= 0.04045, lin / 12.92, ((lin + 0.055) / 1.055) ** 2.4)
    return (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]).astype(np.float32)


def coded(y):
    y = np.clip(y, 0, 1)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - 0.055)


full, today, new = (load(p) for p in sys.argv[1:4])
h, w = today.shape
dark_full = cv2.resize((full > 0.0005).astype(np.float32), (w, h), interpolation=cv2.INTER_AREA) == 0
mean_full = cv2.resize(full, (w, h), interpolation=cv2.INTER_AREA)
res = {
    'lightness_full': float(coded(full).mean()),
    'lightness_today': float(coded(today).mean()),
    'lightness_new': float(coded(new).mean()),
    'dark_ground_share': float(dark_full.mean()),
}
if dark_full.any():
    res.update({
        'dark_ground_full': float(mean_full[dark_full].mean()),
        'dark_ground_today': float(today[dark_full].mean()),
        'dark_ground_new': float(new[dark_full].mean()),
    })
print(json.dumps(res))
