"""Review of qf-closeupp0: controls of siftfit.py / cmpmap.py, and the shape of what is left.

    python -I aligncontrol.py <work dir> <pairs.npz> <frames.csv> <out txt>

a. Known move: frame k warped by a planted scale, rotation and shift (cubic) and matched against frame k and frame k+1.
b. Failing input: the engine's map moved by 0.5 px on one frame, and turned by 1 mrad on one frame: must show there.
c. The field left over by the engine's in-focus map at the matched features, averaged on a 6 x 4 grid of the frame over
   all pairs of one span: a lens distortion that changes with focus, a wrong centre or a rotation would show as a pattern.
"""
import sys
import cv2, numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import siftfit as S

d, pz, csv, out = sys.argv[1:5]
L = []
def say(s):
    L.append(s); print(s, flush=True)
Z = np.load(pz, allow_pickle=True); A, pts = Z['pairs'], Z['pts']
t = np.genfromtxt(csv, delimiter=',', names=True)
c = S.PW / 2 + 1j * S.PH / 2
a, b = 1 + t['g'] + 1j * t['rot'], t['tx'] + 1j * t['ty']
if __name__ == '__main__':
    for k in (30, 70, 125):
        g, r, tx, ty = 0.0015, 0.0010, 1.30, -0.70
        M = np.array([[1 + g, -r, 0], [r, 1 + g, 0]])
        ct = np.array([S.PW / 2, S.PH / 2]); M[:, 2] = ct + [tx, ty] - M[:, :2] @ ct
        im = np.load('%s/g-%03d.npy' % (d, k)).astype(np.float32)
        np.save(d + '/g-900.npy', np.clip(cv2.warpAffine(im, M, (S.PW, S.PH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101), 0, 65535).astype(np.uint16))
        F = {0: S.feats((d, k)), 1: S.feats((d, 900)), 2: S.feats((d, k + 1))}
        S.F = F
        p, _ = S.pair((0, 1, 0)); q0, _ = S.pair((0, 2, 0)); q1, _ = S.pair((1, 2, 0))
        # composed: plant then the map from the planted frame to k+1 must equal the direct map
        A0 = np.exp(q0[3] + 1j * q0[4]); A1 = np.exp(q1[3] + 1j * q1[4]); P = 1 + g + 1j * r
        dt = (q0[5] + 1j * q0[6]) - (A1 * (tx + 1j * ty) + q1[5] + 1j * q1[6])
        say('a. frame %d: planted scale %+.4f rot %+.4f shift (%.2f, %.2f); read %+.5f %+.5f (%.3f, %.3f) on %d features; through frame %d: scale off %+.1e, rotation off %+.1e, shift off %.3f px' % (
            k, g, r, tx, ty, np.exp(p[3]) * np.cos(p[4]) - 1, np.exp(p[3]) * np.sin(p[4]), p[5], p[6], p[7], k + 1, np.log(abs(A0 / (A1 * P))), np.angle(A0 / (A1 * P)), abs(dt)))
    import os; os.remove(d + '/g-900.npy')
    i, j = A[:, 0].astype(int), A[:, 1].astype(int)
    for lab, da, db in (('moved by (0.5, 0) px', 0, .5), ('turned by 1 mrad', 1e-3j, 0)):
        a2, b2 = a.copy(), b.copy(); a2[90] += da; b2[90] += db
        r = {}
        for k in np.nonzero((A[:, 2] == 0) & (j - i == 1) & (i >= 86) & (i < 95))[0]:
            q = a2[j[k]] / a2[i[k]]; s = b2[j[k]] - q * b2[i[k]]
            z = pts[k][:, 0] + 1j * pts[k][:, 1] - c
            r[i[k]] = np.sqrt((np.abs((np.exp(A[k, 3] + 1j * A[k, 4]) - q) * z + A[k, 5] + 1j * A[k, 6] - s) ** 2).mean())
        say('b. frame 90 of the map %s: left-over by pair ' % lab + ' '.join('%d-%d %.2f' % (k, k + 1, v) for k, v in r.items()))
    for s in (1, 3, 5, 8):
        X, D = [], []
        for k in np.nonzero((A[:, 2] == 0) & (j - i == s) & (A[:, 7] >= 60))[0]:
            q = a[j[k]] / a[i[k]]; sh = b[j[k]] - q * b[i[k]]
            x, y = pts[k][:, 0] + 1j * pts[k][:, 1] - c, pts[k][:, 2] + 1j * pts[k][:, 3] - c
            X.append(x); D.append(y - q * x - sh)
        X, D = np.concatenate(X), np.concatenate(D)
        say('c. span %d, %d features: mean left-over vector (dx, dy) by place in the frame, plane px; scatter of one feature %.2f' % (s, len(X), np.median(np.abs(D))))
        for yy in range(4):
            row = []
            for xx in range(6):
                w = (np.floor((X.real / S.PW + .5) * 6) == xx) & (np.floor((X.imag / S.PH + .5) * 4) == yy)
                row.append('(%+.2f, %+.2f) %5d' % (np.median(D[w].real), np.median(D[w].imag), w.sum()) if w.sum() > 100 else '       -            ')
            say('     ' + '  '.join(row))
    open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
