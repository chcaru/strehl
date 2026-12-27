"""Point 6: the blind deck. The mix (stand-in master) against the cure's master, both through one Develop, beside the single shots."""
from rv import *
rng = np.random.default_rng(2612); L = []
for name in NAMES:
    m = np.load(R / f'out/mask-{name}.npy'); w = inner(name); x0, y0 = w.where(0, 0); n, lab, st, mid = cv2.connectedComponentsWithStats((m > .5).astype(np.uint8))
    for k in range(1, n):
        if st[k, 4] >= 150:
            q = np.argwhere(lab == k); a, b = q[rng.integers(len(q))]
            if 70 < a < w.shape[0] - 70 and 70 < b < w.shape[1] - 70: L.append((int(b + x0), int(a + y0)))
NAMED = [(3240, 2706), (2335, 2555), (1997, 2469), (2116, 2798), (3217, 2650), (4090, 5160)]; got = list(NAMED)
for k in rng.permutation(len(L)):
    if min(np.hypot(L[k][0] - x, L[k][1] - y) for x, y in got) > 130 and len(got) < 6 + 14: got.append(L[k])
print('pieces', len(L), 'picked', got)
picked = [('named', p) for p in got[:6]] + [('in the mask by lot', p) for p in got[6:]]
d = bench.judge(str(R / 'deck'), {'the cure': bench.stack(str(MASTER['cure'])), 'the mix': bench.stack(str(R / 'stand/master.tiff'))}, shots=[inner(n) for n in NAMES], picked=picked, many={'by lot': 12, 'largest': 8, 'flat dark': 3, 'the ground': 2, 'outside': 0})
print(d)
