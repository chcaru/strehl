"""qf-review-specks: the detector's rows read as strikes, counted against the expectation written before.

    python -I strikes.py <out npy> <detector npz> [<detector npz> ...] [ENGINE=<engine sites npy>]

rise = value less the median of the 24 round it. share = the largest reading of any witness (the other three shots, the
planes before and after) less that median, over the rise. Strike: share under 0.2, no sample near clipping, and the short
group's own reading, where there is one and its 4 sigma allow a statement, under 0.35. Sites within 2 of each other in one
shot are one event; an event's rise is its largest site's."""
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap
import sites

arg = [a for a in sys.argv[2:] if '=' not in a]
kv = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a)
R = np.concatenate([np.load(a)['rows'] for a in arg])
rise = R[:, 4] - R[:, 9]
wit = np.nanmax(R[:, 5:8], 1) - R[:, 9]
share = wit / np.maximum(rise, 1)
na = 4 * cap.sigma(np.maximum(R[:, 9] / R[:, 12], 0)) * R[:, 12] / np.maximum(rise, 1)
shortsees = np.isfinite(R[:, 11]) & (R[:, 11] / np.maximum(rise, 1) >= np.maximum(.35, na))
ok = (rise > 40) & (share < .2) & (R[:, 10] == 0) & ~shortsees
E = R[ok]
S = np.c_[E[:, :4].astype(int), rise[ok].astype(int), E[:, 9].astype(int), (E[:, 8] - E[:, 9]).astype(int)]
e = sites.events(S)
top = np.array([S[e == k][np.argmax(S[e == k][:, 4])] for k in range(e.max() + 1)])
np.save(sys.argv[1], np.c_[top, np.bincount(e)])
print('rows', len(R), 'strike sites', len(S), 'events', len(top), '; refused: a witness sees it %d, clipped near %d, short group sees it %d' % (
    ((rise > 40) & (share >= .2)).sum(), ((rise > 40) & (share < .2) & (R[:, 10] > 0)).sum(), ((rise > 40) & (share < .2) & (R[:, 10] == 0) & shortsees).sum()))
B = [-1000, 10, 30, 60, 129, 300, 1000, 20000]
A = [40, 60, 90, 129, 200, 400, 1000, 20000]
print('events by rise (columns) and by the light round them (rows, DN)')
print('             ' + ' '.join('%7d+' % a for a in A[:-1]))
for lo, hi in zip(B[:-1], B[1:]):
    print('%5d to %5d' % (lo, hi), ' '.join('%8d' % ((top[:, 5] >= lo) & (top[:, 5] < hi) & (top[:, 4] >= a) & (top[:, 4] < b)).sum() for a, b in zip(A[:-1], A[1:])))
for t in (60, 129):
    print('over %d DN: events %d, sites %d' % (t, (top[:, 4] >= t).sum(), (S[:, 4] >= t).sum()))
if 'ENGINE' in kv:
    G = np.load(kv['ENGINE'])
    P = sorted(set(R[:, 0].astype(int)))
    G = G[np.isin(G[:, 0], P)]
    g = lambda s: ((G[:, 0] == s[0]) & (G[:, 1] == s[1]) & (abs(G[:, 2] - s[2]) <= 2) & (abs(G[:, 3] - s[3]) <= 2)).any()
    hit = np.array([g(s) for s in top])
    b = top[:, 4] >= 129
    print('my events over 129 DN: repaired %d, left %d; under 129: repaired %d, left %d' % ((b & hit).sum(), (b & ~hit).sum(), (~b & hit).sum(), (~b & ~hit).sum()))
    ge = sites.events(G)
    seen = np.array([((S[:, 0] == s[0]) & (S[:, 1] == s[1]) & (abs(S[:, 2] - s[2]) <= 2) & (abs(S[:, 3] - s[3]) <= 2)).any() for s in G])
    print('engine events %d, of them in my list %d' % (ge.max() + 1, len({k for k, q in zip(ge, seen) if q})))
    print('left, over 129 DN (plane shot x y rise surround own-colour neighbour sites):')
    for s in sorted(np.c_[top, np.bincount(e)][b & ~hit].tolist(), key=lambda s: -s[4])[:60]:
        print('  ', s)
