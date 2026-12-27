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

# a figure of grain that needs no empty cells: the fine drawing (0.8 less 2.5 px, in noises) that a picture has and neither of its two shots explains
def left(X):
    v = J._band(steady((X@back)[...,1]))[got.on].reshape(a_,40,b_,40).swapaxes(1,2).reshape(a_,b_,-1)
    s = [J._band(z)[got.on].reshape(a_,40,b_,40).swapaxes(1,2).reshape(a_,b_,-1) for z in (got.first, got.second)]
    A11=(s[0]**2).mean(-1); A22=(s[1]**2).mean(-1); A12=(s[0]*s[1]).mean(-1); y1=(v*s[0]).mean(-1); y2=(v*s[1]).mean(-1)
    D=np.maximum(A11*A22-A12**2,1e-9); p=(y1*A22-y2*A12)/D; q=(y2*A11-y1*A12)/D
    return np.sqrt(np.maximum(((v-p[...,None]*s[0]-q[...,None]*s[1])**2).mean(-1),0))
f, _ = measure('', N, N, say=False); real = f['real']
low = real & (sh_ <= np.quantile(sh_[real], .25)) if False else real
base = left(N)
calm = real & (base <= np.quantile(base[real], .25))
def told(nm, X, B=base): r_ = left(X)/np.maximum(B,1e-6); print(f'{nm:<34} what no shot explains, over the first: all cells {np.median(r_[real]):.2f}, calmest quarter {np.median(r_[calm]):.2f}')
told('own grain .2', grain(N,.2)); told('own grain .5', grain(N,.5)); told('blurred .7', blur(N,.7)); told('old -> cure', N, left(O))
