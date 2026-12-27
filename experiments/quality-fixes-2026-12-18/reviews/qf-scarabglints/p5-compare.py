"""Point 5: the two finished files against each other, against the shots, at full size and at the two sizes of the owner."""
from fin import *
print('frame', FRAME, [(json.loads(json.dumps(tomllib.loads((R / f'final/{k}.tif.made.toml').read_text('utf-8'))))['frame']) for k in ('cure', 'stand')])
C, S = picture('cure'), picture('stand'); print(C.shape, C.dtype)
z = lambda a: a.max(-1) == 0; n = np.zeros(6, np.int64)
for y in range(0, len(C), 512):
    c, s = C[y:y + 512], S[y:y + 512]; n += [z(c).sum(), z(s).sum(), (z(c) & ~z(s)).sum(), (~z(c) & z(s)).sum(), (c != s).any(-1).sum(), (abs(c.astype(int) - s) > 8 * 257).any(-1).sum()]
print('pure black px: cure %d, mix %d; black in the cure and lit in the mix %d, the other way %d; px that differ %d, by over 8 codes %d' % tuple(n))
srgb = lambda v: np.where(v < .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
for name in NAMES:
    w = inner(name); x0, y0 = w.where(0, 0); h, wd = w.shape; e = 48; x, y, W, H = x0 + e, y0 + e, wd - 2 * e, h - 2 * e; H, W = H // 8 * 8, W // 8 * 8
    c, s = part('cure', x, y, W, H), part('stand', x, y, W, H); mk = np.load(R / f'out/mask-{name}.npy')[e:e + H, e:e + W]; cv = cut(MASTER['cure'], y0, x0, h, wd); mx = np.load(R / f'out/mix-{name}.npy')
    a, b = owner(cv, x0, y0, x, y, W, H), owner(mx, x0, y0, x, y, W, H); print('##', name, 'my way against the file, most codes of 65535: cure', int(abs(a.astype(int) - c).max()), 'px over 257:', int((abs(a.astype(int) - c) > 257).any(-1).sum()), '| mix', int(abs(b.astype(int) - s).max()), int((abs(b.astype(int) - s) > 257).any(-1).sum()))
    d = abs(c.astype(np.float32) - s).max(-1) / 257; far = cv2.distanceTransform((mk <= 0).astype(np.uint8), 2, 5); L = lambda v: v.astype(np.float32).mean(-1) / 257
    for lo, hi in ((0, .5), (.5, 4), (4, 10), (10, 20), (20, 45), (45, 9999)):
        q = (far >= lo) & (far < hi); r = (L(s) - L(c))[q]; print(f'  {lo} to {hi} px off the mask: over 2 codes {np.mean(d[q] > 2):.2%}, over 8 {np.mean(d[q] > 8):.3%}, most {d[q].max():.0f}; lightness mean {r.mean():+.2f}, darkest {np.percentile(r, .1):+.1f}')
    np.save(R / f'out/own-mix-{name}.npy', b)
