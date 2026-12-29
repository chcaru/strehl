"""Line H, the place that failed: 2496,4511 in green. What does `fallen` say there in any colour, and why not in green? And how many such are there: px that lose over half of their height, 12 steps or more,
which no light named within 4 px in any colour tells of. python -B shoulder.py"""
from base import COL, IN, cv2, high, np
from bench import fallen
from bench.photograph import opened
new = np.load(IN / 'finished-newer.npy', mmap_mode='r')
other = np.asarray(opened('G:/strehl-work/finals-2026-12-27/green-scarab-CANDIDATE-no-grid/green-scarab-a2-no-grid-CANDIDATE.tif'))[:, 44:44 + new.shape[1]]
f = fallen(new, other, corner=(0, 181))
print(f.counts)
print('within 8 px of 2496,4511:', [(p.x, p.y, p.colour, p.before, p.after) for p in f.all if np.hypot(p.x - 2496, p.y - 4511) < 8])
x, y = 2496, 4511 - 181
s = np.s_[y - 30:y + 31, x - 30:x + 31]
a, b = (high(np.float32(v[s]) / 257) for v in (new, other))
print('height in green before'), print(a[24:37, 24:37, 1].round(0).astype(int)), print('and after'), print(b[24:37, 24:37, 1].round(0).astype(int))
# the whole pair: a fall of the height at a px itself, whether it is a top or not
near = np.zeros(new.shape[:2], np.uint8)
for p in f.all:
    cv2.circle(near, (p.x, p.y - 181), 4, 1, -1)
many = named = 0
for y in range(0, new.shape[0], 1024):
    t, e = max(y - 8, 0), min(y + 1032, new.shape[0])
    u, v = (np.float32(q[t:e]) / 257 for q in (new, other))
    m = np.abs(u - v).max(2) > 1
    if not m.any():
        continue
    hu, hv = high(u), high(v)
    fell = ((hu > 24) & (hv < .5 * hu) & m[..., None]).any(2)
    fell[:y - t] = fell[e - t - (8 if e < new.shape[0] else 0):] = False
    n, which, _, at = cv2.connectedComponentsWithStats(fell.astype(np.uint8), connectivity=8)
    for q in range(1, n):
        many += 1
        named += bool(near[t:e][which == q].any())
print(f'{many} islands of px lost over half of a height of 24 steps or more; {named} have a light that the call names within 4 px, in some colour')
