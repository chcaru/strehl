"""Did STREHL_SITE_HITS=reject touch any glint?  Largest change among bright pixels, and largest change away from every changed spot."""
import json, numpy as np, tifffile      # noqa: E401
for animal in ('green-scarab', 'black-jewel-beetle'):
    A, B = (tifffile.memmap('G:/strehl-work/qf-c27/masters/%s/%s/master.tiff' % (animal, a), mode='r') for a in ('ring-floor', 'ring-floor-hits'))
    near = np.zeros(A.shape[:2], bool)
    for s in json.load(open('hits-%s.json' % animal))['spots']: near[max(0, s['y'] - 12):s['y'] + 13, max(0, s['x'] - 12):s['x'] + 13] = True      # noqa: E701
    away, top = 0., {.05: [0, 0., 0.], .2: [0, 0., 0.], .5: [0, 0., 0.]}
    for y in range(0, A.shape[0], 256):
        a, b = np.asarray(A[y:y + 256]), np.asarray(B[y:y + 256]); d = np.abs(a - b).max(2); m = a.max(2); f = ~near[y:y + 256]      # noqa: E702
        away = max(away, float(d[f].max()))
        for k, t in top.items():
            q = m > k
            if q.any(): t[0] += int(q.sum()); t[1] = max(t[1], float(d[q].max())); t[2] = max(t[2], float((d[q & f].max() if (q & f).any() else 0)))      # noqa: E701, E702
    print(animal, '| largest change more than 12 px from every changed spot %.2g' % away)
    for k, t in top.items(): print('   pixels brighter than %g: %d, largest change among them %.2g, of those away from the spots %.2g' % (k, *t))      # noqa: E701
