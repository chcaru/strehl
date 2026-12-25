"""Shared: the five subjects' masters and developed pictures, the key's port in numpy, native crops, sheets.

All places are px of the master as it lies in its file, 9504 wide and 6336 high, (x, y). The port of the key (seed, light, spread, member) is
the one of lane qf-darkskin (../qf-darkskin/common.py), checked again here against the program (parts.py).
"""
import json

import cv2
import numpy as np
import tifffile

from develop import MASTER, W

cv2.setNumThreads(6)
SUBJ = ['dragonfly', 'crossed', 'sternocera', 'scarab', 'lanternfly']
NAME = {'dragonfly': 'dragonfly', 'crossed': 'Cyphogastra, crossed light', 'sternocera': 'Sternocera', 'scarab': 'green scarab', 'lanternfly': 'lanternfly'}
WD, HT = 9504, 6336
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
DN = 14848.
LIT = 8                                    # of 255


def mm(p):
    return tifffile.memmap(p, mode='r')


def master(s):
    return mm(MASTER[s])


def dev(s, arm):
    return mm(W / 'dev' / ('%s-%s.tiff' % (s, arm)))


def top(s, arm):
    """The brightest channel of a developed picture, uint16."""
    a = dev(s, arm)
    o = np.empty((HT, WD), np.uint16)
    for y in range(0, HT, 528):
        o[y:y + 528] = np.asarray(a[y:y + 528]).max(-1)
    return o


def code(v):
    """uint16 as 8 bit codes, rounded as an 8 bit file is."""
    return ((v.astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8)


def lum(s):
    p = W / 'prep' / (s + '-y.npy')
    if not p.exists():
        m = master(s)
        y = np.empty((HT, WD), np.float32)
        for a in range(0, HT, 528):
            y[a:a + 528] = np.asarray(m[a:a + 528]) @ LUMA
        np.save(p, y)
    return np.load(p)


# --- the key -----------------------------------------------------------------------------------------------------------

def light(y, ped):
    t = np.arange(-9, 10, dtype=np.float32)
    k = np.exp(-0.5 * t * t / 9)
    k /= k.sum()
    return cv2.sepFilter2D(np.maximum(y - ped, 0), -1, k, k, borderType=cv2.BORDER_REPLICATE)


def disc(r):
    d = np.zeros((2 * r + 1, 2 * r + 1), np.uint8)
    for j in range(-r, r + 1):
        w = int(np.sqrt(r * r - j * j))
        d[j + r, r - w:r + w + 1] = 1
    return d


def spread(b, r=8):
    return cv2.dilate(b, disc(r), borderType=cv2.BORDER_CONSTANT, borderValue=-1)


def member(k, thr, soft=1.0):
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.clip(1 - np.log2(np.maximum(k, 1e-30) / thr) / soft, 0, 1) if soft > 0 else (k <= thr).astype(np.float32)
    return np.where(k <= 0, 1, t * t * (3 - 2 * t)).astype(np.float32)


def up(m, n):
    return np.repeat(np.repeat(m, n, 0), n, 1)


def seed(y):
    """Pedestal and threshold as measure_ground_key finds them with the robust rule; the region of 32 px blocks."""
    q = y.reshape(HT // 2, 2, WD // 2, 2).mean((1, 3))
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
    ped = float(np.median(b[reg]))
    inner = reg & (cv2.erode(reg.astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=1) > 0)
    k = spread(light(y, ped))
    px = up(inner, 32)
    return dict(pedestal=ped, threshold=2 * float(np.percentile(k[:px.shape[0], :px.shape[1]][px], 99.9)), share=float(reg.mean())), reg


def key_of(s):
    p = W / 'prep' / (s + '-key.json')
    if not p.exists():
        p.write_text(json.dumps(seed(lum(s))[0]))
    return json.loads(p.read_text())


# --- looking -----------------------------------------------------------------------------------------------------------

def crop8(s, arm, x, y, w, h=None):
    h = h or w
    return code(np.asarray(dev(s, arm)[y:y + h, x:x + w]))


def lift(a, k=4.):
    """The same for every panel of a row: codes times k, held at 255. For finding what is there, said in the label."""
    return np.minimum(a.astype(np.float32) * k, 255).astype(np.uint8)


def sheet(rows, path, zoom=1, quality=None):
    """rows: lists of (label, rgb uint8). Labels stand under the picture."""
    out, wide = [], 0
    for r in rows:
        line = []
        for lab, im in r:
            im = np.ascontiguousarray(im[..., ::-1]) if im.ndim == 3 else cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
            if zoom != 1:
                im = cv2.resize(im, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_NEAREST)
            bar = np.full((18, im.shape[1], 3), 60, np.uint8)
            cv2.putText(bar, lab, (3, 13), 0, .4, (255, 255, 255), 1, cv2.LINE_AA)
            line += [np.vstack([im, bar]), np.full((im.shape[0] + 18, 4, 3), 60, np.uint8)]
        line = np.hstack(line[:-1])
        wide = max(wide, line.shape[1])
        out.append(line)
    out = [np.pad(o, ((0, 4), (0, wide - o.shape[1]), (0, 0)), constant_values=60) for o in out]
    cv2.imwrite(str(path), np.vstack(out), [cv2.IMWRITE_JPEG_QUALITY, quality] if quality else [])
