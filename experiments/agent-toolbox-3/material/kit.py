"""Shared by the probes: the masters (read only), the product's ground key in numpy, one display transform for all arms, sheets."""
import os
import pathlib

import cv2
import numpy as np
import tifffile

cv2.setNumThreads(int(os.environ.get('MAT_THREADS', '1')))
I = pathlib.Path('C:/strehl-scratch/impl')
G = pathlib.Path('G:/strehl-work/tb3-material')
S = I / 'tb3-material'
LUMA = np.array([.2126, .7152, .0722], np.float32)
M = dict(stern=I / 'qf-sternocera/stage-c/out/A', gw=I / 'restack/glitter-weevil', dfly=I / 'restack/dragonfly', gs=I / 'restack/green-scarab',
         ggs=I / 'restack/green-gold-scarab', bfly=I / 'qf-glintsquares/runs/bfly-new-rim', n11=I / 'qf-glintsquares/runs/n11-new-rim',
         jav=I / 'qf-javanicafinish/runs/u3-hs')
DEPTH = dict(M, gw=I / 'qf-c25/runs/u-gw', dfly=I / 'qf-c25/runs/u-dfly', gs=I / 'qf-c25/runs/u-gs')
LIFE = dict(stern=1.35, n11=2.83)          # magnification, where a record states it
PITCH = 3.76                               # um, one photosite, one master pixel


def master(s):
    return tifffile.memmap(M[s] / 'master.tiff', mode='r')


def lum(v):
    return np.maximum(v @ LUMA, 0)


def crop(s, x, y, w, h=None):
    h = h or w
    return np.array(master(s)[y:y + h, x:x + w])


def small(s, n):
    """the master averaged n x n, kept"""
    p = G / 'q' / f'{s}-{n}.npy'
    if not p.exists():
        m = master(s)
        h, w = m.shape[0] // n, m.shape[1] // n
        o = np.empty((h, w, 3), np.float32)
        for a in range(0, h, 64):
            b = np.array(m[a * n:min(a + 64, h) * n, :w * n])
            o[a:a + b.shape[0] // n] = b.reshape(b.shape[0] // n, n, w, n, 3).mean((1, 3))
        np.save(p, o)
    return np.load(p)


def keep(s, n=1, box=None):
    """1 - the ground key's membership (a port of ground-key.rs and neighbourhood.rs, checked by qf-darkskin), as the product does it at full size."""
    p = G / 'q' / f'{s}-keep.npy'
    if not p.exists():
        m = master(s)
        y = np.empty(m.shape[:2], np.float32)
        for a in range(0, y.shape[0], 256):
            y[a:a + 256] = np.asarray(m[a:a + 256]) @ LUMA
        import sys
        sys.path.insert(0, str(I / 'wt/tb3-material/experiments/quality-fixes-2026-12-18/qf-darkskin'))
        from importlib import import_module
        K = import_module('common')
        r = K.seed(y)
        if r is None:
            print(s, 'no ground region')
            k = np.ones(y.shape, np.uint8) * 255
        else:
            d = r[0]
            print(s, d)
            k = np.round(255 * (1 - K.member(K.key(y, d['pedestal']), d['threshold']))).astype(np.uint8)
        np.save(p, k)
    k = np.load(p, mmap_mode='r')
    if box:
        x, y, w, h = box
        return np.asarray(k[y:y + h, x:x + w], np.float32) / 255
    h, w = k.shape[0] // n, k.shape[1] // n
    return np.asarray(k[:h * n, :w * n], np.float32).reshape(h, n, w, n).mean((1, 3)) / 255


def show(v, white, k=None, peak=6.0, gamma=1.0):
    """The one display transform. v / white, the key, then a shoulder on the largest channel (x (1 + x / p^2) / (1 + x) scaled so that small
    x is kept, hue kept), the overshoot past 1 shared out as white, sRGB. -> uint8 rgb"""
    v = np.maximum(v, 0) / white
    if k is not None:
        v = v * k[..., None]
    x = v.max(-1, keepdims=True)
    t = np.where(x <= .5, x, .5 + .5 * (1 - np.exp(-(x - .5) / .5)))
    t = np.minimum(t, 1)
    hot = np.clip(np.log2(np.maximum(x, 1e-9) / 2) / 4, 0, 1) * .75          # past 2 x white a colour runs to white, over 4 stops
    v = v * (t / np.maximum(x, 1e-12))
    v = v + (t - v) * hot
    if gamma != 1:
        v = v ** gamma
    s = np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-12) ** (1 / 2.4) - .055)
    return np.clip(s * 255 + .5, 0, 255).astype(np.uint8)


def sheet(rows, path, zoom=1, gap=6, bar=20, q=93):
    out = []
    for r in rows:
        line = []
        for lab, im in r:
            im = np.ascontiguousarray(im)
            if zoom != 1:
                im = cv2.resize(im, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST if zoom > 1 else cv2.INTER_AREA)
            if bar:
                b = np.full((bar, im.shape[1], 3), 24, np.uint8)
                cv2.putText(b, lab, (4, bar - 6), cv2.FONT_HERSHEY_SIMPLEX, .43, (225, 225, 225), 1, cv2.LINE_AA)
                im = np.vstack([b, im])
            line += [im, np.full((im.shape[0], gap, 3), 24, np.uint8)]
        out += [np.hstack(line[:-1]), None]
    w = max(o.shape[1] for o in out if o is not None)
    out = [np.full((gap, w, 3), 24, np.uint8) if o is None else np.hstack([o, np.full((o.shape[0], w - o.shape[1], 3), 24, np.uint8)]) for o in out[:-1]]
    save(np.vstack(out), path, q)


def save(im, path, q=93):
    cv2.imwrite(str(path), np.ascontiguousarray(im)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])


def depth(s, n=16):
    """The engine's depth map (plane index) and its doubt, sampled to the master / n (16 = its own cells)."""
    with tifffile.TiffFile(DEPTH[s] / 'result.depth.tif') as t:
        z, u = t.pages[0].asarray(), t.pages[1].asarray()
    if n != 16:
        f = 16 / n
        size = (int(z.shape[1] * f), int(z.shape[0] * f))
        z, u = cv2.resize(z, size, interpolation=cv2.INTER_CUBIC), cv2.resize(u, size, interpolation=cv2.INTER_LINEAR)
    return z, u
