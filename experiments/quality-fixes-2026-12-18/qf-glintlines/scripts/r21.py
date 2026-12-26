"""5294 fell to 0.85 when finished: which form of the stand-alone test leaves it whole and still refuses the glows?"""
from r20 import *
R1 = {n: box(H1[n][2].astype(F), 1)/np.maximum(box(H1[n][4].astype(F), 1), 1e-6) for n in S}
s = S['beetle']; i, j = map(int, s.l.w.site(5294, 3247)); W_ = np.s_[j-5:j+6, i-5:i+6]; T = C['beetle']; print('q\n', np.round(T['q'][W_], 1)); print('ratio\n', np.round(np.where(T['q'] > 0, R1['beetle'], 0)[W_], 2))
def v21(s, lo, hi, r): T = C[s.n]; near = s.w['near'] > 0; q = (T['q']*np.clip((r[s.n]-lo)/(hi-lo), 0, 1)).astype(F); return box((big(q, 2)*np.maximum(np.maximum(T['n1'], T['n2']), q)).astype(F), 1)*np.where(near, np.clip(2-T['ov'], 0, 1), 0)
RS = {'mean': R1, 'max3 of mean': {n: big(R1[n].astype(F), 1) for n in S}, 'mean5': {n: box(H1[n][2].astype(F), 2)/np.maximum(box(H1[n][4].astype(F), 2), 1e-6) for n in S}}
if __name__ == '__main__':
    score(v1)
    for nm, r in RS.items():
        for lo, hi in ((.8, .9), (.75, .85), (.7, .8), (.75, .9)): print(nm, lo, hi, score(lambda s: v21(s, lo, hi, r)), '| left', places(lambda s: v21(s, lo, hi, r)), flush=True)
