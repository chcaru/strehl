"""Questions 4 and 5: every arm at the wing, at the twelve places, over all real squares, on flat dark squares and on the black ground.
    python -B arms.py <subject>
BACK: fine structure 0.8 or more of the sharp plane's and likeness 0.8 or more (places.py). Merges, DN, before the finish; the finished
picture's own share is printed for the wing.
FLAT DARK: of the inner squares under 60 DN whose sharpest plane shows least detail over its noise, the 40 least. There the fine structure
must not grow. GROUND: the connected ground under 8 DN at a blur of 6 px in today's merge, in rings from its edge (qf-pitdiscs' own line)."""
import json
import places as P
from common import *
from folds import folder, slug
from scipy import ndimage as nd

name = sys.argv[1]
f = folder(name)
z = np.load(f / 'squares.npz')
q = P.Squares(name)
e, real, ref = z['inside'], z['real'] & z['inside'], z['ref']
OFF = 256


def full(a):
    """One of my folds (256 px short on each side) on the window's own px."""
    out = np.zeros((q.H, q.W), 'f4')
    out[OFF:-OFF, OFF:-OFF] = a
    return out


def arm(what, c=1):
    file = f / (slug(what) + '.npy')
    return full(np.load(file, mmap_mode='r')[..., c]) if file.exists() else None


names = [a for a in ('today', 'no clamp', 'haze', 'haze from 1', 'haze, no clamp', 'pits', 'one exposure', 'per level', *sys.argv[2:]) if (f / (slug(a) + '.npy')).exists()]
M = {}
sref = P.scale(ref)
for a in names:
    b = q.cells(P.wide_band(arm(a)))
    M[a] = dict(share=P.scale(b) / np.maximum(sref, 1e-6), slope=P.slope(b, ref), like=P.like(b, ref), fine=P.scale(b))
back = {a: (m['share'] >= .8) & (m['like'] >= .8) for a, m in M.items()}
lost = real & (M['today']['slope'] < .5)
bad = real & (M['today']['slope'] < .25)
own = np.take_along_axis(z['light'], z['best'][None], 0)[0]                      # the sharp plane's light in each square
for a in names:
    M[a]['off'] = np.abs(np.median(q.cells(arm(a)), -1) / np.maximum(own, 1) - 1)
print(name, 'real squares %d, lost %d, badly %d' % (real.sum(), lost.sum(), bad.sum()))
for a in names:
    m = M[a]
    fine_today = real & ~lost
    print('  %-15s real: slope %.2f; lost %.1f %%, badly %.1f %% | of today\'s lost: back %.0f %%, still lost %.0f %% | of the rest: newly lost %d, likeness worse by 0.1 %d, better %d | light off the sharp plane, middle of today\'s lost %.0f %%, of all real %.1f %%' % (
        a, np.median(m['slope'][real]), 100 * (m['slope'][real] < .5).mean(), 100 * (m['slope'][real] < .25).mean(), 100 * back[a][lost].mean(), 100 * (m['slope'][lost] < .5).mean(),
        (fine_today & (m['slope'] < .5)).sum(), (fine_today & (m['like'] < M['today']['like'] - .1)).sum(), (fine_today & (m['like'] > M['today']['like'] + .1)).sum(), 100 * np.median(m['off'][lost]), 100 * np.median(m['off'][real])))
light = z['light'].min(0)
dark = e & (np.median(q.cells(arm('today')), -1) < 60)
if dark.sum() >= 40:
    order = np.argsort(np.where(dark, z['top'], np.inf).ravel())[:40]
    print('  flat dark squares: light %.0f DN, sharpest plane %.1f times its noise' % (np.median(np.median(q.cells(arm('today')), -1).ravel()[order]), np.median(z['top'].ravel()[order])))
    for a in names:
        v = M[a]['fine'].ravel()[order]
        t = M['today']['fine'].ravel()[order]
        print('     %-15s fine structure %.2f DN; over today %.2f in the middle, most %.2f' % (a, np.median(v), np.median(v / t), (v / t).max()))
g = arm('today')
soft = P.gb(g, 6.)
lab, n = nd.label((soft < 8) & (np.pad(np.ones((q.H - 2 * OFF - 512, q.W - 2 * OFF - 512), bool), OFF + 256)))
size = nd.sum(np.ones_like(lab), lab, range(1, n + 1)) if n else []
if n and max(size) > 20000:
    ground = lab == 1 + int(np.argmax(size))
    d = nd.distance_transform_edt(ground)
    print('  ground: %d px' % ground.sum())
    for a in names:
        if 'no clamp' in a:
            continue
        worst = []
        for c in range(3):
            diff = arm(a, c) - arm('today', c)
            worst += [abs(float(diff[ground & (d > lo) & (d <= hi)].mean())) for lo, hi in ((0, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 9e9)) if (ground & (d > lo) & (d <= hi)).sum() > 500]
        print('     %-15s worst ring %.3f DN' % (a, max(worst)))
else:
    print('  ground: none in this window (largest connected piece %d px)' % (max(size) if n else 0))
pl = json.loads((f / 'places.json').read_text())
print('  %-16s %5s %5s  ' % ('place', 'plane', 'slope') + ' '.join('%-18s' % a for a in names))
for g in pl:
    i, j = g['i'], g['j']
    print('  %4d,%4d %-5s %5d  %.2f   ' % (g['x'], g['y'], g['pool'], g['plane'], M['today']['slope'][i, j]) + ' '.join('%.2f/%.2f%-9s' % (M[a]['share'][i, j], M[a]['like'][i, j], ' back' if back[a][i, j] else '') for a in names))
if name == 'dragonfly':
    p102 = q.green(102)
    w0, h0 = 2960 - q.x0, None
    for y in (3570, 3576):
        s = np.s_[y - q.y0 - 16:y - q.y0 + 16, w0 - 16:w0 + 16]
        r = P.wide_band(p102)[s].ravel()
        for a in names:
            b = P.wide_band(arm(a))[s].ravel()
            fin = arm('finished ' + a)
            fb = P.wide_band(fin * 14848)[s].ravel() if fin is not None else None
            print('  wing %d %-15s share %.2f slope %.2f alike %.2f%s' % (y, a, P.scale(b) / P.scale(r), P.slope(b, r), P.like(b, r), '' if fb is None else ' | finished: share %.2f slope %.2f alike %.2f' % (P.scale(fb) / P.scale(r), P.slope(fb, r), P.like(fb, r))))
np.savez(f / 'arms.npz', **{slug(a) + '-' + k: v for a, m in M.items() for k, v in m.items()})
