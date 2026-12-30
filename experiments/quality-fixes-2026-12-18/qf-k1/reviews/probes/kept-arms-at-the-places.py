"""What the folds that the lane already has do at the places of step 1, and at every piece where the sum falls. No fold, no bench; kept arrays alone.

    python -B kept-arms-at-the-places.py <the lane's scratch folder> <arm-1.npz of the folds> <told/4-step1-beetle.txt>

WRITTEN BEFORE THE FIRST RUN. The light after the clamp, in the middle of a piece, green: how much of what arm 1 lacks against the pair does another arm bring back? 0 is arm 1, 1 is the pair. BACK, by the bars of step 1: a fifth or less
is still lacking in each colour, and no colour is over 1.25 of the pair. Arms: the haze rule from 4 px on; the second read; both. MUST FAIL: arm 1 itself, 0 back. Then the same over all pieces that the lot was drawn from, by the pair of
the map. Seen after the word of step 1, for no line."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
import re
import cv2
import numpy as np

root = pathlib.Path(sys.argv[1])
low, total = np.load(root / 'p1/low.npy'), np.load(root / 'p1/sum-1.npz')['light']
pair = np.asarray(np.load(root / 'p3/pair.npy'), np.float32)
AT, n = (3328, 2816), low.shape[0]
fall = np.uint8(((low - total) > np.maximum(10, .25 * low)).any(2) & (pair[..., 1] > 30))
count, which, stat, _ = cv2.connectedComponentsWithStats(fall, connectivity=8)
places = []
told = pathlib.Path(sys.argv[3]).read_text('utf-8')
size = {(int(a), int(b)): int(c) for a, b, c in re.findall(r'(?m)^lot (\d+) (\d+) \S+ px (\d+) ', told)}
for t in told.splitlines():
    q = re.match(r'\s+(lot|other half|spot) (\d+) (\d+) pair (\[.*?\]) missing', t)
    if q:
        places.append((q[1], int(q[2]), int(q[3]), np.float32(eval(q[4]))))
def px(role, x, y):
    j, i = x - AT[0], y - AT[1]
    if role == 'lot':
        near = which[max(i - 12, 0):i + 13, max(j - 12, 0):j + 13]
        k = next(k for k in np.unique(near[near > 0]) if stat[k, 4] == size[x, y])   # put right after the first run, which took a large piece beside 4754,4866
        s = np.s_[stat[k, 1]:stat[k, 1] + stat[k, 3], stat[k, 0]:stat[k, 0] + stat[k, 2]]
        return s, which[s] == k
    s = np.s_[i - 8:i + 9, j - 8:j + 9]
    return s, np.hypot(*np.mgrid[-8:9, -8:9]) <= 8
got = {}
kept = [k for k in range(1, count) if stat[k, 4] >= 20]
for name, f in (('arm 1', pathlib.Path(sys.argv[2])), ('haze from 4 px', root / 'p3/arm-4.npz'), ('second read', root / 'p3/arm-M.npz'), ('both', root / 'p3/arm-3.npz')):
    with np.load(f) as z:
        v = z['light']
    got[name] = [np.median(v[s][m], 0) for s, m in (px(*p[:3]) for p in places)], []
    for k in kept:
        s = np.s_[stat[k, 1]:stat[k, 1] + stat[k, 3], stat[k, 0]:stat[k, 0] + stat[k, 2]]
        got[name][1].append(np.median(v[s][which[s] == k], 0))
    del v
two = [np.median(pair[s][which[s] == k], 0) for k in kept for s in [np.s_[stat[k, 1]:stat[k, 1] + stat[k, 3], stat[k, 0]:stat[k, 0] + stat[k, 2]]]]
def back(p, old, new):
    return bool((p - old > 0).all() and (p - new <= .2 * (p - old)).all() and (new <= 1.25 * p).all())
names = [k for k in got if k != 'arm 1']
print('place, px, pair, arm 1; then for each arm: green brought back, * by the bars', names)
for q, (role, x, y, p) in enumerate(places):
    old = got['arm 1'][0][q]
    print(' ', role, x, y, int(px(role, x, y)[1].sum()), 'px', p.round(0).tolist(), old.round(0).tolist(), *(f"{(got[k][0][q][1] - old[1]) / max(p[1] - old[1], 1e-3):.2f}{'*' if back(p, old, got[k][0][q]) else ''}" for k in names))
one, two = np.array(got['arm 1'][1]), np.array(two)
lack = (two - one)[:, 1] > .2 * two[:, 1]
big = stat[kept, 4]
print('all pieces', len(kept), '; that lack over a fifth of the green of the pair after the clamp', int(lack.sum()))
for word, on in (('those', lack), ('of them 20 to 100 px', lack & (big <= 100)), ('over 100 px', lack & (big > 100))):
    print('  ', word, int(on.sum()), '| back by the bars', {k: int(sum(back(two[i], one[i], got[k][1][i]) for i in np.nonzero(on)[0])) for k in got}, '| green brought back, middle', {k: round(float(np.median(((np.array(got[k][1]) - one)[:, 1] / np.maximum((two - one)[:, 1], 1e-3))[on])), 2) for k in names},
          '| still lacking over a fifth of the pair', {k: int(((two - np.array(got[k][1]))[:, 1] > .2 * two[:, 1])[on].sum()) for k in names})
