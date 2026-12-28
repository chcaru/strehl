from base import *
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-stripes/experiments/quality-fixes-2026-12-18/qf-stripes'); import shots as SH
S = [SH.Shots(k) for k in ('scarab-1', 'scarab-2', 'scarab-3')]; F = [T._Read(f) for f in (NEW, CAND)]; on = T._Read(ON); hs = 10; rows = []
for x, y in ((4467, 3148), (3166, 5402), (2842, 4525)):
    r = [np.float32(f.cut(x - hs, y - hs, 20, 20)) / 257 for f in F] + [np.sqrt(np.maximum(np.float32(on.cut(x - 44 - hs, y + 181 - hs, 20, 20)), 0))]
    for s in S:
        if s.holds(x - 44, y + 181, 24):
            k = int(s.sharp([(x - 44, y + 181)])[0])
            r += [np.sqrt(np.maximum(s.cut(k + j, x - 44 - hs, y + 181 - hs, 20, 20), 0)) for j in (-1, 0, 1)]; break
    q = []
    for v in r: lo, hi = np.quantile(v.max(2), [.02, .9]); q.append(np.uint8(np.clip((v - lo * .6) / (hi - lo * .6) * 220, 0, 255)).repeat(12, 0).repeat(12, 1))
    q += [q[0] * 0] * (6 - len(q)); rows.append(np.hstack([np.pad(v, ((2, 2), (2, 2), (0, 0))) for v in q]))
cv2.imwrite(str(R / 'out/n6.png'), np.vstack(rows)[..., ::-1])
