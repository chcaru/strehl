"""Is the pale line in the scene? python hollow.py <n11|gs> <arm=master> ...
Witness: one focal plane rendered alone (no fold, no restoration, no glint layer, no colour smoothing). Per place the plane within 4 (n11,
every 4th plane) of the depth map's whose green matches the first arm's best: 25 x 25 px, shift searched over +-18 px, then quarter pixels.
Hollow = in the weak output channel (the lane's; for a drawn glint the one weakest in the core), the mean on the cut's inner edge (to 1.5 px)
minus the mean further in, over green's rise there: positive is a pale line round the core. Places with a cut under 12 px or no core skipped."""
import json, re, sys
import numpy as np, tifffile
from scipy import ndimage as ndi
from rl import CAM_FROM_OUT, LANE, S, master
pic = sys.argv[1]; arms = dict(a.split('=', 1) for a in sys.argv[2:])
pre, lj, dep = {'n11': ('n11', 'n11-c22.json', LANE / 'runs/n11-base/result.depth.tif'), 'gs': ('s1', 'gs.json', LANE / 'runs/gs-new-rim/result.depth.tif')}[pic]
A1 = json.load(open(LANE / 'counts' / lj))['list']; A2 = json.load(open(S / 'work' / ('sample-%s.json' % pic)))
P = [(d['x'], d['y'], 'RGB'.index(d['channel'])) for d in A1] + [(d['x'], d['y'], None) for d in A2]
Z = tifffile.imread(dep)[0]
F = {int(re.search(r'-f(\d+)', p.name).group(1)): np.load(p, mmap_mode='r') for p in (S / 'work').glob('crops-%s-f*.npy' % pre)}
D = np.load(S / 'work' / ('cutdist-%s.npy' % pic), mmap_mode='r'); M = {k: master(v) for k, v in arms.items()}; base = next(iter(M))
G = CAM_FROM_OUT[1]; w = np.s_[20:45, 20:45]; res = {0: [], 1: []}; seen = [0, 0]; shifts = []
def ncc(t, c):
    """best whole-pixel place of the 25 x 25 template in the 64 x 64 crop"""
    t = (t - t.mean()) / t.std(); n = t.size
    m = ndi.uniform_filter(c, 25, mode='nearest'); s = np.sqrt(np.maximum(ndi.uniform_filter(c * c, 25, mode='nearest') - m * m, 1e-12))
    r = ndi.correlate(c, t / n, mode='nearest') / s
    r[:13] = r[-13:] = -1; r[:, :13] = r[:, -13:] = -1
    i = np.unravel_index(r.argmax(), r.shape); return r[i], i[0] - 32, i[1] - 32
for i, (x, y, k) in enumerate(P):
    if not (32 <= x < Z.shape[1] * 16 - 32 and 32 <= y < Z.shape[0] * 16 - 32):
        continue
    cut = np.asarray(D[y - 32:y + 32, x - 32:x + 32]) == 0; lab, _ = ndi.label(cut)
    if not lab[30:35, 30:35].any():
        continue
    me = lab == np.bincount(lab[30:35, 30:35][lab[30:35, 30:35] > 0]).argmax(); ins = ndi.distance_transform_edt(me)
    edge, core = me & (ins <= 1.5), me & (ins > 1.5)
    if me.sum() < 12 or core.sum() < 2:
        continue
    kind = int(i >= len(A1)); seen[kind] += 1
    C = {a: np.asarray(m[y - 32:y + 32, x - 32:x + 32], np.float64) for a, m in M.items()}
    g0 = C[base] @ G; e = .02 * g0[w].max(); lo = lambda v: np.log(np.maximum(v, 0) + e); best = (-1,)
    for f, c in F.items():
        if abs(f - Z[y // 16, x // 16]) <= 4 and np.any(c[i]):
            r = ncc(lo(g0)[w], lo(np.asarray(c[i], np.float64) @ G)); best = max(best, r + (f,))
    if best[0] < .8:
        continue
    t = np.asarray(F[best[3]][i], np.float64); tg = lo(t @ G); T = None
    for ay in range(-4, 5):
        for ax in range(-4, 5):
            s = ndi.shift(tg, (-best[1] + ay / 4, -best[2] + ax / 4), order=1, mode='nearest'); r = np.corrcoef(s[w].ravel(), lo(g0)[w].ravel())[0, 1]
            if T is None or r > T[0]:
                T = (r, -best[1] + ay / 4, -best[2] + ax / 4)
    if T[0] < .9:
        continue
    shifts.append(max(abs(best[1]), abs(best[2])))
    C['witness'] = np.stack([ndi.shift(t[..., c], T[1:], order=1, mode='nearest') for c in range(3)], -1)
    if k is None:
        k = int(np.argmin([C['witness'][core][:, c].mean() for c in range(3)]))
    res[kind].append([(v[edge][:, k].mean() - v[core][:, k].mean()) / max((v @ G)[core].mean(), 1e-6) for v in C.values()])
for kind, name in ((0, "the lane's outlined glints"), (1, "the reviewer's drawn glints")):
    R = np.array(res[kind])
    print('== %s, %s: %d with a cut and a core, %d matched at 0.9 or better' % (pic, name, seen[kind], len(R)))
    for j, a in enumerate(list(M) + ['witness']):
        print('   %-8s hollow, median %+.4f; pale line (over +0.01) on %d; nearer the witness than %s on %d' % (a, np.median(R[:, j]), (R[:, j] > .01).sum(), base, (np.abs(R[:, j] - R[:, -1]) < np.abs(R[:, 0] - R[:, -1])).sum()))
print('largest shift searched to', max(shifts), 'px, median', np.median(shifts))
