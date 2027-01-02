"""The whole Cyphogastra, harsh light: the places looked at, three arms side by side.   python -B night27.py places | sheets | diff <a> <b>"""
import sys, numpy as np, tifffile, cv2      # noqa: E401
exec(open('crops27.py').read().split("if sys.argv[1] == 'beetle':")[0])
D = NEW / ('cyphogastra-crossed' if '--crossed' in sys.argv else 'cyphogastra-night')
ARMS = [(a, D / a / 'master.tiff') for a in ('installed', 'ring-hits', 'ring-floor-hits')]
if sys.argv[1] == 'places':
    m = tifffile.memmap(ARMS[0][1], mode='r'); g = cv2.resize(np.asarray(m[:, :, 1]), (9504 // 32, 198), interpolation=cv2.INTER_AREA)      # noqa: E702
    for n, f in (('brightest mirror', np.argsort(-g.ravel())[:400]),):
        seen = []
        for i in f:
            y, x = divmod(int(i), g.shape[1])
            if all(abs(y - b) + abs(x - a) > 12 for a, b in seen): seen.append((x, y)); print(n, 'master', x * 32 + 16, y * 32 + 16, 'upright', y * 32 + 16, 9503 - x * 32 - 16, 'green', g[y, x].round(3))      # noqa: E701, E702
            if len(seen) > 7: break      # noqa: E701
if sys.argv[1] == 'diff':
    a, b = (tifffile.memmap(D / x / 'master.tiff', mode='r') for x in sys.argv[2:4]); s = lambda t: np.clip(np.asarray(t) * 4, 0, 1) ** (1 / 2.2) * 255; best = []; n5 = n20 = 0      # noqa: E702, E731
    for y in range(0, 6336, 64):
        d = np.abs(s(a[y:y + 64]) - s(b[y:y + 64])).max(2); n5 += (d > 5).sum(); n20 += (d > 20).sum()      # noqa: E702
        e = (d ** 2).reshape(64, 9504 // 32, 32)[:, :297].mean((0, 2)); best += [(float(v), x * 32 + 16, y + 32) for x, v in enumerate(e)]      # noqa: E702
    best.sort(reverse=True); seen = []      # noqa: E702
    print(sys.argv[2:], 'differ by more than 5 of 255 at gain 4: %.2f %%, 20: %.2f %%' % (n5 / 602173.44, n20 / 602173.44))
    for v, x, y in best:
        if all(abs(x - p) + abs(y - q) > 260 for p, q in seen): seen.append((x, y)); print('  upright %d, %d  rms %.0f' % (y, 9503 - x, v ** .5))      # noqa: E701, E702
        if len(seen) > 11: break      # noqa: E701
P = [('mirror', 3984, 3887, 400, 1, 1.2), ('small glint', 2300, 3803, 400, 1, 6), ('darkest skin', 4000, 6203, 400, 1, 24), ('claw', 5560, 1880, 400, 1, 12), ('crumb', 2330, 6153, 400, 1, 8)]
if sys.argv[1] == 'sheets':
    sheet(P, ARMS, 'night/full-size.jpg'); sheet([(n, x, y, 100, 4, g) for n, x, y, _, _, g in P], ARMS, 'night/x4.jpg')      # noqa: E702
if sys.argv[1] == 'at':
    q = [(a.split(':')[0], *[int(v) for v in a.split(':')[1].split(',')[:3]], int(a.split(':')[1].split(',')[3]), float(a.split(':')[1].split(',')[4])) for a in sys.argv[3:]]; sheet(q, ARMS, sys.argv[2])      # noqa: E702
