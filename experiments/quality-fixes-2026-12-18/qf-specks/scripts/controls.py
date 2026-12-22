"""qf-specks: the speck test on inputs whose answer is known, before it is trusted.

    python -I controls.py <out txt> <stack name> <ordinal>

1 noise alone at the injected model's level (four frames, a ramp of levels): nothing may be flagged
2 lone sites planted in one shot of a real group: found, by strength, colour and surroundings
3 points of light (the smallest spot the lens can make) in all four shots: none may be flagged; with the witness
  switched off they must be (the test can fail)
4 a sensor site bright in all four frames: not flagged
5 the group's own burnt-out glints: how many lone sites the clipping guard holds back
"""
import sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp
import optics_spot as O

out, stack, ordinal = sys.argv[1], sys.argv[2], int(sys.argv[3])
rng = np.random.default_rng(20261221)
L = []


def say(s):
    L.append(s)
    print(s, flush=True)


def noisy(level, iso=100):
    g = sp.GAIN100
    return np.clip(np.round(g * rng.poisson(np.maximum(level, 0) / g) + rng.normal(0, sp.READ_LOW, level.shape)), -500, 14848).astype(np.int16)


# 1
ramp = np.repeat(np.concatenate([np.zeros(sp.W // 4), np.geomspace(1, 8000, sp.W - sp.W // 4)])[None].astype(np.float32), sp.H, 0)
syn = [noisy(ramp) for _ in range(4)]
r = sp.specks(syn)
say('1 noise alone, 0 to 8000 DN, 4 x %.1f M sites: lone sites over %g sigma %d, flagged as specks %d' % (sp.W * sp.H / 1e6, sp.K, len(r), len(sp.taken(r))))
r = sp.specks(syn, k=3.0)
say('  the same at 3 sigma (must flag some, or the test sees nothing): %d' % len(sp.taken(r)))
del syn, ramp

g = sp.base(sp.STACKS[stack])[ordinal]
with ThreadPoolExecutor(4) as ex:
    A = list(ex.map(lambda f: sp.decode(sp.STACKS[stack], f), g['files']))
own = sp.specks(A)
say('group: %s ordinal %d, %s, %.3g s; lone sites %d, clipping guard holds %d, flagged %d' % (stack, ordinal, g['files'][0], g['shutter'], len(own), own[:, 7].sum(), len(sp.taken(own))))
have = {(int(q[0]), int(q[1]), int(q[2])) for q in sp.taken(own)}

# 2
B = [a.copy() for a in A]
P, used = [], np.zeros((sp.H // 40 + 1, sp.W // 40 + 1), bool)
while len(P) < 6000:
    x, y = int(rng.integers(40, sp.W - 40)), int(rng.integers(40, sp.H - 40))
    if used[y // 40, x // 40]:
        continue
    used[y // 40, x // 40] = True
    s = (30, 100, 300, 1000, 3000)[len(P) % 5]
    m = int(rng.integers(4))
    P.append((m, x, y, s, np.median(A[m][y - 4:y + 5:2, x - 4:x + 5:2]), A[m][y - 8:y + 9, x - 8:x + 9].max()))
    B[m][y, x] = min(int(A[m][y, x]) + s, 14848)
r = sp.taken(sp.specks(B))
got = {(int(q[0]), int(q[1]), int(q[2])) for q in r}
P = np.array(P)
f = np.array([(int(p[0]), int(p[1]), int(p[2])) in got for p in P])
c = sp.colour(P[:, 1].astype(int), P[:, 2].astype(int))
for s in (30, 100, 300, 1000, 3000):
    o = []
    for name, q in (('dark (under 20 DN)', P[:, 4] < 20), ('20 to 300 DN', (P[:, 4] >= 20) & (P[:, 4] < 300)), ('over 300 DN', P[:, 4] >= 300)):
        q = q & (P[:, 3] == s) & (P[:, 5] < sp.CLIP)
        o.append('%s %s' % (name, ' '.join('%s %d/%d' % (k, f[q & (c == i)].sum(), (q & (c == i)).sum()) for i, k in enumerate(('red', 'green', 'blue')))))
    say('2 planted +%4d DN in one shot, found: %s' % (s, '; '.join(o)))
say('  flagged beside the plants and the group\'s own: %d' % len([q for q in got if q not in have and q not in {(int(p[0]), int(p[1]), int(p[2])) for p in P}]))
del B

# 3 and 4: light added to the real group (its dark parts carry the plants' own noise)
for n in (11.8, 18.5):
    for name, only in (('blue alone', 2), ('green alone', 1), ('red alone', 0), ('white', None)):
        E = {k: O.spot(n, lam) for k, lam in enumerate((0.59, 0.50, 0.44))}
        B = [a.copy() for a in A]
        used[:] = False
        pts = []
        while len(pts) < 4000:
            x, y = rng.uniform(60, sp.W - 60), rng.uniform(60, sp.H - 60)
            if used[int(y) // 40, int(x) // 40]:
                continue
            used[int(y) // 40, int(x) // 40] = True
            pts.append((x, y, (60, 300, 1500, 6000)[len(pts) % 4]))
        jit = rng.normal(0, 0.15, (4, 2))
        for x, y, s in pts:
            for m in range(4):
                cx, cy = x - sp.SEQ[m][1] + jit[m, 0], y - sp.SEQ[m][0] + jit[m, 1]
                ix, iy = int(round(cx)), int(round(cy))
                yy, xx = np.mgrid[iy - 4:iy + 5, ix - 4:ix + 5]
                col = (xx & 1) + (yy & 1)
                v = np.zeros(xx.shape)
                for k in range(3):
                    if only is None or only == k:
                        v = np.where(col == k, s * O.at(E[k], xx - cx, yy - cy), v)
                v = sp.GAIN100 * rng.poisson(v / sp.GAIN100)
                w = B[m][iy - 4:iy + 5, ix - 4:ix + 5]
                w[:] = np.minimum(w + np.round(v).astype(np.int16), 14848)
        r = sp.specks(B)
        near = np.zeros((sp.H, sp.W), bool)
        for x, y, s in pts:
            near[int(y) - 6:int(y) + 7, int(x) - 6:int(x) + 7] = True
        q = near[r[:, 2].astype(int), r[:, 1].astype(int)] & (r[:, 7] == 0)
        t = q & (r[:, 6] < sp.WITNESS)
        mine = np.array([(int(v[0]), int(v[1]), int(v[2])) not in have for v in r])
        say('3 N %4.1f %-11s 4000 points of light in all four shots: %d make a lone site in some shot; flagged as specks %d; least witness share over 100 DN %.2f' % (
            n, name, (q & mine).sum(), (t & mine).sum(), r[q & mine & (r[:, 4] > 100), 6].min() if (q & mine & (r[:, 4] > 100)).any() else np.nan))
B = [a.copy() for a in A]
hot = [(int(x), int(y)) for x, y in zip(rng.integers(40, sp.W - 40, 500), rng.integers(40, sp.H - 40, 500))]
for x, y in hot:
    for b in B:
        b[y, x] = min(int(b[y, x]) + 500, 14848)
r = sp.taken(sp.specks(B))
hs = set(hot)
say('4 500 sites bright by 500 DN in all four frames: flagged %d' % sum((int(q[1]), int(q[2])) in hs and (int(q[0]), int(q[1]), int(q[2])) not in have for q in r))
q = own[own[:, 7] == 1]
say('5 the group\'s own burnt-out glints: %d lone sites beside a clipped sample left alone, of them %d would pass the witness test' % (len(q), (q[:, 6] < sp.WITNESS).sum()))
open(out, 'w', newline='\n').write('\n'.join(L) + '\n')
