"""Line 6: the blind deck, F against N, both masters through one Develop. Places by lot in the mask, seed 2713."""
from rv import *
L = json.load(open(R / 'out/twenty.json'))['all']; rng = np.random.default_rng(2713); got = []
for k in rng.permutation(len(L)):
    _, n, x, y = L[k]
    if all(np.hypot(x - a, y - b) > 130 for a, b in got) and len(got) < 20: got.append((x, y))
d = bench.judge(str(R / 'deck8'), {'F': bench.stack(str(R / 'standF/master.tiff')), 'N': bench.stack(str(R / 'standN/master.tiff'))}, shots=[inner(n) for n in NAMES], picked=[('in the mask by lot', p) for p in got], many={'by lot': 6, 'largest': 10, 'flat dark': 1, 'the ground': 1, 'outside': 0})
print(len(got), got); print(d)
