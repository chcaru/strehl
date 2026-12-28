from base import *
c, n, m0, m1 = mm(CH), mm(NEW), up(M0), up(M1); print(c.shape, n.shape, m0.shape, m1.shape, m0.dtype, float(np.asarray(m0[::40, ::40]).max()))
P = [(4187,7172),(1437,3827),(4058,4935),(2847,2542)]; rows = []
for x, y in P:
    s = lambda a, dx=0, dy=0: a[y+dy:y+dy+380, x+dx:x+dx+380]
    A, B, C = np.asarray(s(m0,-44,181), np.float32), eight(s(c)), eight(s(n)); g = np.median((B / 255.) ** 2.2) / max(np.median(A), 1e-6); print(x, y, 'gain', g)
    rows.append(np.hstack([dev(A, g), B, C]))
cv2.imwrite(O + 'probes/g1.png', np.vstack(rows)[..., ::-1])
