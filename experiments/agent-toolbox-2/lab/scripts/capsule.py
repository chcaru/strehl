"""A fault capsule: how small can a capture be made and still show the fault, and does the cause fall out of the shrinking?

    python -B capsule.py <picture x>,<picture y> [size] [pin]        Sternocera, pass A, rectangle 0 of the reviewer's dump; about 2.5 GB, 6 threads

The fault: under the relative-evidence rule a patch of skin turns bright (reviews/qf-hazerule: 4431,3248 goes from 28 DN to 310). `shows` = the rule gives over 1.5 times the default and over
0.6 of what it gives in the full crop at the place (9 x 9 half-size px), while the default stays within half of what it is there. Steps, all by machine: crop; shrink the frame in steps of 128; ddmin over the planes (Zeller and
Hildebrandt) to a set from which no single plane can go; then grafts: the rule at every subset of the six levels, to find the smallest subset that makes the fault and the
smallest that, set back to the default, cures it. Last: does the capsule still tell the 4 % floor (the known repair) from the rule? The planes are stored as 16 bit, quarter DN."""
import itertools
import pathlib
import sys
import time
import zlib

import numpy as np
import torch

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
import st as T  # noqa: E402
from st import S  # noqa: E402

torch.set_num_threads(6)
X, Y = map(int, sys.argv[1].split(','))
N = int(sys.argv[2]) if len(sys.argv) > 2 else 512
PIN = 'pin' in sys.argv                                 # also hold the receipt: the same planes must carry the light
x0, y0, w, h = S.RECTS['st'][0]
px, py = X // 2 - x0, Y // 2 - y0
fr, last, _ = S.notes('st')


def corner(p, n, full):
    return int(min(max(round((p - n / 2) / 128) * 128, 0), full - n))


cx, cy = corner(px, N, w), corner(py, N, h)
t0 = time.time()
V = np.stack([np.array(np.memmap(T.DUMP / ('p%d-f%03d-r0.f32' % (last, j)), np.float32, 'r', shape=(13, h, w))[:, cy:cy + N, cx:cx + N]) for j in range(len(fr))])
V = np.round(np.clip(V, 0, 16383.75) * 4).astype(np.uint16)
print('crop %d x %d half-size px at %d,%d of the rectangle, %d planes, %.0f MB as 16 bit, read in %.0f s' % (N, N, cx, cy, len(V), V.nbytes / 1e6, time.time() - t0), flush=True)
s = V[::16, :, ::16, ::16].astype(np.float64) / 4
a_, b_ = s[:, 1:3].mean(1).ravel(), s[:, 12].ravel()
k = (a_ > 3) & (a_ < 3000)
bad = lambda v, d: v > .6 * RF and v > 1.5 * d  # noqa: E731
LINE = np.linalg.lstsq(np.stack([a_[k], np.ones(k.sum())], 1) / np.maximum(b_[k], 1)[:, None], b_[k] / np.maximum(b_[k], 1), rcond=None)[0]
runs, spent = 0, 0.


def fold(J, box):
    x, y, n = box
    return S.fold(lambda i: V[J[i], :, y:y + n, x:x + n].astype(np.float32) / 4, [fr[j] for j in J], (n, n), lift=True)


def at(P, spec, box, **kw):
    g = S.green(S.finish(P, S.bands(P, spec, **kw)).numpy())
    x, y = px - cx - box[0], py - cy - box[1]
    return float(g[y - 4:y + 5, x - 4:x + 5].mean())


def receipt(P, J, box):
    """The plane that carries most of the rule's light at the place, at levels 2 and 3."""
    x, y = px - cx - box[0], py - cy - box[1]
    o = []
    for q in (2, 3):
        w = (P['W%d' % q].double() * S.U.factor(P, q, **S.U.III))[:, y >> q, x >> q]
        l = T.light(P)[q][:, y >> q, x >> q].double()
        o.append(J[int((w * l).argmax())])
    return o


def test(J, box):
    global runs, spent
    t = time.time()
    P = fold(J, box)
    d, r = at(P, None, box), at(P, {}, box)
    runs, spent = runs + 1, spent + time.time() - t
    same = not PIN or all(abs(a - b) <= 1 for a, b in zip(receipt(P, J, box), R0))
    return bad(r, d) and .5 * D0 < d < 1.5 * D0 and same, d, r, P


def floor4(P, J):
    O, L = dict(P), T.light(P)
    beta = torch.tensor([fr[j][0][0] for j in J]).view(-1, 1, 1)
    for q in range(2, 8):
        l = L[q].clamp(min=1.)
        c = ((P['e0_%d' % q] - 1).clamp(min=0) * (beta * (LINE[0] * l + LINE[1])).clamp(min=1.)).sqrt() / l
        O['e0_%d' % q] = P['e0_%d' % q] * (c / .04 - 1).clamp(0, 1)
    return O


box, J = (0, 0, N), list(range(len(V)))
P = fold(J, box)
D0, R0 = at(P, None, box), receipt(P, J, box)
print('receipt of the full stack: at levels 2 and 3 the light comes from planes %s%s' % (R0, '; the shrinking must keep that' if PIN else '; not held while shrinking'))
RF = at(P, {}, box)
print('full stack: default %.0f, rule %.0f, rule with the floor %.0f DN' % (D0, RF, at(floor4(P, J), {}, box)), flush=True)
if not test(J, box)[0]:
    sys.exit('the crop does not show the fault: the rule is not over 1.5 times the default here')
t1 = time.time()
for n in (384, 256, 128):
    if n < N:
        b = (corner(px - cx, n, N), corner(py - cy, n, N), n)
        x, y = px - cx - b[0], py - cy - b[1]
        if min(x, y, n - x, n - y) < 8 or not test(J, b)[0]:
            print('frame %d does not hold the fault' % n, flush=True)
            break
        box = b
print('frame needed: %d, %d folds, %.1f s each' % (box[2], runs, spent / max(runs, 1)), flush=True)
parts = 2
while len(J) > 1:                                      # ddmin: try to drop one part at a time, then finer parts
    c = [J[i * len(J) // parts:(i + 1) * len(J) // parts] for i in range(parts)]
    for q in c:
        K = [j for j in J if j not in q]
        if K and test(K, box)[0]:
            J, parts = K, max(parts - 1, 2)
            break
    else:
        if parts >= len(J):
            break
        parts = min(2 * parts, len(J))
print('planes needed: %s (%d of %d) after %d folds' % (J, len(J), len(V), runs), flush=True)
ok, d, r, P = test(J, box)
print('receipt of the capsule: planes %s' % receipt(P, J, box))
x, y, n = box
C = V[J][:, :, y:y + n, x:x + n]
z = len(zlib.compress(C.tobytes(), 9))
print('capsule: %d planes, %d x %d, default %.0f, rule %.0f, rule with the floor %.0f DN; %.2f MB, %.2f MB packed; %d folds in %.0f s in all' % (
    len(J), n, n, d, r, at(floor4(P, J), {}, box), C.nbytes / 1e6, z / 1e6, runs, time.time() - t1), flush=True)
if PIN:
    pathlib.Path('G:/strehl-work/tb2-lab/zoo').mkdir(parents=True, exist_ok=True)
    np.savez_compressed('G:/strehl-work/tb2-lab/zoo/st-%d-%d.npz' % (X, Y), V=C, fr=np.array([[*map(list, fr[j])] for j in J]), planes=J, at=(px - cx - x, py - cy - y), line=LINE)
t = time.time()
Q = fold(J, box)
at(Q, None, box), at(Q, {}, box)
print('one replay of the capsule, both arms, on the processor: %.2f s' % (time.time() - t))
lv = '234567'
G = {c: at(P, {}, box, only=''.join(c)) for m in range(1, 7) for c in itertools.combinations(lv, m)}
make = [c for c in G if bad(G[c], d)]
cure = [c for m in range(1, 7) for c in itertools.combinations(lv, m) if len(c) == 6 or not bad(G[tuple(q for q in lv if q not in c)], d)]
f = lambda S_: ' or '.join('+'.join(c) for c in S_ if len(c) == min(map(len, S_))) if S_ else 'none'  # noqa: E731
print('grafts (%d): smallest set of levels whose rule makes the fault: %s; smallest set that cures it when set back: %s' % (len(G), f(make), f(cure)))
print('   the rule at one level only: ' + '; '.join('%s %.0f' % (c, G[(c,)]) for c in lv) + ' DN')
P = fold(list(range(len(V))), (0, 0, N))
G = {c: at(P, {}, (0, 0, N), only=''.join(c)) for m in range(1, 7) for c in itertools.combinations(lv, m)}
make, cure = [c for c in G if bad(G[c], D0)], [c for m in range(1, 7) for c in itertools.combinations(lv, m) if len(c) == 6 or not bad(G[tuple(q for q in lv if q not in c)], D0)]
print('the same grafts in the uncut crop: makes it: %s; cures it: %s' % (f(make), f(cure)))
print('   the rule at one level only: ' + '; '.join('%s %.0f' % (c, G[(c,)]) for c in lv) + ' DN')
