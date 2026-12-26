"""Question 4, the price at glints and edges: is there a bright or a dark rim that the sharp shots do not have?
THE PLACES: three glints and one hard edge a subject, drawn by rule. A glint is a px of today's merge that is the greatest within 12 px and over 8
times the median of the 65 px round it, 512 px or more inside; three by lot, seed 2512, 96 px apart. The hard edge is the inner square with the
greatest step of light between its two halves, blurred by 2 px, 96 px from the glints. The sharp plane is the one with most fine detail within
12 px of the place (blurred light bent, 1 to 2 px).
THE MEASURE: round a glint the ring from 3 px outside its core (over half its top in the sharp plane) to 16 px, at an edge the square of 32 px.
Bright rim: how far a px lies over the brightest of the 11 planes round the sharp one, dark rim: under the darkest of them; the mean over the
ring, in % of the sharp plane's own light there. A picture made of those planes reads 0. Must-fail: today's merge sharpened by hand (twice its
detail of 1 to 4 px added).
    python -B rims.py <subject> <arm> ..."""
import places as P
from common import *
from folds import folder, slug
from scipy import ndimage as nd

name, *arms = sys.argv[1:]
f, w = folder(name), opened(name).wide
OFF = 256
x0, y0, W, H = corner(w)
load = lambda s: np.load(f / (slug(s) + '.npy'), mmap_mode='r')
g = np.array(load('today')[..., 1])
IN = 512 - OFF
ok = np.zeros(g.shape, bool)
ok[IN:-IN, IN:-IN] = True
around = nd.percentile_filter(g[::4, ::4], 50, 17).repeat(4, 0).repeat(4, 1)[:g.shape[0], :g.shape[1]]
tops = np.argwhere(ok & (g == nd.maximum_filter(g, 25)) & (g > 8 * np.maximum(around, 20)))
rng, got = np.random.default_rng(2512), []
for i, j in rng.permutation(tops):
    if len(got) < 3 and all(np.hypot(i - a, j - b) >= 96 for a, b, _ in got):
        got.append((int(i), int(j), 'glint'))
s = np.sqrt(np.maximum(P.gb(g, 2.), 0))
step = np.maximum(np.abs(s[:, 8:] - s[:, :-8])[:-8], np.abs(s[8:] - s[:-8])[:, :-8])
step = np.pad(step, ((4, 4), (4, 4))) * ok
for a, b, _ in got:
    step[max(a - 96, 0):a + 96, max(b - 96, 0):b + 96] = 0
i, j = np.unravel_index(step.argmax(), step.shape)
got.append((int(i), int(j), 'edge'))
R_ = 40
cut_ = lambda a, i, j: np.array(a[i - R_:i + R_, j - R_:j + R_])
stack = {q: [] for q in range(len(got))}
for k in range(len(w.frames)):
    v = np.asarray(w.planes[k])[OFF:-OFF, OFF:-OFF]
    for q, (i, j, _) in enumerate(got):
        stack[q].append(cut_(v, i, j)[..., 1])
yy, xx = np.indices((2 * R_, 2 * R_)) - R_
print(name, len(tops), 'glints in the pool')
total = {a: [0., 0.] for a in (*arms, 'by hand')}
for q, (i, j, kind) in enumerate(got):
    v = np.array(stack[q])
    fine_ = np.array([(P.narrow(np.ascontiguousarray(a)) ** 2)[R_ - 12:R_ + 12, R_ - 12:R_ + 12].mean() for a in v])
    k = int(fine_.argmax())
    near = v[max(k - 5, 0):k + 6]
    lo, hi, plane = near.min(0), near.max(0), v[k]
    if kind == 'glint':
        core = plane > .5 * plane[R_ - 3:R_ + 4, R_ - 3:R_ + 4].max()
        lab, _ = nd.label(core)
        d = nd.distance_transform_edt(~core)
        ring = (d > 3) & (np.hypot(yy, xx) <= 16 + 3)
    else:
        ring = (np.abs(yy) < 16) & (np.abs(xx) < 16)
    base = max(plane[ring].mean(), 1)
    line = []
    for a in total:
        m = cut_(load('today' if a == 'by hand' else a), i, j)[..., 1]
        if a == 'by hand':
            m = m + 2 * P.wide_band(np.ascontiguousarray(m))
        bright, dark = 100 * np.maximum(m - hi, 0)[ring].mean() / base, 100 * np.maximum(lo - m, 0)[ring].mean() / base
        total[a][0] += bright / len(got)
        total[a][1] += dark / len(got)
        line.append('%s +%.1f -%.1f' % (a, bright, dark))
    print('  %s %d,%d plane %d, %.0f DN: %s' % (kind, x0 + OFF + j, y0 + OFF + i, w.numbers[k], base, ' | '.join(line)))
print('  mean of the four, bright and dark rim in %%: %s' % ' | '.join('%s +%.1f -%.1f' % (a, *v) for a, v in total.items()))
