# is the cure's gain grain? 1: how much grain each has in dark plain cells, beside one shot. 2: at the reader's places, how the difference is spread over sizes, beside true grain.
import sys, types, pathlib, json
import numpy as np, cv2
import bench; J = sys.modules['bench.judge']
from bench import judge
R = pathlib.Path('G:/strehl-work/tb-review-judge'); S3 = pathlib.Path('G:/strehl-work/tb3-window/store3'); MW = pathlib.Path('G:/strehl-work/qf-pitcard/whole')
S = J._photograph(MW/'scarab-unset/master.tiff'); T = J._photograph(MW/'scarab-cure3/master.tiff')
mask, _ = J._animal(types.SimpleNamespace(size=S.size, base=types.SimpleNamespace(S=S)), None)
blur = lambda a, s: cv2.GaussianBlur(a, (0,0), s)
names = ['scarab', '300be2a2eb35247acef07706', '0d51e8906c6fe35784abf9c0']
W_, H_ = S.size; plain = np.zeros((H_//40, W_//40), bool); N_ = J._on(mask, *plain.shape)
for n in names:
    w = J._window(S3/n, S.size).wide; m = J._matrix([w], types.SimpleNamespace(names=['a','b'], base=types.SimpleNamespace(S=S), masters=(S,T))); back = np.linalg.inv(m.astype(float)).astype(np.float32)
    x0, y0 = w.where(0,0); h, wd = w.shape; st = J._steady(w)
    pic = [st((np.array(np.rot90(J.ph.opened(q.master), S.turn)[y0:y0+h, x0:x0+wd], np.float32) @ back)[...,1]) for q in (S, T)]
    lin = np.array(np.rot90(J.ph.opened(S.master), S.turn)[y0:y0+h, x0:x0+wd], np.float32).mean(-1)
    i0, j0 = -(-y0//40), -(-x0//40); ny, nx = (y0+h)//40-i0, (x0+wd)//40-j0; on = np.s_[i0*40-y0:(i0+ny)*40-y0, j0*40-x0:(j0+nx)*40-x0]
    g = lambda a: a[on].reshape(ny,40,nx,40).mean((1,3)); lv = g(lin)
    an = N_[i0:i0+ny, j0:j0+nx]; mid = g(J._band(blur(pic[0],1.5))**2)+g(J._band(blur(pic[1],1.5))**2)
    dark = an & (lv <= np.quantile(lv[an], 1/2)); pl = dark & (mid <= np.quantile(mid[dark], .3)); plain[i0:i0+ny, j0:j0+nx] |= pl
    hp = lambda v: np.sqrt(g((v-blur(v,.7))**2)); a, b = hp(pic[0]), hp(pic[1])
    # one plane of the middle, its green: noise is 1 by the bend; the same high pass of white noise
    z = np.random.default_rng(1).standard_normal((400,400)).astype(np.float32); one = float(np.sqrt(((z-blur(z,.7))**2).mean()))
    print(f'{n[:8]} dark plain cells {int(pl.sum())}: finest drawing (under 1 px), of one shot\'s own noise: today {np.median(a[pl])/one:.3f}, cure {np.median(b[pl])/one:.3f}, median ratio {np.median(b[pl]/a[pl]):.2f}, worst tenth {np.quantile(b[pl]/a[pl],.9):.2f}')
np.save(R/'tmp/plain.npy', plain); print('plain cells in all', int(plain.sum()))
d = judge(R/'d/n1'); key, cuts = d._open(); said = {q['n']: q for q in d.counts.rows if q['n']}
def spread(a, b, s=2):
    A, B = (J._shown(J._middle(c,90), J._Codes, s, None, None).astype(np.float32) for c in (a, b)); q = B-A
    p = [((q-blur(q,.8))**2).mean(), ((blur(q,.8)-blur(q,2.))**2).mean(), ((blur(q,2.)-0)**2).mean()]; t = max(sum(p),1e-9); return np.sqrt((q**2).mean()), [round(float(v/t),2) for v in p]
for kind in ('by lot','flat dark','largest'):
    for n, q in sorted(said.items()):
        if q['kind'] == kind and not q['check']:
            r, p = spread(cuts[f'{n}-0'], cuts[f'{n}-1']); print(f'{kind:<9} card {n:<3} {q["new is"]:<7} parts by {r:5.2f} of 255 (rms, 2 stops up); share under 1 px, 1 to 2 px, wider: {p}')
# true grain for comparison, as the call makes it: white noise softened .35
z = blur(np.random.default_rng(2).standard_normal((90,90,3)).astype(np.float32), .35); p = [((z-blur(z,.8))**2).mean(), ((blur(z,.8)-blur(z,2.))**2).mean(), (blur(z,2.)**2).mean()]; print('grain itself', [round(float(v/sum(p)),2) for v in p])
