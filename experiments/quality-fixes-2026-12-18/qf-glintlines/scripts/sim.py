"""The guard in numpy on the site luma: how much of the merge's line each arm keeps, and what the glints lose."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from gl import *
hat = lambda x, r=2: x-cv2.morphologyEx(x.astype(F), cv2.MORPH_OPEN, np.ones((2*r+1,)*2, np.uint8), borderType=cv2.BORDER_REPLICATE)
def pits():
    w = W('scarab'); a = np.load('G:/strehl-work/tb3-window/fin/first/scarab/pit-cure.merge.npy', mmap_mode='r'); print(a.shape); return a
class Arm:
    def __init__(s, l, ring, R):
        s.l, s.ring, s.R = l, ring, R; m = l.m; box_, big_ = box, big
        c = np.where(l.den > 0, l.ask*l.held, 0)*np.clip((2.5-box(l.g, R+2)/np.maximum(box(m, R+2), 1e-6))/.5, 0, 1); s.core = c.astype(F); s.mask = np.where(l.den > 0, box(big(s.core, R), R//2), 0); s.k = big(s.core, 1)
    def draw(s, guard=None):
        l = s.l; m = l.m; mask = s.mask*(1-guard) if guard is not None else s.mask
        if s.ring == 'layer': t = l.g
        else: e = blur(m-l.g, .5); t = np.where(s.k >= 1, l.g, s.k*l.g+(1-s.k)*(m-np.maximum(e, 0)))
        return m+mask*(t-m)
def guard(l, z, a=.25, b=.5, near=1, grow_=2, soft=1, key='m2_5'):
    t = np.minimum(l.hm, z[key]); h = big(l.hg, near); s = np.clip(((t-h)/np.maximum(t, 1e-3)-a)/(b-a), 0, 1); s = np.where(t > 0, s, 0).astype(F); return box(big(s, grow_), soft), s
def share(p, m, i, j, r=3): hp = lambda q: (lambda c: c-blur(c, .75))(q[j-16:j+17, i-16:i+17])[16-r:17+r, 16-r:17+r]; o = hp(m); return float((hp(p)*o).sum()/(o*o).sum())
if __name__ == '__main__':
    for n in ('dragonfly', 'beetle', 'scarab'):
        l = Layer(n); z = np.load(ME/f'stack/{n}-hat.npz'); l.hm, l.hg = hat(l.m), hat(l.g)
        for near in (0, 1, 2):
            for a, b in ((.1, .3), (.25, .5)):
                g, s = guard(l, z, a, b, near)
                for ring, R in (('lowpass', 4), ('layer', 8)):
                    A = Arm(l, ring, R); p, q = A.draw(), A.draw(g); r = []
                    for P in PLACES[n]:
                        i, j = map(int, l.w.site(*P))
                        if n == 'scarab': c = np.s_[max(j-6, 0):j+7, i-6:i+7]; r.append('%.3f' % (q[c].sum()/p[c].sum()))
                        else: r.append('%.2f>%.2f' % (share(p, l.m, i, j), share(q, l.m, i, j)))
                    print(n, 'near', near, (a, b), ring, R, r, 'guarded share of mask %.3f' % float((A.mask*g).sum()/A.mask.sum()), flush=True)
