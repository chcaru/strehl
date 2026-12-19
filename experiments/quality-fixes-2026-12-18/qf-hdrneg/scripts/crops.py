"""Lane qf-hdrneg: native crops of two HDR AVIF exports (today, odd) for a phone, orientation only.

usage: crops.py <pass.avif> <odd.avif> <subject> <outdir> <x,y,size> [<x,y,size> ...]

One display transform for every panel: decode the PQ codes to nits (libavif via imagecodecs), divide
by 203 (reference white), convert Rec.2020 to Display P3 in linear light, clip each channel to 0..1
(light above reference white clips), code with the sRGB transfer, 8 bits, and tag the PNG with a
Display P3 ICC profile written here (v2 matrix and curve, D50-adapted with Bradford). A phone that
honours ICC shows colours out to P3; the HDR files' colours beyond P3 and above white are not shown.
Each PNG: today | odd | dE ITP between them (grey, 0 at black, 10 at white), with 8 px gaps. Native
pixels, no resampling.
"""
import struct
import sys
import zlib
import numpy as np
import imagecodecs

M1, M2 = 2610 / 16384, 2523 / 4096 * 128
C1, C2, C3 = 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
# QFH_STOPS: an exposure in stops applied to both panels alike (0 by default), named in the file name.
import os
STOPS = float(os.environ.get('QFH_STOPS', '0'))


def pq_to_nits(e):
    e = np.clip(e, 0.0, 1.0)
    p = e ** (1 / M2)
    return 10000.0 * (np.maximum(p - C1, 0.0) / (C2 - C3 * p)) ** (1 / M1)


def nits_to_pq(y):
    y = np.clip(y / 10000.0, 0.0, 1.0) ** M1
    return ((C1 + C2 * y) / (1 + C3 * y)) ** M2


def rgb_to_xyz(prim, white):
    xy = np.array(prim)
    xyz = np.stack([xy[:, 0] / xy[:, 1], np.ones(3), (1 - xy[:, 0] - xy[:, 1]) / xy[:, 1]], axis=0)
    w = np.array([white[0] / white[1], 1.0, (1 - white[0] - white[1]) / white[1]])
    s = np.linalg.solve(xyz, w)
    return xyz * s


D65 = (0.3127, 0.3290)
M2020 = rgb_to_xyz([(0.708, 0.292), (0.170, 0.797), (0.131, 0.046)], D65)
MP3 = rgb_to_xyz([(0.680, 0.320), (0.265, 0.690), (0.150, 0.060)], D65)
R2020_TO_P3 = np.linalg.solve(MP3, M2020)
BRAD = np.array([[0.8951, 0.2664, -0.1614], [-0.7502, 1.7135, 0.0367], [0.0389, -0.0685, 1.0296]])


def adapt_d65_to_d50():
    w65 = np.array([0.95047, 1.0, 1.08883])
    w50 = np.array([0.96422, 1.0, 0.82521])
    a, b = BRAD @ w65, BRAD @ w50
    return np.linalg.inv(BRAD) @ np.diag(b / a) @ BRAD


def s15(v):
    return struct.pack('>i', int(round(v * 65536)))


def p3_icc():
    m50 = adapt_d65_to_d50() @ MP3
    tags = []
    desc_text = b'Display P3 (qf-hdrneg crops)\x00'
    desc = b'desc' + b'\x00' * 4 + struct.pack('>I', len(desc_text)) + desc_text + b'\x00' * 4 + b'\x00' * 4 + b'\x00' * 2 + b'\x00' + b'\x00' * 67
    tags.append((b'desc', desc))
    tags.append((b'cprt', b'text' + b'\x00' * 4 + b'No copyright\x00'))
    tags.append((b'wtpt', b'XYZ ' + b'\x00' * 4 + s15(0.9642) + s15(1.0) + s15(0.8249)))
    for i, sig in enumerate((b'rXYZ', b'gXYZ', b'bXYZ')):
        tags.append((sig, b'XYZ ' + b'\x00' * 4 + s15(m50[0, i]) + s15(m50[1, i]) + s15(m50[2, i])))
    x = np.linspace(0, 1, 1024)
    lin = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    curve = b'curv' + b'\x00' * 4 + struct.pack('>I', 1024) + b''.join(struct.pack('>H', int(round(v * 65535))) for v in lin)
    for sig in (b'rTRC', b'gTRC', b'bTRC'):
        tags.append((sig, curve))
    offset = 128 + 4 + 12 * len(tags)
    table, data = b'', b''
    for sig, body in tags:
        while (offset + len(data)) % 4:
            data += b'\x00'
        table += sig + struct.pack('>II', offset + len(data), len(body))
        data += body
    body = struct.pack('>I', len(tags)) + table + data
    size = 128 + len(body)
    header = struct.pack('>I', size) + b'\x00' * 4 + struct.pack('>I', 0x02100000) + b'mntrRGB XYZ '
    header += struct.pack('>HHHHHH', 2026, 12, 19, 0, 0, 0) + b'acsp' + b'\x00' * 4 + b'\x00' * 4
    header += b'\x00' * 4 + b'\x00' * 4 + b'\x00' * 8 + b'\x00' * 4 + s15(0.9642) + s15(1.0) + s15(0.8249)
    header += b'\x00' * 4
    header += b'\x00' * (128 - len(header))
    return header + body


def png(path, rgb8, icc):
    h, w, _ = rgb8.shape
    raw = b''.join(b'\x00' + rgb8[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)

    out = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    out += chunk(b'iCCP', b'Display P3\x00\x00' + zlib.compress(icc))
    out += chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    open(path, 'wb').write(out)


def itp(rgb_nits):
    r, g, b = rgb_nits[..., 0], rgb_nits[..., 1], rgb_nits[..., 2]
    l = (1688 * r + 2146 * g + 262 * b) / 4096
    m = (683 * r + 2951 * g + 462 * b) / 4096
    s = (99 * r + 309 * g + 3688 * b) / 4096
    lp, mp, sp = nits_to_pq(l), nits_to_pq(m), nits_to_pq(s)
    return np.stack([0.5 * lp + 0.5 * mp, 0.5 * (6610 * lp - 13613 * mp + 7003 * sp) / 4096,
                     (17933 * lp - 17390 * mp - 543 * sp) / 4096], axis=-1)


def show(nits):
    p3 = np.einsum('ij,...j->...i', R2020_TO_P3, nits / 203.0 * 2.0 ** STOPS)
    p3 = np.clip(p3, 0.0, 1.0)
    enc = np.where(p3 <= 0.0031308, p3 * 12.92, 1.055 * p3 ** (1 / 2.4) - 0.055)
    return (enc * 255 + 0.5).astype(np.uint8)


def main():
    pa, po, subject, outdir = sys.argv[1:5]
    a = imagecodecs.avif_decode(open(pa, 'rb').read())
    o = imagecodecs.avif_decode(open(po, 'rb').read())
    scale = 1023.0 if max(a.max(), o.max()) <= 1023 else 65535.0
    icc = p3_icc()
    for spec in sys.argv[5:]:
        x, y, s = (int(v) for v in spec.split(','))
        ca = pq_to_nits(a[y:y + s, x:x + s].astype(np.float64) / scale)
        co = pq_to_nits(o[y:y + s, x:x + s].astype(np.float64) / scale)
        de = 720 * np.sqrt(((itp(co) - itp(ca)) ** 2).sum(axis=-1))
        g = (np.clip(de / 10.0, 0, 1) * 255 + 0.5).astype(np.uint8)
        h, w = ca.shape[:2]
        canvas = np.full((h, 3 * w + 16, 3), 40, np.uint8)
        canvas[:, :w] = show(ca)
        canvas[:, w + 8:2 * w + 8] = show(co)
        canvas[:, 2 * w + 16:] = g[..., None]
        name = f'{outdir}/{subject}-x{x}-y{y}-s{s}-today-odd-dEx10{f'-plus{STOPS:g}stops' if STOPS else ''}.png'
        png(name, canvas, icc)
        print(f'{name}: dE ITP in crop p50 {np.median(de):.2f} p95 {np.quantile(de, 0.95):.2f} max {de.max():.2f}')


if __name__ == '__main__':
    main()
