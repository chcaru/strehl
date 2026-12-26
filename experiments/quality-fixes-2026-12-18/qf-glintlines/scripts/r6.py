import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r5 import *
from scipy import ndimage as nd
def near_count(a, r): return nd.uniform_filter(a.astype(F), 2*r+1, mode='constant')*(2*r+1)**2
def v6(s, hold=.12, loose=.25, need=5, more=.2, r=2, soft=1, reach=2):
    """a site counts as a line when the merge holds the own witness's light within `hold`, or within `loose` along `need` or more sites round it"""
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'], w['nearc']; dmo, dmn, dlo, dln = (dist(a, N).max(0) for a, N in ((s.m, o), (s.m, n_), (s.g, o), (s.g, n_)))
    f = lambda a, d, h: np.where(a, np.clip(2-d/h, 0, 1), 0)
    ho, hn = f(own, dmo, hold), f(near, dmn, hold); fo, fn = (np.where(a, np.clip((l-m)/more, 0, 1), 0) for a, l, m in ((own, dlo, dmo), (near, dln, dmn)))
    line = np.where((s.hm > 0) & own, f(own, dmo, loose/2)*fo, 0); sup = np.clip(near_count(line, r)-need+1, 0, 1) if need else 1
    q = np.maximum(np.where((s.hm > 0) & own, ho*fo, 0), line*sup).astype(F); h = np.maximum.reduce([ho, hn, fo, fn, line*sup]); return box((big(q, reach)*h).astype(F), soft)
if __name__ == '__main__':
    F_ = {'g1': v1}
    for lo in (.3, .4, .5): 
        for nd_ in (0, 2, 3, 4): F_[f'lo{lo} n{nd_}'] = lambda s, lo=lo, nd_=nd_: v6(s, loose=lo, need=nd_)
    for hd in (.12, .16, .2): F_[f'h{hd}'] = lambda s, hd=hd: v5(s, hold=hd)
    s = R2('dragonfly'); t = s.pic('today', None)[0]; ref = fine(s.m[1]); i, j = map(int, s.l.w.site(2398, 4743)); b = np.s_[j-3:j+4, i-3:i+4]; base = None
    for k, f in F_.items():
        p = s.pic('today', f(s))[0]; v = float(np.maximum(p[1][b]-t[1][b], 0).mean()); base = base or v; fp = fine(p[1]); o = []
        for q in ((1820, 5552), (3155, 4707), (3274, 3108)): x, y = map(int, s.l.w.site(*q)); c = np.s_[y-4:y+5, x-4:x+5]; o.append(float((fp[c]*ref[c]).sum()/(ref[c]**2).sum()))
        print(f'{k:10s} blob {v/base:.2f} | hair {o[0]:.2f} ridge {o[1]:.2f} glint {o[2]:.2f}', flush=True)
