"""Question 3: does the fine pattern on the mirror patches move with the picture or stay on the sensor?   python mirrormove.py MAP.txt

Red (and blue) sites of the first shot of every 8th plane of pass B, upper patch. The share of each site over its four same-colour neighbours, correlated between planes 8, 24, 48 and 96
apart: at no shift (stays on the sensor) and at the shift the render's own alignment gives for that place (moves with the surface), and where the largest correlation lies."""
import struct
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-c25/experiments/quality-fixes-2026-12-18/qf-hotsites/scripts')
sys.dont_write_bytecode = True
import hs  # noqa: E402

hs.ROOT = __import__('pathlib').Path('C:/strehl-scratch/impl/qf-review-sternocera')
hs.TOOL = 'C:/strehl-scratch/impl/qf-hotsites/bin/strehl-raw-archive.exe'
CAP = 'C:/strehl-scratch/impl/rig/caps/sternocera/stack-1798032169768-651'
t = {int(x[0]): [struct.unpack('>d', bytes.fromhex(q))[0] for q in x[2:6]] for x in (y.split() for y in open(sys.argv[1]) if y[0].isdigit())}
gs = [x for x in hs.groups(CAP) if x['tier'] == 'base']
P = list(range(0, 169, 8))
F = [np.array(a[1840:2320, 3880:4424], np.float32) for a in hs.frames(CAP, [gs[p]['files'][0] for p in P])]


def share(a, c):
    v = a[c::2, c::2]
    r = (np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1)) / 4
    return np.where((r > 1500) & (v < 14000) & (r < 13000), v / np.maximum(r, 1) - 1, 0)


def at(p, x, y):
    ar, ai, br, bi = t[p]
    u, w = (x - 4751.5) / 2, (y - 3167.5) / 2
    return np.array([ar * u - ai * w + br, ai * u + ar * w + bi])          # plane px, same-colour sites


for c, name in ((0, 'red'), (1, 'blue')):
    D = [share(a, c) for a in F]
    for gap in (1, 3, 6, 12):
        z = np.zeros((41, 41))
        n, ex = 0, []
        for i in range(len(P) - gap):
            a, b = D[i], D[i + gap]
            k = np.fft.irfft2(np.conj(np.fft.rfft2(a)) * np.fft.rfft2(b), a.shape) / np.sqrt((a ** 2).sum() * (b ** 2).sum() + 1e-9)
            z += np.roll(k, (20, 20), (0, 1))[:41, :41]
            ex.append(at(P[i + gap], 4150, 2080) - at(P[i], 4150, 2080))
            n += 1
        z /= n
        dx, dy = np.mean(ex, 0)
        j = np.unravel_index(np.argmax(z), z.shape)
        w = z[20 + int(round(dy)) - 1:20 + int(round(dy)) + 2, 20 + int(round(dx)) - 1:20 + int(round(dx)) + 2]
        print(name, 'planes apart', 8 * gap, 'expected shift (same-colour px) %.1f %.1f' % (dx, dy), 'correlation there %.3f' % w.max(), 'at rest %.3f' % z[20, 20], 'largest %.3f at' % z.max(), j[1] - 20, j[0] - 20, 'spread of the map %.4f' % z.std())

# The control: the same reading over the rest of the frame, planes 8 apart, one green site plane, boxes of 256 same-colour px; do surfaces that are no mirror move as the alignment says?
import finer as fp      # noqa: E402

Q = list(range(8, 161, 8))
G = [np.array(a[0::2, 1::2], np.float32) for a in hs.frames(CAP, [gs[p]['files'][0] for p in Q])]
rows = []
for i in range(len(Q) - 1):
    for y in range(0, 3168 - 256, 256):
        for x in range(0, 4752 - 256, 256):
            a, b = (fp.band(np.log(np.maximum(g[y:y + 256, x:x + 256], 1) + 20)) for g in (G[i], G[i + 1]))
            w = np.outer(np.hanning(256), np.hanning(256))
            k = np.fft.ifft2(np.fft.fft2(b * w) * np.conj(np.fft.fft2(a * w))).real / np.sqrt(((a * w) ** 2).sum() * ((b * w) ** 2).sum())
            if k.max() < .5:
                continue
            s = fp.shift(a, b)
            e = at(Q[i + 1], 2 * x + 257, 2 * y + 256) - at(Q[i], 2 * x + 257, 2 * y + 256)
            rows.append((x, y, s[1], s[0], e[0], e[1], k.max(), np.median(G[i][y:y + 256, x:x + 256])))
R = np.array(rows)
m = (np.abs(2 * R[:, 0] + 256 - 4150) < 300) & (np.abs(2 * R[:, 1] + 256 - 2100) < 300)
for n, k in (('all boxes but the upper mirror', ~m), ('boxes on the upper mirror', m)):
    if k.sum() > 3:
        A, B_ = R[k][:, 4:6].ravel(), R[k][:, 2:4].ravel()
        print(n, k.sum(), 'measured shift over the alignment\'s: slope %.3f' % ((A * B_).sum() / (A * A).sum()), 'median error %.3f same-colour px' % np.median(np.abs(A - B_)), 'median expected %.2f' % np.median(np.abs(A)))
