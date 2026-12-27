"""Whose light the net is made of, and why it stands near light of the shorter exposure.     python why.py <window> <x> <y> [r]

A merged difference is the sum over planes f and sizes k of share[k][f] * part[k][f]; a plane's parts add up to its whole difference. So it is, exactly,
    sum over f of share[0][f] * whole[f]          what `own size` keeps, and
    sum over f and k of (share[k][f] - share[0][f]) * part[k][f]          the REST: zero if a plane has the same share at every size.
Over the net's own quads (net in `today, no clamp`, none in `own size, no clamp`), for the largest of green's three differences: both terms, and whose the rest is.
Then the votes made anew with the noise of filled light set to the camera's own line (what one exposure would have), nothing else changed; and the differences of planes cut at white.
"""
from common import *
from cause import SITES, replay, middle, whole_details


def up(a, m, k):
    for j in range(k, 0, -1): a = replay.expand(a.astype('f4'), m.shapes[j - 1])
    return a


def share(m, k, q):
    k = min(k, m.bands); d = m.weights[k].sum(0, dtype='f8'); b = m.chosen[k]
    return lambda q: np.where(d > 0, b * m.weights[k][q] / np.where(d > 0, d, 1) + (1 - b) / m.n, 1 / m.n)


class Long(Cut):
    """The same planes, with the noise of filled light as the long exposure's would be: the mean of two greens has half of 1.78 + 0.404 DN of light."""
    def _read(self, q):
        d = super()._read(q); line = .5 * (1.78 + .404 * np.maximum(.5 * (d[1] + d[2]), 0)); self.changed = self.__dict__.get('changed', 0) + (d[12] > 3 * line).sum()
        d[12] = np.where(d[12] > 3 * line, line, d[12]); return d


if __name__ == '__main__':
    name, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); r = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    W = opened(name); w = Cut.round(W, x, y, r); m = replay.Merge(w, W.recipe); c = middle(w, x, y, r)
    shown = lambda t: m.shown(w, t)[c]
    clamp = lambda v: np.minimum(np.maximum(v, m.low), m.high)
    def say(n, v): print(said(n + ', no clamp', *nets(shown(v), name))); print(said(n, *nets(shown(clamp(v)), name)), flush=True)
    def joined(m, details):
        lv = [a.copy() for a in m.levels]
        for a in lv: a[SITES] = 0
        lv[0][SITES] = details[SITES]; return m.total(lv)
    t = m.total(m.levels); own = joined(m, whole_details(m))
    N = nets(shown(t), name)[0] & ~nets(shown(own), name)[0]
    inside = np.zeros(m.shown(w, t).shape[:2], bool); inside[c] = N; flat = np.rot90(inside, -1)
    Q = flat[::2, ::2] | flat[1::2, ::2] | flat[::2, 1::2] | flat[1::2, 1::2]
    S = list(replay.SLOTS[1][1:]); K = 4
    L = np.stack([sum(up(m.levels[k][j], m, k) for k in range(m.bands + 1)) for j in S]); big = np.abs(L).argmax(0)
    pick = lambda a: np.take_along_axis(a, big[None], 0)[0][Q]
    sg = np.sign(pick(L)); f = [share(m, k, 0) for k in range(K)]
    keep = np.zeros(Q.sum()); rest = np.zeros((K, 2, Q.sum())); split = np.zeros((2, 2))
    for q in range(m.n):
        data = w._read(q); l = replay.lifted(data[:-1])[S]; g = [replay.differences(replay.gaussian(a, K)) for a in l]
        near = cv2.distanceTransform((data[:12].max(0) <= FULL).astype('u1'), cv2.DIST_L2, 5)[Q] * 2 < 24
        s0 = f[0](q); keep += sg * pick(s0 * l)
        for k in range(1, K):
            part = np.stack([up(f[k](q) * a[k], m, k) - s0 * up(a[k], m, k) for a in g]); v = sg * pick(part); rest[k, 0] += v; rest[k, 1] += v * near
    print('net quads %d. In DN, as a mean over them: the merged difference %.1f = one share for all sizes %.1f + the rest %.1f (4 px %.1f, 8 px %.1f, 16 px %.1f) and what is left over %.1f' %
          (Q.sum(), np.abs(pick(L)).mean(), keep.mean(), rest[:, 0].sum(0).mean(), *(rest[k, 0].mean() for k in (1, 2, 3)), np.abs(pick(L)).mean() - keep.mean() - rest[:, 0].sum(0).mean()))
    print('of the rest, from planes with light over the long exposure\'s white within 24 px: %.0f %%' % (100 * rest[:, 1].sum() / rest[:, 0].sum()))
    say('today', t); say('own size', own)
    a = m.merged(planes=lambda q: np.minimum(w._read(q)[:-1], FULL)); lv = [z.copy() for z in m.levels]
    for k in range(len(lv)): lv[k][SITES] = a[k][SITES]
    say('differences of planes cut at white', m.total(lv)); del a, lv
    low, high = m.low, m.high; w2 = Long(W, *w._at); m2 = None; levels = m.levels; m.weights = None
    m2 = replay.Merge(w2, W.recipe); print('quads whose noise was set to the long exposure\'s: %.2f %% of all, twice read' % (100 * w2.changed / m2.n / 2 / np.prod(m2.shapes[0])))
    say('votes as if of one exposure', m2.total(m2.levels))
    a = m2.merged(planes=lambda q: np.minimum(w._read(q)[:-1], FULL)); lv = [z.copy() for z in m2.levels]
    for k in range(len(lv)): lv[k][SITES] = a[k][SITES]
    say('both', m2.total(lv))
