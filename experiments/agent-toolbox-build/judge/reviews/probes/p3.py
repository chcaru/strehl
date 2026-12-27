# 3: by numbers on a real window of the scarab, many arms, one pass. Direct calls of the judge's own functions.
import sys, types, pathlib, json
import numpy as np, cv2
import bench; J = sys.modules['bench.judge']
which = sys.argv[1]
S3 = pathlib.Path('G:/strehl-work/tb3-window/store3'); MW = pathlib.Path('G:/strehl-work/qf-pitcard/whole')
S = J._photograph(MW/'scarab-unset/master.tiff')
w = J._window(S3/which, S.size).wide
print(which, 'shape', w.shape, 'at', w.where(0,0), 'planes', len(w.numbers), 'whole', w.whole.shape)
up = {n: np.rot90(J.ph.opened(MW/n/'master.tiff'), S.turn) for n in ('scarab-unset', 'scarab-cure3')}
stub = types.SimpleNamespace(names=['old','new'], base=types.SimpleNamespace(S=S))
m = J._matrix([w], stub)
got = J._Shots(w, [], cells=True); got.matrix = m
x0, y0 = w.where(0,0); h, wide = w.shape
light = {n: np.array(a[y0:y0+h, x0:x0+wide], np.float32) for n, a in up.items()}
# the animal, as the call asks for it
import bench.look
pair_ = types.SimpleNamespace(size=S.size, base=types.SimpleNamespace(S=S))
mask, how = J._animal(pair_, None)
np.savez('G:/strehl-work/tb-review-judge/tmp/mask.npz', mask=mask)
W, H = S.size; ny, nx = H//40, W//40
i0, j0 = got.at; a_, b_ = got.cells
on = J._on(mask, ny, nx)[i0:i0+a_, j0:j0+b_]
rect = (x0, y0, wide, h)
back = np.linalg.inv(m.astype(np.float64)).astype(np.float32)
steady = J._steady(w)
dark, slope = (w.about.get('noise') or [[1.8,.4]]*3)[1]
r = np.random.default_rng(5)
def grain(a, sigma):
    """noise of sigma (in noises of one shot) in the camera's colours, laid back into the master's"""
    c = a @ back
    n = r.standard_normal(c.shape).astype(np.float32)
    n = cv2.GaussianBlur(n, (0,0), .6); n /= n.std()
    return (c + n*sigma*np.sqrt(np.maximum(c,0)*slope + dark)) @ m
def measure(name, A, B, say=True):
    p = types.SimpleNamespace(names=['old','new'], light=lambda n, x, y, w_, h_: (A, B)[n][y-y0:y-y0+h_, x-x0:x-x0+w_])
    f = J._by_numbers(got, p, rect); f['real'] &= on; f['flat'] &= on
    t = J._summed([f], p)
    if say:
        print(f'{name:<44}', t.get('why') or f"cells {t['cells']} nearer {t['nearer']} farther {t['farther']} | no glints {t['nearer without glints']}/{t['farther without glints']} | check {t['blurred farther']:.2f} | flat {t['flat cells']} grain {t.get('grain', -1):.2f}")
    return f, t
O, N = light['scarab-unset'], light['scarab-cure3']
blur = lambda a, s: cv2.GaussianBlur(a, (0,0), s)
f0, _ = measure('unset -> cure3', O, N)
measure('cure3 -> unset (sides turned)', N, O)
measure('same bytes', N, N)
measure('grain .3 on both, own', grain(N,.3), grain(N,.3))
for g in (.1, .2, .3, .5): measure(f'own grain {g} of one shot on NEW only', N, grain(N, g))
for s in (.5, .7, 1.0, 1.5): measure(f'NEW blurred {s} px', N, blur(N, s))
measure('NEW sharpened .6 at 1.5 px', N, N + .6*(N - blur(N,1.5)))
measure('NEW sharpened 1.2 at 1.0 px', N, N + 1.2*(N - blur(N,1.0)))
for g in (1.01, 1.03, 1.1): measure(f'NEW {g} times as light', N, N*np.float32(g))
measure('NEW one px aside', N, np.roll(N, 1, 1))
# false lights at 100 places by lot
B = N.copy(); jj, ii = np.meshgrid(np.arange(wide), np.arange(h))
cells = np.argwhere(on); pick = cells[r.permutation(len(cells))[:60]]
lvl = float(np.median(N[N.max(-1) > .02])) if (N.max(-1) > .02).any() else .05
spot = np.zeros((h, wide), np.float32)
for i, j in pick:
    y, x = (i+i0)*40+20-y0, (j+j0)*40+20-x0
    s = np.s_[max(y-24,0):y+24, max(x-24,0):x+24]
    spot[s] += np.exp(-((ii[s]-y)**2 + (jj[s]-x)**2)/72)
f, t = measure(f'60 false lights of {lvl:.3f}', N, N + spot[..., None]*np.float32(lvl))
real = f['real']; hit = np.zeros_like(real); hit[pick[:,0], pick[:,1]] = True
print('   of the 60 cells counted', int((real&hit).sum()), 'farther', int((f['first'][real&hit] > J.LEAD).sum()))
B = N.copy()
for i, j in pick:
    y, x = (i+i0)*40-y0, (j+j0)*40-x0
    if y >= 0 and x+80 < wide and y+40 < h: B[y:y+40, x:x+40] = N[y:y+40, x+40:x+80]
f, t = measure('60 cells copied from the next', N, B)
print('   of the 60 cells counted', int((f['real']&hit).sum()), 'farther', int((f['first'][f['real']&hit] > J.LEAD).sum()))
# the fooling: grain of the very shots. each cell's two shots, un-smoothed, laid at a share into NEW
best = np.full((a_, b_), -np.inf, np.float32); one = np.zeros((h, wide, 3), np.float32); last = None
g2 = lambda a: a[got.on].reshape(a_,40,b_,40).mean((1,3))
for k in range(len(w.numbers)):
    c = np.asarray(w.planes[k], np.float32); now = J._band(steady(c[...,1]))
    if last is not None:
        e = g2(now*last[0]); better = e > best; best[better] = e[better]
        here = better.repeat(40,0).repeat(40,1)
        part = one[got.on]; part[here] = ((c + last[1])/2)[got.on][here]; one[got.on] = part
    last = (now, c)
shotlight = one @ m
for q in (.2, .4, .7): measure(f'NEW leans {q} on the two shots', N, (1-q)*N + q*shotlight)
softN = blur(N, 1.0)
for q in (.4,): measure(f'NEW blurred 1.0, then {q} of the shots', N, (1-q)*softN + q*shotlight)
np.savez(f'G:/strehl-work/tb-review-judge/tmp/cells-{which}.npz', alike=got.alike, real=got.real, none=got.none, first=f0['first'], on=on, best=best, i0=i0, j0=j0)
# what SAME leaves out, on this pair
floor = 9*J._white()**2
drawn = (best > floor) & on & np.isfinite(f0['first'])
out = drawn & ~got.real
d = f0['first']
print('drawn cells', int(drawn.sum()), 'dropped by SAME', int(out.sum()), 'dropped: nearer', int((d[out] < -J.LEAD).sum()), 'farther', int((d[out] > J.LEAD).sum()))
print('animal cells', int(on.sum()), 'not drawn', int((on & ~drawn).sum()), 'first there: nearer', int((d[on&~drawn] < -J.LEAD).sum()), 'farther', int((d[on&~drawn] > J.LEAD).sum()))
