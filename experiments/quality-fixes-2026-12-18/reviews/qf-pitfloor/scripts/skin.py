"""Can two neighbouring single shots agree on the crossed skin for a reason other than its texture?    python -B skin.py      light
Reads the lane's kept single-shot windows (raw data on the master's grid) and the crossed pass's warp map. Plain skin: 2 px surround of the mean of nine planes under 1.25 times its 30 % point, 5 px off
anything brighter.
1 sensor   where a pattern fixed to the sensor would show: the shift d between shot A and shot A + 1 on the sensor. r at no shift, r at d, and the greatest r in a ring of 3 to 9 px (chance).
2 depth    r of A with A + 1, + 2, + 4, + 8, + 16, - 8, - 16: skin goes when it leaves focus; a slow blur of a bright thing stays
  and do two neighbours far from the skin's focus agree with each other there, which only spread light or the sensor could make them do
3 blur     the crumb's light taken off: every px less the mean of its ring round the brightest px of the window (12 sectors), then r again
4 harsh    the same skin in ANOTHER capture (the harsh pass's master, other light): greatest r over shifts of 3 px after registration, against the same at 200 places elsewhere"""
import re
import struct
import numpy as np
import tifffile
from scipy.ndimage import binary_dilation, gaussian_filter, shift
import own

G = 'G:/strehl-work/'
num = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E731
P = [[num(x) for x in re.findall(r'\b([0-9a-f]{16})\b', q)[:4]] for q in open(G + 'qf-c27/maps/cyphogastra-crossed.warpmap.txt') if re.match(r'\d+ placed', q)]
import json
k = json.load(open(G + 'qf-pitfloor/window/cx/result.depth.json'))['cover']['k']
D = G + 'qf-pitfloor/raw/crossed/'
z = np.load(D + 'plane-000.npz')
xy, H = z['xy'], z['w'].shape[1] // 2
V = np.stack([np.load(D + 'plane-%03d.npz' % i)['w'] for i in range(len(P))]).astype(np.float64)
print(V.shape, 'half', H, 'k', k)
C = 4751.5 + 3167.5j
band = lambda v: own.dog(v)      # noqa: E731
X = tifffile.memmap(G + 'qf-pitfloor/window/cx/master.tiff', mode='r')
Y = tifffile.memmap(G + 'qf-pitfloor/window/cy/master.tiff', mode='r')


def r_(a, b, m):
    a, b = a[m] - a[m].mean(), b[m] - b[m].mean()
    return float((a * b).mean() / np.sqrt((a * a).mean() * (b * b).mean()))


def sensor(i, x, y):
    return 2 * (complex(P[i][0], P[i][1]) * ((x + 1j * y - C) * k / 2) + complex(P[i][2], P[i][3])) + C


def register(x, y, n=512):
    """shift of the harsh master against the crossed one round a place, by phase correlation of the log light's band"""
    f = lambda M: (lambda v: gaussian_filter(v, 2) - gaussian_filter(v, 12))(np.log(np.maximum(np.asarray(M[y - n // 2:y + n // 2, x - n // 2:x + n // 2, 1]).astype(np.float64), 1e-5)))      # noqa: E731
    w = np.outer(np.hanning(n), np.hanning(n))
    a, b = np.fft.fft2(f(X) * w), np.fft.fft2(f(Y) * w)
    c = a * b.conj()
    c = np.fft.ifft2(c / np.abs(c)).real
    c = gaussian_filter(np.fft.fftshift(c), 1)
    q = np.unravel_index(c.argmax(), c.shape)
    return q[0] - n // 2, q[1] - n // 2, c.max() / c.std()


rng = np.random.default_rng(2)
for q, (x, y) in enumerate(xy):
    w = V[:, q]
    inner = np.zeros(w[0].shape, bool)
    inner[12:-12, 12:-12] = True
    b = [band(v) for v in w]
    A = None
    c = [np.mean((b[i][inner] - b[i][inner].mean()) * (b[i + 1][inner] - b[i + 1][inner].mean())) for i in range(len(b) - 1)]
    A = int(np.argmax(c))
    s = gaussian_filter(w[max(A - 4, 0):A + 5].mean(0), 2)
    m = inner & ~binary_dilation(s > 1.25 * np.percentile(s[inner], 30), iterations=5)
    if m.sum() < 150:
        print('%d,%d: too little plain skin' % (y, 9503 - x))
        continue
    d = sensor(A + 1, x, y) - sensor(A, x, y)
    # sensor-fixed: seen at master px u in A and at u - d (about, scale ~ 1 / k) in A + 1
    dm = -d / k
    ring = [(i, j) for i in range(-9, 10) for j in range(-9, 10) if 3 <= np.hypot(i, j) <= 9]
    R = lambda i, dy, dx: r_(b[A], shift(b[i], (dy, dx), order=1, mode='nearest'), m)      # noqa: E731
    chance = [R(A + 1, i, j) for i, j in ring]
    print('%d,%d pair %d, plain px %d, DN %.0f' % (y, 9503 - x, A, m.sum(), np.median(w[A][m])))
    print('   1 sensor: r %.2f; pattern would lie at shift (%.1f, %.1f): r %.2f or %.2f; ring rms %.2f max %.2f | shift to planes 24 away %.1f px' % (
        R(A + 1, 0, 0), dm.imag, dm.real, R(A + 1, dm.imag, dm.real), R(A + 1, -dm.imag, -dm.real), np.sqrt(np.mean(np.square(chance))), max(chance), abs(sensor(max(A - 24, 0), x, y) - sensor(A, x, y))))
    print('   2 depth: ' + '  '.join('%+d %.2f' % (o, R(A + o, 0, 0)) for o in (-24, -16, -8, -4, -2, 1, 2, 4, 8, 16, 24) if 0 <= A + o < len(b)))
    J = lambda i: r_(b[i], b[i + 1], m)      # noqa: E731
    print('     do neighbours agree on the same px where the skin is a blur? ' + '  '.join('planes %+d,%+d %.2f' % (o, o + 1, J(A + o)) for o in (-60, -40, -30, -20, 20, 30) if 0 <= A + o and A + o + 1 < len(b)))
    p = np.unravel_index(np.where(inner, s, 0).argmax(), s.shape)
    yy, xx = np.mgrid[:s.shape[0], :s.shape[1]]
    rad, sec = np.hypot(yy - p[0], xx - p[1]).astype(int), ((np.arctan2(yy - p[0], xx - p[1]) + np.pi) / (2 * np.pi) * 12).astype(int).clip(0, 11)
    lab = rad * 12 + sec
    t = []
    for v in (b[A], b[A + 1]):
        o = v.copy()
        num_ = np.bincount(lab[m], v[m], lab.max() + 1) / np.maximum(np.bincount(lab[m], minlength=lab.max() + 1), 1)
        o -= num_[lab]
        t.append(o)
    print('   3 less the ring means round the brightest px (12 sectors): r %.2f' % r_(*t, m))
    dy, dx, conf = register(x, y)
    a = np.mean([w[i] for i in range(A - 1, A + 3)], 0)
    ba = band(a)

    def best(yo, xo, ba=ba):
        hv = np.asarray(Y[yo - H - 3:yo + H + 3, xo - H - 3:xo + H + 3, 1]).astype(np.float64)
        bh = own.dog(hv / np.median(hv) * 100)
        g = [r_(ba, bh[3 + i:3 + i + 2 * H, 3 + j:3 + j + 2 * H], m) for i in range(-3, 4) for j in range(-3, 4)]
        return max(g, key=abs), max(g)
    here = best(y - dy, x - dx)
    off = [best(y - dy, x - dx, band(np.mean([w[i] for i in range(A + o, A + o + 4)], 0)))[1] for o in (-60, -40, -30, 20, 30) if 0 <= A + o and A + o + 4 < len(b)]
    null = np.array([best(y - dy + int(rng.integers(-300, 300)), x - dx + int(rng.integers(-300, 300)))[1] for _ in range(200)])
    print('   4 harsh pass: registered at (%d, %d), peak %.0f sd; greatest r %.2f; at 200 other places: median %.2f, 95 %% %.2f, max %.2f' % (dy, dx, conf, here[1], np.median(null), np.percentile(null, 95), null.max()), '| blurred planes of this pass at the same place: ' + ' '.join('%.2f' % v for v in off))
