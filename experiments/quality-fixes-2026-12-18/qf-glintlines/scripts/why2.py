"""Which shots vouch: at the worse places and at the ones to keep."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from why import *
C = {n: terms(S[n]) for n in S}
keep = [('dragonfly', 1820, 5552), ('dragonfly', 3155, 4707), ('dragonfly', 3274, 3108), ('beetle', 5294, 3247), ('scarab', 4869, 4976), ('dragonfly', 2398, 4743)]
rows = [('WORSE %d' % n, K[str(n)]['window'], K[str(n)]['x'], K[str(n)]['y'], K[str(n)]['shots']) for n in worse]+[('KEEP', *k, '') for k in keep]
for lab, n, x, y, sh in rows:
    s = S[n]; T = C[n]; i, j = map(int, s.l.w.site(x, y)); W_ = np.s_[j-6:j+7, i-6:i+7]; R = (T['g'] if lab != 'KEEP' or (x, y) != (2398, 4743) else np.ones_like(T['g']))[W_]*np.abs(T['m'][W_]-T['l'][W_]); ws = R/R.sum()
    def q(a): v = a[W_].ravel(); o = np.argsort(v); c = np.cumsum(ws.ravel()[o]); return [int(v[o][np.searchsorted(c, p)]) for p in (.1, .5, .9)]
    up = ws[(T['m'] > T['l'])[W_]].sum(); print(lab, n, x, y, 'shots', sh, '| own shot 10/50/90 %', q(s.w['ownk']), 'near shot', q(s.w['neark']), '| change where the merge is brighter %.2f' % up, 'and layer nearer %.2f' % ws[(T['dln'] < T['dmn'])[W_]].sum(), flush=True)
def v19(s, slack=0., only=False):
    T = C[s.n]; w = s.w; near = w['near'] > 0; ok = np.where(near, np.clip((T['dln']-T['dmn']+slack)/.2, 0, 1), 0); h = np.maximum(ok if only else np.maximum(np.minimum(T['n2'], ok), T['n1']), T['q']); return box((big(T['q'].astype(F), 2)*h).astype(F), 1)*np.where(near, np.clip(2-T['ov'], 0, 1), 0)
def places(f):
    o = {}
    for n in worse+good:
        e = K[str(n)]; s = S[e['window']]; i, j = map(int, s.l.w.site(e['x'], e['y'])); W_ = np.s_[j-6:j+7, i-6:i+7]; d = np.abs(s.m[1]-s.g[1])[W_]; o[n] = round(float((f(s)[W_]*d).sum()/(C[s.n]['g'][W_]*d).sum()), 2)
    return o
if __name__ == '__main__':
    score(v1)
    for sl in (0., .1, .2): print('slack', sl, score(lambda s: v19(s, sl)), '| change left at the places', places(lambda s: v19(s, sl)), flush=True)
