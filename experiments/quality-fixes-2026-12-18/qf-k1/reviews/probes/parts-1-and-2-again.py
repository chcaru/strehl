"""The reviewer's own look at Parts 1 and 2 of qf-k1 and at the lead about the brightest plane's colour. No fold, no bench; it reads kept arrays alone.

    python -B parts-1-and-2-again.py <the lane's scratch folder> <arm-1.npz of the folds>

WRITTEN BEFORE THE FIRST RUN.
A. Part 1: at three places, 8 px round, how many values equal the least of all planes, how far the sum lies under it, what the merge lacks against the pair.
B. Part 2: the share of the missing light that is broader than 16 px, by plain Gaussian blurs of 14, 20 and 28 px and not by the bench's levels. Two plants must part: a dark disc of 5 px, a dark bell of 60 px.
C. How common a fall is over the part, lit px alone.
D. THE LEAD, A PILOT. Pieces of 20 px or more where the sum lies under the least by over 10 DN and a quarter of the least in ANY colour, so that green is not favoured by the choice. Of each: red over green of the missing light
(pair less sum), of the greatest of all planes, of the pair, and of the light round it (pair, blurred by 32 px). A piece speaks if the greatest and the pair part by 1.25 or more in red over green. Two sorts: the greatest is
GREENER than the place, or REDDER. If the lead is right the missing light goes to the greatest's side in both sorts. If the fall is of green whatever stands there, it goes to green in both. Pieces within 40 px of the two known spots are left out."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
import cv2
import numpy as np

root, arm = pathlib.Path(sys.argv[1]), sys.argv[2]
low, high, pair = (np.load(root / f) for f in ('p1/low.npy', 'p1/high.npy', 'p3/pair.npy'))
total, one = np.load(root / 'p1/sum-1.npz')['light'], np.load(arm)['light']
pair = np.asarray(pair, np.float32)
AT, n = (3328, 2816), low.shape[0]
i, j = np.mgrid[:n, :n]
blur = lambda v, s: cv2.GaussianBlur(np.asarray(v, np.float32), (0, 0), s)
r2 = lambda v, d=2: np.round(np.asarray(v, float), d).tolist()
PLACES = {'(ii)': (4898, 3593), 'lost': (3639, 4559), '3430,3051': (3430, 3051), 'haze': (5041, 3535), 'strip': (4294, 3641), 'sliver': (3914, 3586), '(i)': (4045, 3560), '4801,3186': (4801, 3186), 'kept': (3670, 4760), '4170,4725': (4170, 4725), '3683,4251': (3683, 4251)}
SPOTS = {'row 1': (5274, 3954), 'second spot': (3981, 3614)}
at = lambda p, r: np.hypot(i - (p[1] - AT[1]), j - (p[0] - AT[0])) <= r

print('A, B')
lacks = pair - total
broad = {s: blur(lacks, s) for s in (14, 20, 28)}
for name, p in PLACES.items():
    m = at(p, 8)
    print(name, 'at the least', r2((np.abs(one - low)[m] <= .001).mean(0)), '| sum under the least', r2(np.median((low - total)[m], 0), 1), '| merge lacks, mean', r2((pair - one)[m].mean(0), 1), '| sum lacks', r2(lacks[m].mean(0), 1),
          '| of it broader than', {s: r2(b[m].mean(0) / lacks[m].mean(0)) for s, b in broad.items()})
d = np.hypot(i - n // 2, j - n // 2)
for word, plant in (('disc of 5 px', np.float32(d <= 5)), ('bell of 60 px', np.exp(-d ** 2 / 7200))):
    print('plant,', word, {s: round(float(blur(plant, s)[d <= 8].mean() / plant[d <= 8].mean()), 2) for s in broad})

print('C')
lit = pair[..., 1] > 30
under = low - total
print('lit px, of all', round(float(lit.mean()), 3), '| at the least, all px', r2((np.abs(one - low) <= .001).mean((0, 1)), 3), 'lit', r2((np.abs(one - low) <= .001)[lit].mean(0), 3))
for k in (1, 10, 100):
    print('   sum under the least by over', k, 'DN, lit px', r2((under > k)[lit].mean(0), 3))

print('D')
fall = ((under > np.maximum(10, .25 * low)).any(2) & lit).astype(np.uint8)
count, which, stat, mid = cv2.connectedComponentsWithStats(fall, connectivity=8)
wide = blur(pair, 32)
told = []
def of(m):
    v = [np.median(a[m], 0) for a in (lacks, high, pair, wide)]
    return [float(max(q[0], 1e-3) / max(q[1], 1e-3)) for q in v] + [float(max(q[2], 1e-3) / max(q[1], 1e-3)) for q in v], v[0]
for name, p in SPOTS.items():
    print(name, 'red over green, then blue over green: missing, greatest, place, round it', r2(of(at(p, 6))[0]))
near = np.zeros_like(fall, bool)
for p in SPOTS.values():
    near |= at(p, 40)
kept = [q for q in range(1, count) if stat[q, 4] >= 20]
for q in kept:
    x, y, w, h, a = stat[q]
    s = np.s_[y:y + h, x:x + w]
    m = which[s] == q
    if near[s][m].any():
        continue
    v = [np.median(b[s][m], 0) for b in (lacks, high, pair, wide)]
    if min(v[0]) <= 0:
        told.append(None)
        continue
    told.append([np.log(b[0] / b[1]) for b in v] + [a, x + w // 2 + AT[0], y + h // 2 + AT[1]])
bad = sum(t is None for t in told)
t = np.array([t for t in told if t is not None])
print('pieces', len(kept), 'px of the largest', int(stat[kept, 4].max()), '| left out: near the spots', len(kept) - len(told), ', a colour that does not lack', bad, '| judged', len(t))
miss, great, place, rnd = t[:, :4].T
part = np.log(1.25)
for word, on in (('greatest GREENER than the place', great < place - part), ('greatest REDDER than the place', great > place + part), ('the two alike', np.abs(great - place) <= part)):
    if on.sum():
        a, g, p, w = miss[on], great[on], place[on], rnd[on]
        print('  ', word, int(on.sum()), 'pieces | red over green, middle: missing', round(float(np.exp(np.median(a))), 2), 'greatest', round(float(np.exp(np.median(g))), 2), 'place', round(float(np.exp(np.median(p))), 2), 'round it', round(float(np.exp(np.median(w))), 2),
              '| missing nearer to the greatest than to the place', round(float((np.abs(a - g) < np.abs(a - p)).mean()), 2), '; greener than the place', round(float((a < p).mean()), 2), '; nearer to the greatest than to what is round it', round(float((np.abs(a - g) < np.abs(a - w)).mean()), 2))
lot = np.random.default_rng(5).permutation(len(t))
print('   the greatest of another piece by lot in its place: missing nearer to it than to the place', round(float((np.abs(miss - great[lot]) < np.abs(miss - place)).mean()), 2), 'own', round(float((np.abs(miss - great) < np.abs(miss - place)).mean()), 2))
