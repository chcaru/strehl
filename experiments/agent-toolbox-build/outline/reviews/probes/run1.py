import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(float(sys.argv[3]))
import cv2, numpy as np, tifffile, json
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-outline/scripts'); from bench import outline
G = 'G:/strehl-work/'; O = G + 'tb-review-outline/probes/'; n, arm = sys.argv[1:3]
A = {'scarab': (G + 'qf-c27/masters/green-scarab/ring-floor-hits/master.tiff', G + 'finals-2026-12-26/green-scarab-a2.tif', 'green-scarab-a2', -44, 181), 'beetle': (G + 'qf-c27/masters/black-jewel-beetle/ring-floor-hits/master.tiff', G + 'finals-2026-12-26/sternocera-b-deep.tiff', 'black-jewel-beetle-b-deep', 0, 0)}[n]
K = f'C:/strehl-scratch/impl/wt/tb-review-outline/finishes/{A[2]}/chosen/'
import psutil; P = psutil.Process().memory_info; base = P().pagefile
o = outline(np.rot90(tifffile.memmap(A[0], mode='r'), 1)) if arm == 'master' else outline(A[1])
print('peak commit over the start, GB', round((P().peak_pagefile - base) / 2**30, 2), 'whole', round(P().peak_pagefile / 2**30, 2)); b, al, un = o.body, o.alpha, [(u.name, u.x, u.y, u.box, u._step, u._on.astype(np.uint8)) for u in o.unsure]; mine = np.load(G + f'tb-outline/measured/{n}-{arm}.npy', mmap_mode='r'); print(n, arm, 'the same mask as the author kept:', bool(np.array_equal(b, mine)))
np.save(O + f'body-{n}-{arm}.npy', b); np.savez_compressed(O + f'lit-{n}-{arm}.npz', lit=np.clip(o.lit, -100, 3000).astype(np.float16)); del o
ch, sh = (cv2.imread(K + f'{q}.png', -1) for q in ('outline', 'shown')); H, W = ch.shape; dx, dy = (A[3], A[4]) if arm == 'finished' else (0, 0)
def lay(m):                                              # by slices, not by a warp
    r = np.zeros((H, W), m.dtype); h, w = m.shape; r[max(dy,0):min(h+dy,H), max(dx,0):min(w+dx,W)] = m[max(-dy,0):H-dy, max(-dx,0):W-dx][:H-max(dy,0), :W-max(dx,0)]; return r
al = lay(al); named = np.zeros((H, W), np.uint8)
for _, _, _, (x, y, w, h), s, on in un:
    m = np.kron(on, np.ones((s, s), np.uint8)); 
    for i, j in zip(*np.nonzero(on)):
        a, c = y + i * s + dy, x + j * s + dx; named[max(a-1,0):a+s+1, max(c-1,0):c+s+1] = 1
def far(m): return cv2.distanceTransform((m == 0).astype(np.uint8), cv2.DIST_L2, 5) > 2.3     # by distance
rows = []
for kind, d in (('beyond', (al > 8) & far(ch > 8)), ('missing', (sh > 0) & far(al > 8))):
    k, lab, st, mid = cv2.connectedComponentsWithStats(d.astype(np.uint8), connectivity=8)
    t = np.bincount(lab[named > 0], minlength=k) > 0
    rows += [dict(kind=kind, i=int(i), box=[int(v) for v in st[i, :4]], x=int(mid[i][0]), y=int(mid[i][1]), px=int(st[i, 4]), named=bool(t[i])) for i in range(1, k) if st[i, 4] >= 60]
print(n, arm, 'beyond', sum(r['kind'] == 'beyond' for r in rows), 'missing', sum(r['kind'] == 'missing' for r in rows), 'unnamed', sum(not r['named'] for r in rows), 'places', len(un), 'px', sum(r['px'] for r in rows), 'the unsure by kind', {q: sum(u[0] == q for u in un) for q in {u[0] for u in un}})
json.dump(rows, open(O + f'line1-{n}-{arm}.json', 'w'))
