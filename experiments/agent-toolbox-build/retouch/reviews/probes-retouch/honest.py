"""The clauses that a reader added to the lines and that no test of the lane asks: R11 (bones measured in the finished picture), R12 (each word by itself, counted from the files), R13 (px over other parts told), R7 (how large the mask is), and
R8c with a shot that has a grain of its own, where the lane used a picture as its own shot."""
import made as M
import cv2
import numpy as np
from made import A, bench, retouch, turned

F = bench.field
a, what = M.picture(('trunk', 'a'))
parts = lambda file: F(file, 'body', dict(trunk=dict(points=M.egg(), edge=2), a=dict(points=M.round_(A, 16), hangs_on='trunk', joints=A, edge=2)))
v = a.copy()
for p in A:                                             # discs in a light that nothing else has
    cv2.circle(v, tuple(int(round(q)) for q in p), 5, (65535, 0, 65535), -1)
file = M.save(v)
for name, by, k in (('the second joint bends by 25, the third back', (0, 25, 0), 1.), ('half of that', (0, 25, 0), .5), ('all three', (10, 30, -10), 1.)):
    b = M.read(retouch(file, parts(file)['a'], joints=turned(A, *by), strength=k, out=M.new(), why=name))
    _, _, st, mid = cv2.connectedComponentsWithStats(np.uint8((b[..., 0] > 45000) & (b[..., 1] < 15000) & (b[..., 2] > 45000)))
    got, want = mid[1:][st[1:, 4] > 30], turned(A, *(np.array(by) * k))
    got = np.array([got[np.hypot(*(got - w).T).argmin()] for w in want])
    print(f'R11, {name}: bones in the picture {np.round(M.J.lengths(got), 1)}, before {np.round(M.J.lengths(A), 1)}; joints lie off where they were typed by {np.round(np.hypot(*(got - want).T), 1)} px', flush=True)
file, to = M.save(a), turned(A, 20, 20, 20)
r = retouch(file, parts(file)['a'], joints=to, out=M.new(), why='root')
differs = (M.read(r) != a).any(-1)
was, now, skin = M.limb(A, 14) > 0, M.limb(to, 14) > .5, what['trunk'] > .5
print(f"R12: by the reviewer's count from the two files {dict(moved=int((differs & now).sum()), drawn=int((differs & ~now & skin).sum()), ground=int((differs & ~now & ~skin).sum()))}; the call says {r.shares}; allowed: 10 px or 1 % of its mask, the larger", flush=True)
laid = cv2.dilate(np.uint8((np.asarray(parts(file)['a']) > 0) | (np.asarray(F(file, 'x', M.round_(to, 16), edge=2)) > 0)), np.ones((9, 9))) > 0
print(f'R7: px marked off both places grown by 4: {int(((r.marks > 0) & ~laid).sum())}', flush=True)
print(f'R13: px of the trunk under the limb now that lay free before {int((now & skin & ~was).sum())}; what the call says of the step: {r.steps[0]["told"]}', flush=True)
lot, on = np.random.default_rng(5), what['trunk'] > .99
for k in (0, 2, 4, 8):
    shot = np.clip(a + lot.normal(0, 1, a.shape) * k * 257 * (a.max(-1, keepdims=True) > 0), 0, 65535).astype(np.uint16)
    print(f'R8c, a shot that differs from the picture by noise of {k} steps: {repr(bench.new_edges(a, a, shot, inside=on)).splitlines()[0][:150]}', flush=True)
