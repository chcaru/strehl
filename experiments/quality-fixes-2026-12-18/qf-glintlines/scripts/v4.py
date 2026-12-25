"""v1 with its cores refused, a dark twin, and a ring that adds only light as bright as a glint's."""
import v3
from v3 import *
for n, (l, *_) in S.items():
    b, li, bk, dl = (np.zeros(l.m.shape, F) for _ in range(4)); K5 = np.ones((5, 5), np.uint8); clo = lambda y: cv2.morphologyEx(y, cv2.MORPH_CLOSE, K5, borderType=cv2.BORDER_REPLICATE)-y; st = {}
    for sh in (.2, .3): st[sh] = [np.zeros(l.m.shape, F), np.zeros(l.m.shape, F)]
    for k in range(l.K):
        room(); y = np.array(l.L[k]); d = clo(y); q = d-25*np.array(l.V[k])/np.maximum(d, 1e-6)
        for sh, (s, li) in st.items(): r = np.where(d >= sh*(y+d), q, 0); u = r > s; s[u] = r[u]; li[u] = y[u]
    hm, hg = clo(l.m), big(clo(l.g), 2); l.dark = {}
    for sh, (s, li) in st.items():
        t = np.minimum(hm, s)
        for tol in (.12, .25): v = np.where((t > 0) & (li > 0), np.clip((t-hg)/np.maximum(.2*t, 1e-6), 0, 1)*np.clip(2-np.abs(l.m-li)/np.maximum(li, 1e-6)/tol, 0, 1), 0); l.dark[sh, tol] = box(big(v, 2), 1)
def draw4(l, A, g, refuse, ring=True):
    c0 = A.core, A.mask, A.k
    if refuse is not None: A.core = (A.core*(1-refuse)).astype(F); A.mask = np.where(l.den > 0, box(big(A.core, A.R), A.R//2), 0); A.k = big(A.core, 1)
    q = A.draw(g)
    if ring:
        up = np.clip((np.maximum(l.g, 0)/l.b-ring[0])/(ring[1]-ring[0]), 0, 1); keep = np.maximum(up, np.clip(A.k, 0, 1)); q = np.where(q > l.m, l.m+keep*(q-l.m), q)
    A.core, A.mask, A.k = c0; return q
def go(tag, f, refuse, ring): v3.draw = lambda l, A, g, r: draw4(l, A, g, g if refuse else None, ring); judge(tag, f, refuse)
if __name__ == '__main__':
    z = lambda l: np.zeros(l.m.shape, F)
    for r in ((2, 4), (4, 8)): go(f'ring adds only at {r} x the body', z, False, r)
    go('v1 refusing, ring 2..4', lambda l: l.v1, True, (2, 4)); go('v1 refusing, ring 4..8', lambda l: l.v1, True, (4, 8))
    for k in ((.2, .12), (.3, .12), (.2, .25), (.3, .25)): go(f'v1 refusing, dark {k}, ring 2..4', lambda l: np.maximum(l.v1, l.dark[k]), False, (2, 4)); go(f'same, cores refused by v1 and dark', lambda l: np.maximum(l.v1, l.dark[k]), True, (2, 4))
