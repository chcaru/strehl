from vouch import *
out, tol, ring = sys.argv[1], float(sys.argv[2]), sys.argv[3]
for n, (l, z, A4, A8) in S.items():
    A = A8 if ring == 'layer' else A4; g = gv(l, z, '2_5', '5x5', (0, .2), 2, tol, 0); p, q = A.draw(), A.draw(g); H = 20; cols = []; w = np.array([grow(np.minimum(x**4, 1e30), *l.m.shape) for x in l.Z]).argmax(0)
    for j, i in places(q, p):
        s = np.s_[j-H:j+H, i-H:i+H]; ref = np.percentile(l.m[s], 60); t = lambda v: np.uint8(255*np.clip(v/(v+3*ref)*1.2, 0, 1)**(1/1.8)); (a, ka), (b, kb) = miss(l.L, p, j, i), miss(l.L, q, j, i); hk = int(np.median(z['k2_5'][s][g[s] > .3])) if (g[s] > .3).any() else kb
        T = [('%d,%d L%d' % (i, j, w[j, i]), t(np.array(l.L[w[j, i]][s]))), ('line %d' % hk, t(np.array(l.L[hk][s]))), ('merge', t(l.m[s])), ('without %.2f' % a, t(p[s])), ('with %.2f' % b, t(q[s])), ('guard', np.uint8(255*np.clip(g[s]*A.mask[s], 0, 1)))]; R = []
        for c, v in T: v = np.rot90(v, 1).repeat(4, 0).repeat(4, 1); v = np.pad(v, ((14, 2), (0, 3))); cv2.putText(v, c, (2, 11), 0, .38, 255, 1); R.append(v)
        cols.append(np.vstack(R))
    cv2.imwrite(out+f'-{n}.png', np.hstack(cols))
