"""Does the contrast floor harm the weevil and the green-gold scarab, as the kernels note's election and the synthesis' admission table say?   python -B floor-harm.py <crop>=<g file> ...

Their figures: net -1,611 (weevil) and -4,625 (scarab) DN x blocks; error on healthy skin x 1.08 and x 1.34. The kernels probe folds the crops of 896 px with one level lost, one luma plane instead of
twelve lifted sites, and without the noise gate's map. Here the same count (rms over a block of 16 of picture less sharp plane, on the same firm blocks, listed in its g file) on the synthesis' repaired
fold, with all seven levels ("7") and with the level lost on purpose ("6", more.rs with LOST=1). The sharp plane is the haze review's. Then the same with the detail band only, where light at large
scales does not count. And "the contrast floor" is three rules: floorpool, the kernels probe's (contrast of the evidence pooled so far, levels 0 to 3 only); floor, the synthesis' (contrast of the finest
detail, every level); floor03, that one at levels 0 to 3 only. The haze review's guard is a fourth: it acts on the haze rule's evidence, not on today's. healthy: the half of the firm blocks with the smallest error over light, as in floor-admission.py."""
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
from st import S  # noqa: E402

O = 'G:/strehl-work/tb2-review-evidence/out/'
SIZE = {'jav0': (1280, 1376), 'dfly0': (1408, 1408), 'dfly1': (1040, 1024)}
print('%-8s %-12s | %7s %9s | %8s %8s %8s %8s | %s' % ('crop', 'fold', 'blocks', 'net', 'help', 'harm', 'healthy', 'verdict', 'worst three blocks for the floor: x,y in the crop, light of the sharp plane / today / floor'))
for a in sys.argv[1:]:
    crop, f = a.split('=')
    w, h = SIZE.get(crop, (896, 896))
    g = np.loadtxt(f)
    x, y = (g[:, 0] // 16).astype(int), (g[:, 1] // 16).astype(int)
    J = np.load(O + 'more/sharp-%s.npz' % crop)
    bh, bw = h // 16, w // 16
    m_ = lambda v: v[:bh * 16, :bw * 16].reshape(bh, 16, bw, 16).mean((1, 3))  # noqa: E731

    def tell(name, e0, e1, light, L=None):
        d = e0 - e1
        q = e0 / np.maximum(light, 1)
        k = q <= np.median(q)
        up = e1[k].sum() / e0[k].sum()
        s = '' if L is None else '; '.join('%d,%d: %.0f / %.0f / %.0f' % (16 * x[i], 16 * y[i], *(v[y[i], x[i]] for v in L)) for i in np.argsort(d)[:3])
        print('%-8s %-12s | %7d %+9.0f | %8.0f %8.0f %8.3f %8s | %s' % (crop, name, len(d), d.sum(), d[d > 0].sum(), -d[d < 0].sum(), up, 'stands' if up <= 1.1 else 'REFUSED', s), flush=True)
    tell('kernels', g[:, 2], g[:, 3], g[:, 6])
    cap, cb = J['cap'].astype(np.float64), J['cb'].astype(np.float64)
    for lv, folder, rule in ((v + r, f, r) for v, f in (('6 ', 'lost/'), ('7 ', 'seven/')) for r in ('floorpool', 'floor03', 'floor')):
        try:
            p = [np.fromfile('%s%s%s-%s-all.f32' % (O, folder, crop, q), np.float32).reshape(4, h, w).mean(0) for q in ('today', rule)]
        except FileNotFoundError:
            continue
        rms = [np.sqrt(m_((v[:bh * 16, :bw * 16] - cap) ** 2))[y, x] for v in p]
        tell(lv, *rms, m_(p[0])[y, x], [m_(v) for v in (cap, *p)])
        if rule != 'floor':
            continue
        det = [np.sqrt(m_((S.U.band(v)[:bh * 16, :bw * 16] - cb) ** 2))[y, x] for v in p]
        tell(lv + ', detail', *det, m_(p[0])[y, x])
