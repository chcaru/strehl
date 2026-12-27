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
stub = types.SimpleNamespace(names=['old','new'], base=types.SimpleNamespace(S=S), masters=(S, J._photograph(MW/NEW/'master.tiff')))
m = J._matrix([w], stub)
got = J._Shots(w, [], cells=True); got.matrix = m
x0, y0 = w.where(0,0); h, wide = w.shape
light = {n: np.array(a[y0:y0+h, x0:x0+wide], np.float32) for n, a in up.items()}
# the animal, as the call asks for it
import bench.look
pair_ = types.SimpleNamespace(size=S.size, base=types.SimpleNamespace(S=S), masters=(S, J._photograph(MW/NEW/'master.tiff')))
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

def say(name, A, B, wins=None):
    p = types.SimpleNamespace(names=['old','new'], light=lambda n, x, y, w_, h_: (A, B)[n][y-y0:y-y0+h_, x-x0:x-x0+w_])
    f = J._by_numbers(got, p, rect); f['real'] &= on; f['flat'] &= on
    t = J._summed([f], p)
    r_ = f['real']; d = f['first'][r_]; near, far = int((d < -J.LEAD).sum()), int((d > J.LEAD).sum())
    print(f"{name:<46} {'WITHHELD' if 'why' in t else 'GIVEN   '} true counts nearer {near:>5} farther {far:>5} of {len(d)} | control old {t['slight blur'][0]} new {t['slight blur'][1]} drawn {t['drawn'][0]:.2f} {t['drawn'][1]:.2f}" + ('   <<< WRONG WAY GIVEN' if 'why' not in t and near > far else ''), flush=True)
    return f, t
blur = lambda a, s: cv2.GaussianBlur(a, (0,0), s)
def power(X, s):                                             # its drawing finer than 6 px, s times as strong
    lo = blur(X, 6.); return np.maximum(lo + np.float32(s)*(X - lo), 0)
O, N = light[OLD], light[NEW]
say('today -> cure', O, N)
for nm, X in ((OLD, O), (NEW, N)):
    for s in (.4, .7, 1.0): say(f'{nm} -> itself blurred {s}', X, blur(X, s))
for k in (.9, .95, 1.0, 1.02, 1.05, 1.1, 1.2):
    X = power(N, k)
    for s in (.4, .7, 1.0): say(f'cure drawn {k} -> itself blurred {s}', X, blur(X, s))
for k in (.95, 1.05, 1.1, 1.2): say(f'cure -> cure drawn {k}', N, power(N, k))
# what the excess is: per cell in bands, the part of the picture that goes with the shots (gain, free of the shots' noise: the two shots' own cross power below) and the part that does not
def bands(X):
    v = steady((X@back)[...,1]); return [v - blur(v,.8), blur(v,.8)-blur(v,1.6), blur(v,1.6)-blur(v,3.2), blur(v,3.2)-blur(v,6.4)]
f, _ = say('(again)', N, N); R_ = f['real']
g2 = lambda a: a[got.on].reshape(a_,40,b_,40).mean((1,3))[R_]
s1, s2 = got.first, got.second                              # smoothed by 1.2 px already: so are the pictures below
bb = lambda v: [v - blur(v,1.5), blur(v,1.5)-blur(v,3.), blur(v,3.)-blur(v,6.)]
sm = lambda X: J._blur(steady((X@back)[...,1]), 1.2)
B1, B2 = bb(s1), bb(s2)
own = np.ascontiguousarray(w.whole) @ m
for nm, X in ((OLD, O), (NEW, N), ('own merge, not finished', own)):
    P = bb(sm(X)); out = []
    for q in range(3):
        c12, x1, x2, xx = (float(np.median(z)) for z in (g2(B1[q]*B2[q]), g2(P[q]*B1[q]), g2(P[q]*B2[q]), g2(P[q]**2)))
        G = .5*(g2(P[q]*B1[q])+g2(P[q]*B2[q]))/np.maximum(g2(B1[q]*B2[q]),1e-6); C = (.5*(g2(P[q]*B1[q])+g2(P[q]*B2[q])))**2/np.maximum(g2(B1[q]*B2[q])*g2(P[q]**2),1e-6)
        out.append(f'{np.median(G):.2f} and {1-np.median(C):.2f}')
    print(f'{nm:<28} strength of what goes with the shots, and share of its power that goes with no shot, fine/middle/coarse: ', ' | '.join(out))
