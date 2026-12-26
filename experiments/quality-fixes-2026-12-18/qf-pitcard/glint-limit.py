"""The scarab's torn glints under another limit of the glint layer, on the kept window `faults-1`, finished with that window's own numbers.
    python -B mine.py glint-limit faults-1 folds        the arms, on the card, under one ticket
    python -B mine.py glint-limit faults-1 judge
FIXED BEFORE THE FIRST FOLD. The arm that is asked: the cure with STREHL_GLINT_LAYER_CONSERVE=3 (the glint at 3171,1985 wants 3.04 by the whole
renders); 4 and 0 (no limit) show the shape, and the first picture with 0 shows what the limit is there for.
A glint: a px over 5,000 DN in any arm or in the brightest shot, the greatest within 12 px, 448 px or more inside the folds. Its light: green over
15 x 15 px. THE SHOTS: the brightest of the 182 planes in that same box; a glint's light in the shot that is sharp there is not over it.
KEEPS: the arm's light over the shot's. MENDED: of the glints that lose over half in the cure, those at 0.8 or more of the first picture again.
PRICE: glints over 1.25 of the brightest shot, light no shot holds; torn px (torn-glints.py's rule); how many px differ from the cure's.
Must fail: the first picture with every glint's light doubled."""
import cv2
from common import *
from folds import folder, inner, slug
CHOSEN = HAZE | {'STREHL_GLINT_LAYER_RING': 'layer'}
CURE, L = CHOSEN | {'STREHL_PYRAMID_PITS': 'two-reads'}, 'STREHL_GLINT_LAYER_CONSERVE'
A = {'first': CHOSEN, 'cure': CURE, 'cure 3': CURE | {L: '3'}, 'cure 4': CURE | {L: '4'}, 'cure no limit': CURE | {L: '0'}, 'first no limit': CHOSEN | {L: '0'}}
name, what = sys.argv[1:3]
f = folder(name)
P = lambda a, k='light': f / ('glint-%s-%s.npy' % (slug(a), k))
if what == 'folds':
    with held('finished folds of ' + name):
        for a, r in A.items():
            if P(a).exists():
                continue
            if pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag').exists():
                sys.exit('quiet.flag is up: stopped before ' + a)
            w = inner(name)
            try:
                t = bench.finish(w, r, on='card', filled_by=w.build)
            except Exception as why:
                print(a, 'FAILED', str(why)[-900:], flush=True)
                continue
            np.save(P(a), t.light), np.save(P(a, 'merge'), t.merge)
            print(a, 'done', t.light.shape, [s.strip()[:230] for s in t.said.splitlines() if 'core samples' in s], flush=True)
    sys.exit()
BACK = np.linalg.inv(np.load('G:/strehl-work/qf-review-joinblack/r4/matrix-scarab.npy')) if name == 'faults-1' else sys.exit('no matrix')
w = opened(name).wide
x0, y0, W, H = corner(w)
x0, y0 = x0 + 256, y0 + 256
green = {a: np.load(P(a)) for a in A if P(a).exists()}
box = lambda g: cv2.boxFilter(np.ascontiguousarray(g), -1, (15, 15), borderType=cv2.BORDER_REPLICATE)
lum = {a: (v @ np.array([.2126, .7152, .0722], 'f4')).astype('f4') for a, v in green.items()}
green = {a: (v.astype('f4') @ BACK.astype('f4'))[..., 1] for a, v in green.items()}
bare = {a: np.load(P(a, 'merge'), mmap_mode='r')[..., 1] for a in ('first', 'cure')}
h, b = green['first'].shape
cache = f / 'glint-shots.npz'
if not cache.exists():
    top, peak, at = np.zeros((h, b), 'f4'), np.zeros((h, b), 'f4'), np.zeros((h, b), 'i2')
    for k in range(len(w.frames)):
        g = np.ascontiguousarray(np.asarray(w.planes[k])[256:256 + h, 256:256 + b, 1], 'f4')
        s = box(g)
        m = s > top
        at[m] = k
        np.maximum(top, s, out=top), np.maximum(peak, g, out=peak)
    np.savez(cache, top=top, peak=peak, at=at)
z = np.load(cache)
top, peak, at = z['top'], z['peak'], z['at']
light = {a: box(np.maximum(v, 0)) for a, v in green.items()}
light |= {'bare ' + a: box(np.maximum(v, 0)) for a, v in bare.items()}
pool = np.zeros((h, b), bool)
for v in (*green.values(), peak):
    pool |= (v > 5000) & (v >= cv2.dilate(v, np.ones((25, 25), 'u1')))
pool[:448] = pool[-448:] = False
pool[:, :448] = pool[:, -448:] = False
ij, best, used, keep = np.argwhere(pool), np.maximum(top, light['first'])[pool], np.zeros((h, b), bool), []
for q in np.argsort(-best):
    i, j = ij[q]
    if not used[max(i - 12, 0):i + 13, max(j - 12, 0):j + 13].any():
        keep.append((i, j))
        used[i, j] = True
I, J = np.array(keep).T
v = {a: s[I, J] for a, s in light.items()}
shot = top[I, J]
v['must fail'] = 2 * v['first']
hurt = v['cure'] < .5 * v['first']
weak = v['cure'] < .8 * v['first']
print(name, len(I), 'glints; lose over half in the cure', hurt.sum(), '; under 0.8 of the first picture', weak.sum())


def torn(a):
    m = cv2.medianBlur(a, 5)
    return np.where(m > 100 / U, a / np.maximum(m, 1e-9), 1.)


U = 14848 if lum['first'].max() < 100 else 1
R = {a: torn(s) for a, s in lum.items()}
for a in v:
    r = v[a] / shot
    line = '%-15s keeps of the brightest shot: middle %.2f, under half %4d, over 1.25 %4d | mended of the hurt %d of %d, of the weak %d of %d' % (
        a, np.median(r), (r < .5).sum(), (r > 1.25).sum(), (hurt & (v[a] >= .8 * v['first'])).sum(), hurt.sum(), (weak & (v[a] >= .8 * v['first'])).sum(), weak.sum())
    if a in R:
        line += ' | torn px new %d, mended %d, against the first picture; px off the cure %.3f %%' % (((R[a] < .35) & (R['first'] > .6)).sum(), ((R['first'] < .35) & (R[a] > .6)).sum(), 100 * (np.abs(green[a] - green['cure']) > 1).mean())
    print(line)
A3 = 'cure 3'
for title, s in (('hurt in the cure', hurt), ('new over 1.25 of every shot in cure 3, not in the first', (v[A3] > 1.25 * shot) & (v['first'] <= 1.25 * shot)), ('the same without a limit', (v['cure no limit'] > 1.25 * shot) & (v['first'] <= 1.25 * shot))):
    q = np.flatnonzero(s)
    print(title, len(q))
    for t in q[np.argsort(-np.abs(v[A3] - v['cure'])[q])][:12]:
        i, j = I[t], J[t]
        print('  %d,%d brightest shot %d: %.0f DN, peak %.0f | ' % (x0 + j, y0 + i, w.numbers[at[i, j]], shot[t], peak[i - 2:i + 3, j - 2:j + 3].max()) + ', '.join('%s %.2f' % (a, v[a][t] / shot[t]) for a in v if a != 'must fail') + ' | peak '
              + ', '.join('%s %.0f' % (a, green[a][i - 7:i + 8, j - 7:j + 8].max()) for a in ('first', 'cure', A3)))
print('BY NAME, the margin aside: light over the brightest shot, and peaks')
for x, y in ((3171, 1985), (3210, 2121), (3512, 2251), (4259, 2941), (3732, 2196)):
    i, j = y - y0, x - x0
    s = np.s_[i - 9:i + 10, j - 9:j + 10]
    print('  %d,%d, %d px inside the cut, brightest shot %d, %.0f DN, peak %.0f | ' % (x, y, min(i, j, h - i, b - j) + 256, w.numbers[at[i, j]], top[i, j], peak[s].max())
          + ', '.join('%s %.2f, %.0f' % (a, light[a][i, j] / top[i, j], g[s].max()) for a, g in green.items()))
# EVERY PLACE THE LIMIT OF 3 CHANGES. Rule, fixed before its first run: px over 1 DN and 2 % off the cure, joined within 6 px, 8 px or more. The sharp
# shot: most detail of 1 to 4 px in the middle 24 px. The distance: rms of the steadied green (Anscombe) from that shot over the changed px and 2 px round.
# NEARER, FARTHER: by over a tenth. Must fail: the light doubled there (over the cure first, which is no test: the cure lacks light; so over cure 3).
import places as Q
d = np.abs(green[A3] - green['cure'])
m = (d > 1) & (d > .02 * green['cure'])
n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(m.astype('u1'), np.ones((7, 7), 'u1')))
size = np.bincount(lab[m], minlength=n)
C = []
for c in range(1, n):
    x, y, ww, hh = st[c, :4]
    cx, cy = int(x + ww // 2), int(y + hh // 2)
    if size[c] >= 8 and 40 <= cx < b - 40 and 40 <= cy < h - 40:
        C.append((cx, cy, cv2.dilate((m & (lab == c))[cy - 32:cy + 32, cx - 32:cx + 32].astype('u1'), np.ones((5, 5), 'u1')) > 0, int(size[c])))
cut = lambda g, cx, cy: np.ascontiguousarray(g[cy - 32:cy + 32, cx - 32:cx + 32], 'f4')
best = [(-1, 0, None)] * len(C)
for k in range(len(w.frames)):
    g = np.asarray(w.planes[k])[256:256 + h, 256:256 + b, 1]
    for q, (cx, cy, _, _) in enumerate(C):
        v = cut(g, cx, cy)
        e = float((Q.narrow(v)[20:44, 20:44] ** 2).mean())
        if e > best[q][0]:
            best[q] = e, k, v
out = []
for (cx, cy, on, z), (_, k, v) in zip(C, best):
    r = [float(np.sqrt(((Q.steady(np.maximum(s, 0)) - Q.steady(np.maximum(v, 0)))[on] ** 2).mean())) for s in (cut(green['cure'], cx, cy), cut(green[A3], cx, cy), cut(green['first'], cx, cy), 2 * cut(green['cure'], cx, cy), 2 * cut(green[A3], cx, cy))]
    out.append((x0 + cx, y0 + cy, z, w.numbers[k], *r))
O = np.array(out)
count = lambda a, c: 'nearer %d, farther %d, even %d' % ((O[:, a] < .9 * O[:, c]).sum(), (O[:, a] > 1.1 * O[:, c]).sum(), (np.abs(O[:, a] / O[:, c] - 1) <= .1).sum())
print('PLACES the limit of 3 changes: %d of 8 px or more, %d px in all' % (len(O), O[:, 2].sum()))
print('  to the sharp shot, cure 3 against the cure: %s; cure 3 against the first picture: %s; the cure against the first picture: %s; must fail: %s (doubled over the cure: %s)' % (count(5, 4), count(5, 6), count(4, 6), count(8, 5), count(7, 4)))
for t, o in (('farther, worst', np.argsort(-O[:, 5] / O[:, 4])[:10]), ('nearer, best', np.argsort(O[:, 5] / O[:, 4])[:10])):
    print('  ' + t + ': ' + ' | '.join('%d,%d (%d px) shot %d: %.0f to %.0f, first %.0f' % tuple(O[q, :7]) for q in o))
