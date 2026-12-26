"""The copy's pictures at the named places, green of today's, each arm's and the sharp plane's, over a disc; and how much of the window an arm changes.
    python -B look.py <subject> <arm> ..."""
from spots import *
from sim import *

name, arms = sys.argv[1], sys.argv[2:]
h = head(name)
V = {a: np.load(OUT / ('%s-%s.npy' % (name, a))) for a in ('today', *arms)}
at = [(kind, p) for kind, d in (('veil', VEILS), ('purple', PURPLE), ('line', LINES), ('keep', KEEP)) for p in d.get(name, [])]
best = {p: (-1, None, None) for _, p in at}
for q, _, v in planes(name, (0, 1, 2, 3)):
    v = np.stack([v[0], .5 * (v[1] + v[2]), v[3]], -1)
    for _, p in at:
        i, j = where(h, *p)
        c = v[i - 14:i + 15, j - 14:j + 15]
        g = np.sqrt(np.maximum(c[..., 1], 0) + 25)
        s = np.percentile(np.abs(g - cv2.blur(g, (5, 5))), 90)
        if s > best[p][0]:
            best[p] = s, q, c.copy()
for kind, p in at:
    i, j = where(h, *p)
    r = 3
    say = lambda c: '/'.join('%.0f' % x for x in np.median(c.reshape(-1, 3), 0))
    print('%-6s %d,%d  sharp plane %d %s | %s' % (kind, *p, best[p][1], say(best[p][2][14 - r:15 + r, 14 - r:15 + r]), ' | '.join('%s %s' % (a, say(v[i - r:i + r + 1, j - r:j + r + 1])) for a, v in V.items())))
f = lambda v: np.sqrt(np.maximum(cv2.GaussianBlur(v, (0, 0), 1), 0))
b = f(V['today'])
for a in arms:
    d = (f(V[a]) - b).max(2)[150:-150, 150:-150]
    lab = cv2.connectedComponentsWithStats((d > 8).astype('u1'))[2][1:, 4]
    print(a, 'lighter than today by over 8 in the root of the light: %d px in %d patches of 6 or more' % ((d > 8).sum(), (lab >= 6).sum()))
