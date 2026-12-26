"""Rule 2 by number, and the largest gain in the dark.   python -B five.py"""
from pics import *
G = {a: green(a) for a in ARMS}; raw = np.concatenate([np.asarray(master('C')[y:y + 512, :, 1], 'f4') for y in range(0, 9504, 512)])
P = [(3788, 2440), (2659, 3347), (3514, 3256), (3561, 5668), (3164, 3634), (3741, 2198)]; sh = sharpest([p for p in P if within(*p, HALF + PAD)])
for x, y in P:
    s = np.s_[y - 24:y + 24, x - 24:x + 24]; lab, _ = nd.label((raw if (x, y) != P[-1] else np.asarray(master('K2')[..., 1], 'f4'))[s] > .25); near = np.where(lab > 0, np.hypot(*(np.indices(lab.shape) - 24)), 99); m = lab == lab[np.unravel_index(near.argmin(), near.shape)]; out = nd.binary_dilation(m, iterations=6) & ~nd.binary_dilation(m, iterations=1)
    t = lambda g: 'mean %5.0f peak %5.0f, round it peak %5.0f' % (g[m].mean(), g[m].max(), g[out].max()); print('\n%d,%d, %d px, green of the camera, DN' % (x, y, m.sum())); [print('  %-9s' % a, t(G[a][s])) for a in ARMS]
    if (x, y) not in sh: print('  no kept shot'); continue
    k, q0 = sh[x, y]; x0, y0, *_ = frame(WIN[k]); r = []
    for q in range(max(q0 - 12, 0), min(q0 + 13, 182)): g = plane(WIN[k], q, (1,))[..., 0][y - y0 - 24:y - y0 + 24, x - x0 - 24:x - x0 + 24]; r.append((q, g[m].mean(), g[m].max())); q == q0 and print('  shot %d  ' % q, t(g))
    r = np.array(r); c = G['C'][s][m]; print('  shots within 12: highest peak %.0f by shot %d (%.2f of C), highest mean %.0f by shot %d (%.2f of C)' % (r[:, 2].max(), r[r[:, 2].argmax(), 0], r[:, 2].max() / c.max(), r[:, 1].max(), r[r[:, 1].argmax(), 0], r[:, 1].max() / c.mean()))
soft = gb(G['C'], 12); d = np.where(soft < 16, G['K3'] - G['C'], 0); lab, n = nd.label(nd.binary_dilation(d > 10, iterations=4)); print('\nin the dark, K3 over C by 10 DN: %d px in %d places' % ((d > 10).sum(), n))
for i in sorted(range(1, n + 1), key=lambda i: -d[lab == i].max())[:8]:
    yx = np.unravel_index(np.where(lab == i, d, 0).argmax(), d.shape); w = within(yx[1], yx[0], 60); print('  %d,%d %d px, largest %.0f DN; C %.0f K2 %.0f K3 %.0f; window %s' % (yx[1], yx[0], ((lab == i) & (d > 10)).sum(), d[yx], *(G[a][yx] for a in ARMS), w[:1] or 'none'))
