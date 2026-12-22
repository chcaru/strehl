"""qf-review-specks: the finished pictures with the switch off and on, in nits, and pairs of crops as they are.

    python -I eye.py <off HDR avif> <on HDR> <off Web> <on Web> <strikes npy> <reach npy> <engine sites npy> <crop dir> <out txt>

Files are Rec.2020 with the PQ curve, decoded to nits. A place's height: the largest luminance in 5 x 5 px (3 x 3 at Web
size) less the median of the ring 6 to 10 px out. Pairs: left off, right on, unresampled, one transform for both (Rec.2020
to sRGB, 203 nits as white, clipped). The three chosen are the repaired strikes that lose the most height at full size.
Then the reverse: every patch of the full-size pair that differs by over 0.5 nits and lies over 12 px from a repair, and the
places where `on` is the brighter by over 0.5 nits."""
import sys

import cv2
import imagecodecs
import numpy as np

L = np.array([.2627, .6780, .0593], np.float32)
M = np.array([[1.6605, -.5876, -.0728], [-.1246, 1.1329, -.0083], [-.0182, -.1006, 1.1187]], np.float32)


def nits(p):
    a = imagecodecs.avif_decode(open(p, 'rb').read())[..., :3]
    x = (np.arange(1024) / 1023) ** (1 / 78.84375)
    return (10000 * (np.maximum(x - .8359375, 0) / (18.8515625 - 18.6875 * x)) ** (1 / .1593017578125)).astype(np.float32)[a]


def show(a):
    v = np.clip(a / 203 @ M.T, 0, 1)
    v = np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)
    return (v * 255 + .5).astype(np.uint8)[..., ::-1]


yy, xx = np.mgrid[-10:11, -10:11]
D = np.maximum(abs(yy), abs(xx))


def height(Y, x, y, r):
    x, y = int(round(x)), int(round(y))
    if not (10 <= x < Y.shape[1] - 10 and 10 <= y < Y.shape[0] - 10):
        return np.nan, np.nan
    w = Y[y - 10:y + 11, x - 10:x + 11]
    b = float(np.median(w[D >= 6]))
    return float(w[D <= r].max()) - b, b


def pair(A, B, x, y, n, path):
    x0, y0 = int(np.clip(x - n // 2, 0, A.shape[1] - n)), int(np.clip(y - n // 2, 0, A.shape[0] - n))
    s = np.s_[y0:y0 + n, x0:x0 + n]
    cv2.imwrite(path % (x0, y0), np.hstack([show(A[s]), np.full((n, 6, 3), 90, np.uint8), show(B[s])]))


if __name__ == '__main__':
    a = sys.argv[1:]
    ho, hn = nits(a[0]), nits(a[1])
    wo, wn = nits(a[2]), nits(a[3])
    S, R, G = np.load(a[4]), np.load(a[5]), np.load(a[6])
    hit = np.array([((G[:, 0] == s[0]) & (G[:, 1] == s[1]) & (abs(G[:, 2] - s[2]) <= 2) & (abs(G[:, 3] - s[3]) <= 2)).any() for s in S])
    yo, yn, vo, vn = ho @ L, hn @ L, wo @ L, wn @ L
    f = wo.shape[1] / ho.shape[1]
    T = ['full size %s, Web %s, mean change of the whole picture %.5f nits' % (ho.shape[:2], wo.shape[:2], float(np.abs(yo - yn).mean()))]
    H = []
    for s, r, h in zip(S, R, hit):
        X, Y = r[:2]
        U, V = (X + .5) * f - .5, (Y + .5) * f - .5
        o, b = height(yo, X, Y, 2)
        H.append((X, Y, o, height(yn, X, Y, 2)[0], b, height(vo, U, V, 1)[0], height(vn, U, V, 1)[0], h, *s[:6]))
    H = np.array(H, float)
    np.save(a[8].replace('.txt', '.npy'), H)
    q = (H[:, 7] == 1) & np.isfinite(H[:, 2])
    k = q & (H[:, 4] < .5)
    T.append('repaired events inside the picture %d; standing over 1 nit at full size off %d, on %d; over 5 nits off %d, on %d; at Web size over 0.5 nits off %d, on %d' % (
        q.sum(), *[(H[q, c] > t).sum() for t in (1, 5) for c in (2, 3)], *[(H[q, c] > .5).sum() for c in (5, 6)]))
    T.append('of them on black (light round it under 0.5 nits) %d: over 1 nit off %d, on %d; at Web size over 0.5 nits off %d, on %d' % (
        k.sum(), *[(H[k, c] > 1).sum() for c in (2, 3)], *[(H[k, c] > .5).sum() for c in (5, 6)]))
    T.append('X Y | full: off on, light round it | Web: off on | plane shot x y rise light, repaired events by height lost')
    o = np.argsort(-np.nan_to_num((H[:, 2] - H[:, 3]) * q, nan=-1))
    for i in o[:20]:
        T.append(' %5.0f %5.0f | %6.1f %6.1f %6.1f | %5.1f %5.1f | %s' % (*H[i, :7], H[i, 8:].astype(int).tolist()))
    for n, i in enumerate(o[:3]):
        pair(ho, hn, H[i, 0], H[i, 1], 200, a[7] + '/pair-%d-full-x%%d-y%%d-200.png' % (n + 1))
        pair(wo, wn, H[i, 0] * f, H[i, 1] * f, 200, a[7] + '/pair-%d-web-x%%d-y%%d-200.png' % (n + 1))
    d = np.abs(ho - hn).max(2)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate((d > .5).astype(np.uint8), np.ones((9, 9), np.uint8)))
    P = []
    for i in range(1, n):
        x, y, w, h = st[i, :4]
        w_ = d[y:y + h, x:x + w]
        j, m = np.unravel_index(np.argmax(w_), w_.shape)
        P.append((x + m, y + j, w_[j, m], yo[y + j, x + m], yn[y + j, x + m]))
    P = np.array(P).reshape(-1, 5)
    Rg = R[hit]
    e = np.load(a[6].replace('sites-', 'reach-'))
    e = e[np.isfinite(e[:, 0])]
    far = np.array([np.hypot(e[:, 0] - p[0], e[:, 1] - p[1]).min() > 12 for p in P], bool)
    T.append('patches that differ by over 0.5 nits in a colour: %d; over 12 px from a repair: %d' % (len(P), far.sum()))
    T.append('  far from any repair, largest: X Y, largest colour difference, luminance off, on')
    T += ['   %5d %5d  %7.2f %8.2f %8.2f' % tuple(p) for p in P[far][np.argsort(-P[far][:, 2])][:12]]
    up = P[:, 4] - P[:, 3]
    T.append('  brighter with the switch on, largest:')
    T += ['   %5d %5d  %7.2f %8.2f %8.2f' % tuple(p) for p in P[np.argsort(-up)][:8]]
    left = np.isfinite(H[:, 2]) & (H[:, 7] == 0) & (H[:, 12] >= 129)
    T.append('strikes over 129 DN left in, at the places named in the record: X Y, off, on, light, Web off, on')
    for X, Y in ((440, 1475), (2368, 4823), (7726, 3498), (4658, 5308), (2875, 2442), (3529, 5580), (2133, 5140), (6238, 2702)):
        i = np.argmin(np.where(left, np.hypot(H[:, 0] - X, H[:, 1] - Y), 1e9))
        T.append('   %5.0f %5.0f  %6.1f %6.1f %6.1f  %5.1f %5.1f' % tuple(H[i, :7]))
    pair(ho, hn, 440, 1475, 200, a[7] + '/left-1-full-x%d-y%d-200.png')
    pair(ho, hn, 2368, 4823, 200, a[7] + '/left-2-full-x%d-y%d-200.png')
    open(a[8], 'w', newline='\n').write('\n'.join(T) + '\n')
    print('\n'.join(T))
