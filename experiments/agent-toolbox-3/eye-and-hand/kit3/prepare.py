"""Makes the folder that hand.open_stack reads, from a finished render (read only). One thread, in strips.

    python prepare.py MASTER.tiff DEPTH.tif OUT_FOLDER [near=1|-1] [px_per_plane=F] [exposure=F] [about=TEXT]

near: +1 when larger plane numbers are nearer to the lens. px_per_plane: height of one plane in master px (assumed unless
measured; only the lamp uses it). Writes rgb1..rgb32.npy (box means), depth.npy and body.npy at a quarter, info.json."""
import json
import os
import sys

import cv2
import numpy as np
import tifffile
from scipy import ndimage as nd

cv2.setNumThreads(1)
LUM = np.array([.2126, .7152, .0722], np.float32)


def main(master, depth, out, **kw):
    os.makedirs(out, exist_ok=True)
    with tifffile.TiffFile(master) as t:
        pg = t.pages[0]
        H, W, _ = pg.shape
        off, cnt = pg.dataoffsets, pg.databytecounts
        desc = pg.tags['ImageDescription'].value
        bo = t.byteorder
    base = json.loads(desc.split('DisplayBaseline:')[1].strip().strip('\x00')) if 'DisplayBaseline:' in desc else {}
    m = np.lib.format.open_memmap(out + '/rgb1.npy', 'w+', np.float32, (H, W, 3))
    with open(master, 'rb') as f:                                   # strips, uncompressed RGB32F
        flat, p = m.reshape(-1), 0
        for o, c in zip(off, cnt):
            f.seek(o)
            a = np.frombuffer(f.read(c), bo + 'f4')
            flat[p:p + a.size] = a
            p += a.size
    prev = m
    for k in (2, 4, 8, 16, 32):
        h, w = prev.shape[0] // 2, prev.shape[1] // 2
        q = np.lib.format.open_memmap(out + '/rgb%d.npy' % k, 'w+', np.float32, (h, w, 3))
        for y in range(0, h, 256):
            a = np.asarray(prev[2 * y:2 * min(y + 256, h), :2 * w])
            q[y:y + 256] = a.reshape(-1, 2, w, 2, 3).mean((1, 3))
        prev = q
    del prev
    L4 = np.maximum(np.load(out + '/rgb4.npy') @ LUM, 0)
    h, w = L4.shape
    d = tifffile.imread(depth).astype(np.float32)
    up = lambda a, i: cv2.resize(a, (w, h), interpolation=i)                                       # noqa: E731
    z = up(cv2.medianBlur(d[0], 3), cv2.INTER_LINEAR)
    conf = up(d[1], cv2.INTER_LINEAR)
    # the animal, first by light: well over the ground's own; small loose pieces dropped, small holes filled
    s = cv2.GaussianBlur(L4, (0, 0), 1.5)
    dark = s[(conf < 1) & (s < np.percentile(s, 40))]
    g, sg = float(np.median(dark)), float(1.4826 * np.median(np.abs(dark - np.median(dark))))
    t = max(g + 8 * sg, float(kw.get('key', 3.5)) * g)
    b = (s > t).astype(np.uint8)
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    c, lab, st, _ = cv2.connectedComponentsWithStats(b)
    keep = np.zeros(c, bool)
    keep[1:] = st[1:, 4] > 400
    b = keep[lab]
    c, lab, st, _ = cv2.connectedComponentsWithStats((~b).astype(np.uint8))
    keep = np.zeros(c, bool)
    keep[1:] = st[1:, 4] < 1500
    b |= keep[lab]
    # dark skin is as dark as the ground, but the stack found focus there and nowhere in the ground: the median, over some
    # 9 x 9 cells of the depth map, of how strongly one plane stood out. Pulled in by its own reach, so legs get no rim.
    e = nd.median_filter(np.log2(np.maximum(d[1], .06)), 9)
    print('focus evidence, log2: ground %.2f, animal %.2f' % (np.median(e[cv2.resize(b.astype(np.uint8), e.shape[::-1]) == 0]), np.median(e[cv2.resize(b.astype(np.uint8), e.shape[::-1]) > 0])))
    f = (e > 1.2).astype(np.uint8)
    f = cv2.erode(cv2.morphologyEx(f, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), np.ones((5, 5), np.uint8), borderValue=1)
    f = cv2.GaussianBlur(up(f.astype(np.float32), cv2.INTER_LINEAR), (0, 0), 6) > .5
    b |= f
    # what is still enclosed by the animal and touches focus is the animal; a gap between legs is not
    c, lab, st, _ = cv2.connectedComponentsWithStats((~b).astype(np.uint8))
    E = up(e.astype(np.float32), cv2.INTER_LINEAR)
    for i in range(1, c):
        if st[i, 4] < 5600 or st[i, 4] < 40000 and E[lab == i].mean() > .8:      # a hole under 300 px is skin or a gap: both may show
            b[lab == i] = True
    body = cv2.GaussianBlur(b.astype(np.float32), (0, 0), 1.0)
    body = np.clip((body - .25) / .5, 0, 1)
    # depth to the picture's edges: a guided filter by the light
    I = np.log2(np.maximum(L4, 1e-4)).astype(np.float32)
    wgt = np.clip(conf / 10, .02, 1) * (b + .01)
    G = lambda a: cv2.GaussianBlur(a.astype(np.float32), (0, 0), 6)                                # noqa: E731
    n = G(wgt)
    mi, mz = G(wgt * I) / n, G(wgt * z) / n
    va, co = G(wgt * I * I) / n - mi * mi, G(wgt * I * z) / n - mi * mz
    a = co / (va + .5)
    z2 = G(a) * I + G(mz - a * mi)
    np.save(out + '/depth.npy', z2.astype(np.float16))
    np.save(out + '/body.npy', body.astype(np.float16))
    # noise: variance of the finest detail over light, from the flattest tenth of the blocks
    v = []
    r = np.load(out + '/rgb1.npy', mmap_mode='r')
    for y in range(0, H - 32, 192):
        a = np.asarray(r[y:y + 32]) @ LUM
        e = (a[1:-1, 1:-1] - .25 * (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:])) / 1.118
        q = W // 32
        e2, a2 = e[:, :q * 32 - 32].reshape(30, -1, 32), a[1:-1, 1:-1][:, :q * 32 - 32].reshape(30, -1, 32)
        v.append(np.stack([np.median(a2, (0, 2)), (1.4826 * np.median(np.abs(e2), (0, 2))) ** 2], -1))
    v = np.concatenate(v)
    lo = v[v[:, 0] < np.percentile(v[:, 0], 30)]
    n0 = float(np.median(lo[:, 1]))
    hi = v[v[:, 0] > 20 * max(g, 1e-6)]
    n1 = float(np.percentile(hi[:, 1] / hi[:, 0], 5)) if len(hi) else 0.
    tone = dict(exposure=float(kw.get('exposure', 0)), contrast=1.1, white=1.0, glint_colour=.7)
    json.dump(dict(size=[W, H], near=float(kw.get('near', 1)), px_per_plane=float(kw.get('px_per_plane', 8)), noise=[n0, n1], tone=tone,
                   ground_level=g, about=kw.get('about', ''), planes='%d to %d' % (0, int(np.ceil(d[0].max()))), key=t, engine_baseline=base, master=master), open(out + '/info.json', 'w'), indent=1)
    print('ground', g, 'key', t, 'body share', b.mean(), 'noise', n0, n1, base)


if __name__ == '__main__':
    main(*sys.argv[1:4], **dict(a.split('=', 1) for a in sys.argv[4:]))
