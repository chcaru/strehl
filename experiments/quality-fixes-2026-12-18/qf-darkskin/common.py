"""Shared by this lane's scripts: the six subjects, the product's ground key in numpy, the focus evidence on the master's own frame.

Everything is held on two grids: the master's pixels (9504 x 6336) and cells of 8 x 8 master pixels (1188 x 792), the grid of
`strehl subject`. The ground key is a port of strehl-edit's ground-key.rs and neighbourhood.rs (`key`, `seed`); prep.py checks it
against the numbers the product printed.
"""
import json
import pathlib

import cv2
import numpy as np
import tifffile
from scipy import ndimage as nd

I = pathlib.Path('C:/strehl-scratch/impl')
S = I / 'qf-darkskin'
W, H, C = 9504, 6336, 8
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
SUBJ = {   # master, folder of a render with the same master hash that kept its depth map, recipe
    'stern': (I / 'qf-sternocera/stage-c/out/A/master.tiff', I / 'qf-sternocera/stage-c/out/A', 'A'),
    'jav': (I / 'qf-javanicafinish/runs/p1/master.tiff', I / 'qf-javanicafinish/runs/p1', 'jav'),
    'gs': (I / 'restack/green-scarab/master.tiff', I / 'qf-c25/runs/u-gs', 'gs-edits'),
    'gw': (I / 'restack/glitter-weevil/master.tiff', I / 'qf-c25/runs/u-gw', 'gw'),
    'dfly': (I / 'restack/dragonfly/master.tiff', I / 'qf-c25/runs/u-dfly', 'dfly'),
}
HELD = {   # looked at only after the rule was fixed
    # its depth map is another build's of the same capture
    'ggs': (I / 'restack/green-gold-scarab/master.tiff', I / 'qf-c25/runs/u-ggs', 'ggs-edits'),
    'sternB': (I / 'qf-sternocera/stage-c/out/B/master.tiff', I / 'qf-sternocera/stage-c/out/B', 'A'),
    'u3hs': (I / 'qf-javanicafinish/runs/u3-hs/master.tiff', I / 'qf-javanicafinish/runs/u3-hs', 'jav'),
}
G = pathlib.Path('G:/strehl-work/qf-darkskin/masters')
NEW = {    # stage 2a: not seen when the rule was set
    'bfly': (I / 'qf-glintsquares/runs/bfly-new-rim/master.tiff', I / 'qf-glintsquares/runs/bfly-new-rim', 'bfly'),
    'n11': (I / 'qf-glintsquares/runs/n11-new-rim/master.tiff', I / 'qf-glintsquares/runs/n11-new-rim', 'gw'),
    'svp': (I / 'qf-closeupp0/runs/svpf/master.tiff', None, 'gw'),
    'razor': (G / 'razor/master.tiff', G / 'razor', 'plain'),
    'harl': (G / 'harl/master.tiff', G / 'harl', 'hq'),
}
NAME = {'stern': 'Sternocera', 'jav': 'Cyphogastra', 'gs': 'green scarab', 'gw': 'weevil', 'dfly': 'dragonfly'}


def files(s):
    return SUBJ.get(s) or HELD.get(s) or NEW[s]


def master(s):
    return tifffile.memmap(files(s)[0], mode='r')


def luminance(s):
    """The master's luminance, kept in scratch (240 MB)."""
    p = S / 'prep' / (s + '-y.npy')
    if not p.exists():
        m = master(s)
        y = np.empty((H, W), np.float32)
        for a in range(0, H, 256):
            y[a:a + 256] = np.asarray(m[a:a + 256]) @ LUMA
        np.save(p, y)
    return np.load(p, mmap_mode='r')


# --- the product's key -------------------------------------------------------------------------------------------------

def blurred(y, ped):
    """The key's light: over the pedestal, never under zero, Gaussian of 3 px (0.000316 of the long edge)."""
    t = np.arange(-9, 10, dtype=np.float32)
    k = np.exp(-0.5 * t * t / 9)
    k /= k.sum()
    return cv2.sepFilter2D(np.maximum(np.asarray(y) - ped, 0), -1, k, k, borderType=cv2.BORDER_REPLICATE)


def disc(r):
    d = np.zeros((2 * r + 1, 2 * r + 1), np.uint8)
    for j in range(-r, r + 1):
        w = int(np.sqrt(r * r - j * j))
        d[j + r, r - w:r + w + 1] = 1
    return d


def key(y, ped):
    return cv2.dilate(blurred(y, ped), disc(8), borderType=cv2.BORDER_CONSTANT, borderValue=-1)


def member(k, thr, soft=1.0):
    """Share of ground: 1 at or under the threshold, 0 from `soft` stops over it."""
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.clip(1 - np.log2(np.maximum(k, 1e-30) / thr) / soft, 0, 1)
    return np.where(k <= 0, 1, t * t * (3 - 2 * t)).astype(np.float32)


def seed(y):
    """measure_ground_key with the robust rule: pedestal, threshold, share, the ground's 32 px blocks and their inner ones."""
    q = np.asarray(y).reshape(H // 2, 2, W // 2, 2).mean((1, 3))
    bh, bw = q.shape[0] // 16, q.shape[1] // 16
    b = q[:bh * 16, :bw * 16].reshape(bh, 16, bw, 16).transpose(0, 2, 1, 3).reshape(bh, bw, 256)
    m, p95 = np.median(b, 2), np.percentile(b, 95, axis=2)
    for pct in (5, 10, 15, 20, 25):
        f = np.percentile(m, pct)
        if f <= 0:
            continue
        n, lab, st, _ = cv2.connectedComponentsWithStats(((m > 0) & (m <= 2 * f) & (p95 <= 1.5 * m)).astype(np.uint8), connectivity=4)
        a = st[:, 4].astype(float)
        a[0] = 0
        if a.max() >= .04 * m.size:
            reg = np.isin(lab, np.flatnonzero(a >= .002 * m.size))
            break
    else:
        return None
    ped = float(np.median(b[reg]))
    inner = reg & (cv2.erode(reg.astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=1) > 0)
    k = key(y, ped)
    px = up(inner, 32)
    return dict(pedestal=ped, threshold=2 * float(np.percentile(k[:px.shape[0], :px.shape[1]][px], 99.9)), share=float(reg.mean())), reg, inner


def up(m, n):
    return np.repeat(np.repeat(m, n, 0), n, 1)


# --- the evidence of focus ----------------------------------------------------------------------------------------------

def evidence(s):
    """`strehl subject --every 1 --dump-evidence`: per 8 px cell the largest focus energy over the planes, 1 = sensor noise alone
    by the injected model; the light level; the sharpest plane. In the frame of the middle plane."""
    raw = (S / 'ev' / (s + '.f32')).read_bytes()
    n = (W // C) * (H // C)
    f = np.frombuffer(raw, '<f4', n).reshape(H // C, W // C)
    lev = np.frombuffer(raw, '<f4', n, 4 * n).reshape(H // C, W // C)
    d = np.frombuffer(raw, '<u2', n, 8 * n).reshape(H // C, W // C)
    return f, lev, d


def to_master(s, a, order=cv2.INTER_LINEAR):
    """A cell map of evidence() on the master's frame, by the similarity fit in fit.py."""
    k, tx, ty = json.loads((S / 'prep/fit.json').read_text())[s]
    h, w = a.shape
    x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(np.asarray(a, np.float32), (x - w / 2 + .5) * k + w / 2 - .5 + tx, (y - h / 2 + .5) * k + h / 2 - .5 + ty, order,
                     borderMode=cv2.BORDER_REPLICATE)


def depthmap(s):
    with tifffile.TiffFile(files(s)[1] / 'result.depth.tif') as t:
        return t.pages[0].asarray(), t.pages[1].asarray()


def cells(a, f=np.mean):
    return f(np.asarray(a).reshape(H // C, C, W // C, C), axis=(1, 3))


def label(m, conn=8):
    n, lab, st, cen = cv2.connectedComponentsWithStats(np.asarray(m, np.uint8), connectivity=conn)
    return n, lab, st, cen
