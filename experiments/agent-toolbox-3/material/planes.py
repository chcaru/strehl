"""The stack at half size, placed on the master: one shot of every n-th plane, each 2 x 2 of the sensor one RGB value (no demosaic), clipped places
taken from the short exposures of the same plane, scene light in the master's units and colours.

    python planes.py SUBJECT EVERY [FIRST LAST]       G:/strehl-work/tb3-material/planes/SUBJECT/pNNN.npy, float16, (3168, 4752, 3)
"""
import json
import pathlib
import struct
import subprocess
import sys
import tempfile

import cv2
import numpy as np
import rawpy

import kit

cv2.setNumThreads(1)
CAP = dict(stern=('C:/strehl-scratch/impl/rig/caps/sternocera/stack-1798026419110-651', kit.I / 'qf-sternocera/stage-c/maps/A.txt'),
           gs=('D:/StrehlCaptures/stack-1796268703331-23913', kit.DEPTH['gs'] / 'warpmap.txt'),
           dfly=('D:/StrehlCaptures/stack-1795713444768-14989', kit.DEPTH['dfly'] / 'warpmap.txt'))
W, H, X0, Y0, BLACK, WHITE = 9504, 6336, 32, 20, 512, 15360
XYZ = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
A = np.array([[.8200, -.2976, -.0719], [-.4296, 1.2053, .2532], [-.0429, .1282, .5774]]) @ XYZ
CAM2RGB = np.linalg.inv(A / A.sum(1, keepdims=True)).astype(np.float32)


def quads(folder, n):
    """frame n: (3168, 4752, 3) DN over black, green the mean of its two sites; and the largest site of the four"""
    with tempfile.TemporaryDirectory(dir=kit.S / 'tmp') as t:
        subprocess.run([str(kit.S / 'bin/strehl-raw-archive.exe'), 'restore', f'{folder}/frame-{n:06d}.ARW.straw', '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / f'frame-{n:06d}.ARW')) as r:
            v = r.raw_image_visible[Y0:Y0 + H, X0:X0 + W].astype(np.float32) - BLACK
    return np.dstack([v[::2, ::2], (v[::2, 1::2] + v[1::2, ::2]) / 2, v[1::2, 1::2]])


def warps(p):
    o = {}
    for ln in open(p):
        w = ln.split()
        if len(w) > 6 and w[1] == 'placed':
            o[int(w[0])] = [struct.unpack('>d', bytes.fromhex(v))[0] for v in w[2:6]]
    return o


def main(s, every, first=0, last=9999):
    folder, wp = CAP[s]
    j = json.load(open(kit.DEPTH[s] / 'result.depth.json'))
    fr = [int(f[6:12]) for f in j['frames']]
    wp, k = warps(wp), j['cover']['k']
    out = kit.G / 'planes' / s
    out.mkdir(parents=True, exist_ok=True)
    m = kit.small(s, 2)
    wb = None
    if (out / 'wb.json').exists():
        wb = np.array(json.loads((out / 'wb.json').read_text()), np.float32)
    mid = len(fr) // 2 // every * every
    for i in ([mid] if wb is None else []) + list(range(first, min(last, len(fr) - 1) + 1, every)):
        p = out / f'p{i:03d}.npy'
        if p.exists() and wb is not None:
            continue
        gap = (fr[i + 1] if i + 1 < len(fr) else fr[i] + 4) - fr[i]
        b = quads(folder, fr[i])
        note = []
        have = 1.0
        for r in range(1, gap // 4):
            h = quads(folder, fr[i] + 4 * r)
            ok = (b > 1500 * have) & (b < 11000 * have)
            q = float(np.median(b[ok] / np.maximum(h[ok], 1))) if ok.sum() > 200 else {1: 8.0, 2: 80.6}[r]
            t = np.clip((b.max(-1) / have - 9000) / 4000, 0, 1)[..., None]
            b = b * (1 - t) + h * q * t
            have = q
            note.append(round(q, 2))
        b /= (WHITE - BLACK)
        ar, ai, br, bi = wp[i]
        # result plane px -> frame plane px
        M = np.array([[ar * k, -ai * k, 2376 + br - k * (ar * 2376 - ai * 1584)], [ai * k, ar * k, 1584 + bi - k * (ai * 2376 + ar * 1584)]])
        b = cv2.warpAffine(b, M, (4752, 3168), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        if wb is None:                    # white balance and scale: from the places that are sharp in this plane, against the master
            z, u = kit.depth(s, 2)
            ok = (np.abs(z - i) < 1.0) & (m.max(-1) > np.percentile(m.max(-1), 60)) & (m.max(-1) < .5)
            t = m[ok] @ np.linalg.inv(CAM2RGB).T
            wb = np.median(t, 0) / np.median(b[ok], 0)
            (out / 'wb.json').write_text(json.dumps([float(v) for v in wb]))
            print('white balance and scale', wb, 'from', int(ok.sum()), flush=True)
        v = (b * wb) @ CAM2RGB.T
        np.save(p, v.astype(np.float16))
        print(i, fr[i], 'rungs', note, 'max %.1f' % v.max(), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), *map(int, sys.argv[3:]))
