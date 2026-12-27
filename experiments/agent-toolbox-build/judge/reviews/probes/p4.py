# 3: by numbers on a real window of the scarab, many arms, one pass. Direct calls of the judge's own functions.
import sys, types, pathlib, json
import numpy as np, cv2
import bench; J = sys.modules['bench.judge']
which = sys.argv[1]; OLD = sys.argv[2]; NEW = sys.argv[3]
S3 = pathlib.Path('G:/strehl-work/tb3-window/store3'); MW = pathlib.Path('G:/strehl-work/qf-pitcard/whole')
S = J._photograph(MW/OLD/'master.tiff')
w = J._window(S3/which, S.size).wide
print(which, 'shape', w.shape, 'at', w.where(0,0), 'planes', len(w.numbers), 'whole', w.whole.shape)
up = {n: np.rot90(J.ph.opened(MW/n/'master.tiff'), S.turn) for n in (OLD, NEW)}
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
O, N = light[OLD], light[NEW]
blur = lambda a, s: cv2.GaussianBlur(a, (0,0), s)

own = np.ascontiguousarray(w.whole) @ m
for nm, X in ((OLD, O), (NEW, N), ('the window own merge, not finished', own)):
    for s in (.5, .7, 1.0): f, t_ = measure(f'{nm}: blurred {s}', X, blur(X, s))
# how sharp each is beside the two shots: fine drawing (0.8-2.5) in noises, median over real cells
sh = np.sqrt((J._band((got.first+got.second)/2)[got.on].reshape(a_,40,b_,40)**2).mean((1,3)))
for nm, X in ((OLD, O), (NEW, N), ('own merge', own), ('NEW blurred .7', blur(N,.7))):
    f, _ = measure('', X, X, say=False)
    g = np.sqrt((J._band(J._blur(steady((X@back)[...,1]),1.2))[got.on].reshape(a_,40,b_,40)**2).mean((1,3)))
    print(f'{nm:<40} fine drawing over that of the mean of its two shots, median {np.median((g/sh)[f["real"]]):.2f}')
# by strength of the drawing: where is the blurred one nearer
f, _ = measure('', N, blur(N,.7), say=False); d = f['first']; R_ = f['real']
qs = np.quantile(best[R_] if 'best' in globals() else sh[R_], (0,.25,.5,.75,1)) if False else np.quantile(sh[R_], (0,.25,.5,.75,1))
for k in range(4):
    z = R_ & (sh >= qs[k]) & (sh <= qs[k+1]); print(f'  quarter {k+1} of drawing: nearer {int((d[z]<-J.LEAD).sum())} farther {int((d[z]>J.LEAD).sum())} of {int(z.sum())}')
