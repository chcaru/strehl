"""A pour of focus. Each pixel of each frame is light of the stack's own planes, two neighbours mixed: no merge, and no made
blur. The front runs over the surface from one place, and climbs nothing that it cannot reach."""
import heapq
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, x=0, y=0, from_x=0, from_y=0, side=800, blur=0., lens_at='last')
W = kit.Planes(G.planes, G.turn, G.master, least=40)
B, (i0, j0) = kit.block(W, G.side, (G.x, G.y) if G.x else None)
K, H, V, _ = B.shape
z, c = kit.focus(B)
D = kit.dense(z, c)
mid = cv2.medianBlur((np.clip(D / K, 0, 1) * 255).astype(np.uint8), 41).astype(np.float32) * K / 255
D = np.where(np.abs(D - mid) > 14, mid, D)                                     # a stray plane is taken from round it
near, wide, far = kit.soft(cv2.medianBlur(D.astype(np.float32), 5), 1.5), kit.soft(D, 6), kit.soft(D, 18)
low, high = np.percentile(D, [2, 98])
away = G.blur or max(14., min(low, K - high, 45.) if min(low, K - high) > 14 else .35 * K)
sign = -1 if low > K - high else 1                                             # blur goes to the side where the stack has more planes
q = 4
Z = cv2.resize(kit.soft(D, 3), (V // q, H // q), interpolation=cv2.INTER_AREA)
lit = cv2.resize(kit.soft(kit.level(W.whole[i0:i0 + H, j0:j0 + V]), 5), (V // q, H // q), interpolation=cv2.INTER_AREA)
slow = 1 + 6 * np.exp(-lit / (2.5 * np.percentile(lit, 8) + .02 * lit.max()))    # it does not run over the ground
x0, y0 = W.w.where(2 * i0, 2 * j0)
if G.from_x:
    s = (G.from_y - y0) // 2 // q, (G.from_x - x0) // 2 // q
    if not (0 <= s[0] < Z.shape[0] and 0 <= s[1] < Z.shape[1]):
        kit.lacks('the place to pour from does not lie in the square that was opened')
else:                                                                          # the sharp, bright place that is nearest to the lens
    small = cv2.resize(c, (V // q, H // q), interpolation=cv2.INTER_AREA) * np.sqrt(lit / lit.max())
    s = np.unravel_index((np.where(small > np.percentile(small, 80), 1, -9) * 1e3 + Z * (1 if G.lens_at == 'last' else -1)).argmax(), Z.shape)
T = np.full(Z.shape, np.inf)
T[s], heap = 0, [(0., *s)]
steps = [(a, b) for a in range(-2, 3) for b in range(-2, 3) if np.gcd(a, b) == 1]
while heap:
    t, i, j = heapq.heappop(heap)
    if t > T[i, j]:
        continue
    for a, b in steps:
        a, b = i + a, j + b
        if 0 <= a < T.shape[0] and 0 <= b < T.shape[1]:
            e = t + np.sqrt(((a - i) ** 2 + (b - j) ** 2) * q * q + 16 * (Z[a, b] - Z[i, j]) ** 2) * (slow[a, b] + slow[i, j]) / 2
            if e < T[a, b]:
                T[a, b] = e
                heapq.heappush(heap, (e, a, b))
T = cv2.resize(kit.soft(T, 3), (V, H), interpolation=cv2.INTER_CUBIC)
end = np.percentile(T, 99.5)
T, front = np.minimum(T, end), .38 * end
gain = kit.exposure(W.whole[i0:i0 + H, j0:j0 + V], 98, 2.)
I, J = np.mgrid[:H, :V]


def frame(off):
    a = np.abs(off)                                 # far from focus the discs are wide: one plane for a whole disc, or the disc breaks
    u, v = np.clip(a / 10, 0, 1), np.clip((a - 10) / 25, 0, 1)
    p = np.clip((near * (1 - u) + wide * u) * (1 - v) + far * v + off, 0, K - 1.001)
    k = p.astype(int)
    t = (p - k)[..., None]
    v = B[k, I, J].astype(np.float32) * (1 - t) + B[k + 1, I, J].astype(np.float32) * t
    im = np.zeros((H + 44, V, 3), np.uint8)
    im[:H] = kit.u8(kit.toned(W.seen(v), gain))
    return kit.words(im, [(8, H + 28, "every blur is the lens's own: no merge, no made blur", 17, kit.DIM, 'ls'),
                          (V - 8, H + 28, f'{K} planes', 17, kit.DIM, 'rs')])


def frames():
    for t in range(330):
        if t < 160:
            f = kit.ramp((T - t / 160 * (end + front) + front) / front, 0, 1)
        elif t < 205:
            f = 0 * T
        else:
            f = 1 - kit.ramp((T - min(1, (t - 205) / 115) * (end + front) + front) / front, 0, 1)
        yield frame(sign * away * f)


kept, some = [], []


def seen():
    for t, a in enumerate(frames()):
        if t in (0, 55, 90, 190):
            some.append(a)
        yield a


name = kit.film(G, 'pour', seen())
files = [name, kit.save(G, 'pour-frames.jpg', kit.strip([kit.fit(a, h=620) for a in some]))]
kit.done(G, 'captured light, two neighbouring planes mixed at each pixel, toned; no merge and no made blur', *files, planes=K,
         planes_out_of_focus=float(away), poured_from=[int(x0 + 2 * q * s[1]), int(y0 + 2 * q * s[0])])
