"""A made stack of N single shots as DNG files (the shape of the engine's own pits-whole test, in Python). stackmade.py <folder> [n]"""
import struct, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
M = 8; BLACK = 512
def dng(samples):
    h, w = samples.shape; STRIP, EXIF = 1024, 960; s = lambda *v: (3, struct.pack(f'<{len(v)}H', *v)); l = lambda *v: (4, struct.pack(f'<{len(v)}I', *v)); t = lambda v: (2, v.encode() + b'\0')
    one = [1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1]
    tags = [(254, l(0)), (256, l(w)), (257, l(h)), (258, s(16)), (259, s(1)), (262, s(32803)), (271, t('SONY')), (272, t('ILCE-7CR')), (273, l(STRIP)), (274, s(1)), (277, s(1)), (278, l(h)), (279, l(2*w*h)),
            (33421, s(2, 2)), (33422, (1, bytes([0, 1, 1, 2]))), (34665, l(EXIF)), (50706, (1, bytes([1, 4, 0, 0]))), (50708, t('ILCE-7CR')), (50714, s(BLACK)), (50717, s(15360)),
            (50721, (10, l(*one)[1])), (50728, (5, l(1, 1, 1, 1, 1, 1)[1])), (50778, s(21)), (50829, l(M, M, h - M, w - M))]
    head = b'II*\0' + struct.pack('<IH', 8, len(tags)); far = b''; at = len(head) + 12 * len(tags) + 4
    for tag, (kind, b) in tags:
        size = [1, 1, 2, 4, 8, 0, 0, 0, 0, 8][kind - 1]; head += struct.pack('<HHI', tag, kind, len(b) // size)
        if len(b) <= 4: head += b.ljust(4, b'\0')
        else: head += struct.pack('<I', at + len(far)); far += b + b'\0' * (len(b) % 2)
    head += b'\0' * 4 + far; assert len(head) <= EXIF
    head = head.ljust(EXIF, b'\0') + struct.pack('<HHHIII', 1, 34855, 3, 1, 100, 0)
    return head.ljust(STRIP, b'\0') + samples.astype('<u2').tobytes()
def stack(folder, n=8, w=1200, h=800, seed=5):
    folder.mkdir(parents=True); g = np.random.default_rng(seed); H, W = h + 2*M, w + 2*M; y, x = np.mgrid[:H, :W].astype('f4')
    tex = sum(gaussian_filter(g.standard_normal((H, W)).astype('f4'), k) * k for k in (1, 2.5, 6))
    r = np.hypot((x - W/2) / (W*.36), (y - H/2) / (H*.4)); body = np.where(r < 1, np.clip(1 - r*r, 0, 1) ** .3, 0)
    light = np.clip((.35 + .65 * body) * (3200 + 1100 * tex), 60, None); depth = np.clip(.5 * r + .5 * x / W, 0, 1) * (n - 1)
    blurs = [light] + [gaussian_filter(light, s) for s in (1.2, 2.4, 4.8, 9.6)]
    for j in range(n):
        d = np.clip(np.log2(np.maximum(np.abs(depth - j) * 1.6, 1e-3) / 1.2) + 1, 0, 4); lo = np.minimum(d.astype(int), 3); f = d - lo
        v = sum(np.where(lo == k, blurs[k] * (1 - f) + blurs[k + 1] * f, 0) for k in range(4)); m = 1 + j * 2e-4
        v = map_coordinates(v, [(y - H/2) * m + H/2 + .3*j, (x - W/2) * m + W/2], order=1, mode='nearest').astype('f4')
        v = v * np.where((y.astype(int) % 2 == 0) & (x.astype(int) % 2 == 0), .6, 1); v += np.sqrt(1.78 + .404 * v) * g.standard_normal((H, W))
        (folder / f'made-{j+1:03}.ARW').write_bytes(dng((v + BLACK).round().clip(0, 15360)))
if __name__ == '__main__': stack(Path(sys.argv[1]), int((sys.argv[2:] or [8])[0]))
