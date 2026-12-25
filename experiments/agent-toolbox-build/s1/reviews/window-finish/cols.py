"""Every column of the two pictures again, from my own finish runs, and against the author's arrays, bit for bit."""
import sys; from w import *
A = R/'tb3-window/fin/first'
P = {'scarab': [(3960,4561),(4137,4517),(3889,5698),(4143,4786),(4240,4515),(4266,4286),(4263,5029),(4100,4904),(4595,4212),(3835,5157)], 'dragonfly': [(1820,5552),(3155,4707)]}
ARMS = {'scarab': {'today': ('scarab', {}), 'pit-cure': ('scarab', CURE), 'pit-cure-ring-8': ('scarab', CURE|RING), 'join-mended': ('mended', {})},
        'dragonfly': {'today': ('dragonfly', {}), 'layer-off': ('dragonfly', LAYEROFF), 'ring-8': ('dragonfly', RING)}}
for name in sys.argv[1:]:
    out = G/'cols'/name; out.mkdir(parents=True, exist_ok=True)
    for arm, (win, sets) in ARMS[name].items():
        if (out/f'{arm}.npy').is_file(): continue
        a, m, told = finish(WIN[win], f'{name}-{arm}', sets, REC(name)); a = up(a); np.save(out/f'{arm}.npy', a); np.save(out/f'{arm}.merge.npy', m)
        b = np.load(A/name/f'{arm}.npy'); print(name, arm, 'recipe', told.get('recipe'), a.dtype, a.shape, 'differs from the author\'s in', int((a != b).sum()), 'greatest', float(np.abs(a-b).max()*65535), flush=True)
    d = WIN[name]; h = head(d); X, Y = corner(d); whole = np.fromfile(d/'whole.f32', '<f4').reshape(-1, h['rect'][3], h['rect'][2])
    pl = {}; H2 = 2*h['rect'][2]
    best = {q: (-1, 0) for q in P[name]}; g = [i for i, s in enumerate(h['sites']) if s[2] == 1]
    for k in range(len(h['frames'])):                     # my own rule: the energy of the green's second difference within 24 px
        p = plane(d, h, k)[:12]
        for x, y in P[name]:
            lx, ly = (9503-y-2*h['rect'][0])//2, (x-2*h['rect'][1])//2; c = p[g][:, max(ly-12,0):ly+13, max(lx-12,0):lx+13].mean(0)
            r = np.sqrt(np.maximum(c, 0)+25); e = float((np.diff(r, 2, 0)**2).mean()+(np.diff(r, 2, 1)**2).mean())
            if e > best[x, y][0]: best[x, y] = (e, k); pl[x, y] = p[:, max(ly-55,0):ly+55, max(lx-55,0):lx+55].copy()
    for x, y in P[name]:
        lx, ly = (9503-y-2*h['rect'][0])//2, (x-2*h['rect'][1])//2; l = whole.copy(); l[:, max(ly-55,0):ly+55, max(lx-55,0):lx+55] = pl[x, y]
        a, _, _ = finish(d, f'{name}-shot', LAYEROFF, REC(name), light=l); a = up(a)[max(y-Y-75,0):y-Y+75, max(x-X-75,0):x-X+75]; np.save(out/f'shot-{x}-{y}.npy', a)
        b = np.load(A/name/f'shot-{x}-{y}.npy'); print(name, (x, y), 'my sharpest shot', h['frames'][best[x, y][1]].get('index'), 'k', best[x, y][1], 'against the author\'s: greatest', round(float(np.abs(a-b).max()*65535), 2) if a.shape == b.shape else (a.shape, b.shape), flush=True)
