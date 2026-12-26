"""Question 1. The wing: the fine structure of every kept plane, of the whole render's own merge (before the glint layer and the
restoration) and of the finished picture. Then the same with a blurred plane, which must fail."""
from common import *

x, y = WING
w = opened('dragonfly')
p = Piece(w, x, y, 200).load()
print('piece', p.where(0, 0), p.shape)
planes = {n: p.planes[k] for k, n in enumerate(p.numbers)}
whole = p.whole
x0, y0, _, _ = corner(w)
up = lambda f: np.rot90(np.load(f, mmap_mode='r'))
i, j = p.where(0, 0)[1] - y0, p.where(0, 0)[0] - x0
done = {a: np.array(up('G:/strehl-work/qf-glintrule/fin/dragonfly/%s.npy' % f)[i:i + p.shape[0], j:j + p.shape[1]]) * 14848.
        for a, f in (('finished today', 'today'), ('finished, no layer', 'today-no-layer'))}
for yy in (3570, 3576):
    s = {n: fine(band(cut(p, a, x, yy, 36)[..., 1].astype(float))[20:-20, 20:-20]) for n, a in planes.items()}
    best = max(s, key=s.get)
    light = np.median(cut(p, planes[102], x, yy, 16)[..., 1])
    print('square at', x, yy, 'best plane', best, 'light %.0f model noise %.1f' % (light, noise(light)))
    print('  ', ' '.join('%d:%.0f' % (n, v) for n, v in s.items() if n % 4 == 0 or 94 <= n <= 114))
    for name, a in (('merge of the whole render', whole), *done.items(), ('plane 102 blurred 2 px', np.stack([blur(planes[102][..., c].astype(float), 2.) for c in range(3)], -1)),
                    ('plane 102 blurred 3 px', np.stack([blur(planes[102][..., c].astype(float), 3.) for c in range(3)], -1)), ('plane 104', planes[104]), ('plane 100', planes[100])):
        print('   %-28s fine %5.1f DN, share %.2f, slope %.2f, alike %.2f' % (name, *measured(p, a, x, yy, planes[102])))
low = np.min(list(planes.values()), 0)
who = np.array(list(planes))[np.argmin([a[..., 1] for a in planes.values()], 0)]
c = [cut(p, a, x, y, 100) for a in (whole, low, who[..., None])]
print('merge equals the darkest of all planes (within 0.5 DN), green, 200 px round the place: %.2f; under the median plane %.2f'
      % ((np.abs(c[0] - c[1])[..., 1] < .5).mean(), 0))
print('which plane is the darkest there:', dict(zip(*(v.tolist() for v in np.unique(c[2][..., 0] // 10 * 10, return_counts=True)))))
print('median green: merge %.0f, darkest %.0f, plane 102 %.0f' % tuple(np.median(v[..., 1]) for v in (c[0], c[1], cut(p, planes[102], x, y, 100))))
np.savez(G / 'out/q1.npz', whole=whole, low=low, p102=planes[102], done=done['finished today'], at=p.where(0, 0))
