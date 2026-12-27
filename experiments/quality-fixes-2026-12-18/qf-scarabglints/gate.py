"""The four checks that let the mix go on, set by the root AFTER `lie` had refused the new master (part 10 of the record): python -B gate.py <new master.tiff>
Written and committed before the new master was asked. Here are A to C; D, the record and the px that are no number, are `named` and `numbers` in mix-whole.py.
A  no shift against the cure's master: the three windows and 12 places by lot, 128 px wide, each within 0.03 px. The lot: seed 20261227; squares wholly on the animal, 32 px
   or more from the mask, outside the windows, 512 px apart, their middle green between .005 and .6, with more drawing than half of all such squares. Control: the new master
   moved by 0.1 px along x must read .07 to .13 along x there. A place where it does not is dropped and counted. At least one window and 8 places must be left.
B  the merge of the windows away from glints: px over 24 px from any px that the mask touches, 99 % within 0.0005 of the window's fold with both switches, on each
   window. Controls, over the line on each: the master moved by 0.1 px; the cure's master.
C  `whole` is in it: squares with a net over 1 % of the light, on finished light (finished-nets.py). The three windows' counts are taken together, for two of them hardly have a
   net to count; each is told too. At most twice the folds with `whole`, at most a third of those with `on` alone; and `on` alone at least three times `whole`."""
from base import *
import importlib
import tifffile
import mask as M
NETS = importlib.import_module('finished-nets')
NAMES, LINE, FAR, STEP, SEED = ('scarab-1', 'scarab-2', 'scarab-3'), 5e-4, 24, 128, 20261227


class Fails(Exception):
    pass


def shift(p, q):
    """The move of q against p in px, x and y, by least squares over the light's own slopes. As in pair.py."""
    p, q = (np.sqrt(np.maximum(v[..., 1], 0)) for v in (p, q)); gy, gx = np.gradient((p + q) / 2); t = p - q
    A = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]], float); return np.linalg.solve(A, [(gx * t).sum(), (gy * t).sum()])


def moved(v, by=.1):
    f = np.fft.rfftfreq(v.shape[1]).astype(np.float32); return np.stack([np.fft.irfft(np.fft.rfft(v[..., k], axis=1) * np.exp(-2j * np.pi * f * by), n=v.shape[1], axis=1).astype(np.float32) for k in range(3)], -1)


def touched(on, cure, rows=512):
    """Which px the mask touches, and the root of the cure's green, both upright; strip by strip."""
    P, C = (tifffile.memmap(f, mode='r') for f in (on, cure)); t, g = np.zeros(C.shape[:2], bool), np.zeros(C.shape[:2], np.float16)
    for y in range(0, len(C), rows):
        a, b = max(0, y - M.REACH), min(len(C), y + rows + M.REACH); c = np.array(C[a:b]); s = np.s_[y - a:min(y + rows, len(C)) - a]
        t[y:y + rows] = (M.rule(np.array(P[a:b]), c) > 0)[s]; g[y:y + rows] = np.sqrt(np.maximum(c[s][..., 1], 0))
    return np.rot90(t), np.rot90(g)


def lot(t, g):
    """The 12 places: upright x, y of their corners."""
    line = cv2.imread(str(HERE.parents[2] / 'finishes/green-scarab-a2/chosen/outline.png'), 0) > 127; near = cv2.dilate(np.ascontiguousarray(t).astype(np.uint8), M.disc(32)) > 0
    for n in NAMES:
        w = arms.place(n, 256); (x, y), (h, wd) = w.where(0, 0), w.shape; near[y:y + h, x:x + wd] = True
    all_ = []
    for y in range(STEP, t.shape[0] - 2 * STEP, STEP):
        for x in range(STEP, t.shape[1] - 2 * STEP, STEP):
            s = np.s_[y:y + STEP, x:x + STEP]
            if line[s].all() and not near[s].any():
                v = g[s].astype(np.float32)
                if .005 < float(np.median(v)) ** 2 < .6: all_.append((float((blur(v, .8) - blur(v, 3.2)).std()), x, y))
    half = np.median([a[0] for a in all_]); some = [a[1:] for a in all_ if a[0] > half]; out = []
    for i in np.random.default_rng(SEED).permutation(len(some)):
        if len(out) < 12 and all(np.hypot(some[i][0] - x, some[i][1] - y) >= 512 for x, y in out): out.append(some[i])
    print(f'   {len(all_)} squares of {STEP} px qualify, {len(some)} have more drawing than the middle one, {len(out)} drawn by lot'); return out


def a(on, cure, t, g):
    bad, left, gone, most = [], [0, 0], 0, 0.
    for n, (x, y, h, w) in [(n, (*(np.array(arms.place(n, 256).where(0, 0)) + 256), *(np.array(arms.place(n, 256).shape) - 512))) for n in NAMES] + [('by lot', (x, y, STEP, STEP)) for x, y in lot(t, g)]:
        x, y, h, w = (int(v) for v in (x, y, h, w)); i = np.s_[:, 64:-64]; p, c = strip(on, y, x - 64, h, w + 128), strip(cure, y, x - 64, h, w + 128); is_, by = shift(c[i], p[i]), shift(c[i], moved(p)[i]); reads = .07 <= by[0] <= .13
        print(f'   {n:<9} {x},{y} {w}x{h}: {is_[0]:+.4f}, {is_[1]:+.4f} px; moved by 0.1 px it reads {by[0]:+.4f}{"" if reads else "  DROPPED: the control does not read"}', flush=True)
        if not reads: gone += 1; continue
        left[n == 'by lot'] += 1; far = float(np.hypot(*is_)); most = max(most, far); bad += [f'{n} {x},{y}: {far:.3f}'] if far > .03 else []
    print(f'A: {left[0]} windows and {left[1]} places by lot, {gone} dropped; the farthest {most:.4f} px')
    if bad or left[0] < 1 or left[1] < 8: raise Fails('A, a shift: ' + ('; '.join(bad) or 'too few places are left'))


def b(on, cure, t):
    bad = []
    for n in NAMES:
        w = arms.place(n, 256); x0, y0 = w.where(0, 0); h, wd = w.shape; c = np.s_[256:-256, 256:-256]; f = np.load(G / 'out' / f'both2-{n}.npy', mmap_mode='r')[c]; p = strip(on, y0 + 256, x0 + 192, h - 512, wd - 384)
        far = (cv2.distanceTransform((~t[y0:y0 + h, x0:x0 + wd]).astype(np.uint8), cv2.DIST_L2, 5) > FAR)[c]; s = far[::3, ::3]; off = {}
        for what, q in (('the new master', p[:, 64:-64]), ('moved by 0.1 px', moved(p)[:, 64:-64]), ('the cure', strip(cure, y0 + 256, x0 + 256, h - 512, wd - 512))):
            d = np.abs(q - f); v = d[::3, ::3][s]; off[what] = np.quantile(v, .99); print(f'   {n} {what:<16} 99 % {off[what]:.6f}, 99.9 % {np.quantile(v, .999):.6f}, middle {np.median(v):.6f}, most {d[far].max():.4f}' + (f'  ({far.mean():.1%} of the px)' if what.startswith('the new') else ''), flush=True)
        bad += ([f'{n}: {off["the new master"]:.6f}'] if not off['the new master'] <= LINE else []) + [f'{n}: the control "{k}" is under the line' for k in ('moved by 0.1 px', 'the cure') if off[k] <= LINE]
    print('B: ' + ('over the line' if bad else f'99 % within {LINE} on all three windows'))
    if bad: raise Fails('B, not the windows\' merge away from glints: ' + '; '.join(bad))


def c(on):
    all_ = {}
    for n in NAMES:
        all_[n] = NETS.at(n, on); print(f'   {n}', all_[n], flush=True)
    m, o, w = (sum(v[k][0] for v in all_.values()) for k in ('master', 'on', 'whole')); print(f'C: the new master {m}, the folds with `whole` {w}, with `on` alone {o}')
    if o < 3 * w: raise Fails('C proves nothing: the measure does not tell `on` from `whole`')
    if m > 2 * w or 3 * m > o: raise Fails(f'C, the net: {m} squares, against {w} with `whole` and {o} without')


def ask(on, cure=MASTER['cure']):
    """All three are asked, whatever the first says. Gives the reasons against it."""
    t, g = touched(on, cure); why = []
    for f, more in ((a, (cure, t, g)), (b, (cure, t)), (c, ())):
        try: f(on, *more)
        except Fails as e: why.append(str(e)); print('   FAILS ->', e, flush=True)
    return why


if __name__ == '__main__':
    print('->', ask(sys.argv[1]) or 'A, B and C hold')
