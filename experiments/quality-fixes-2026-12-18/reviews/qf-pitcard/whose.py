"""(e) Whose are lines 5 to 7: haze alone against the form, my own measures.  python -B whose.py <subject>
Fixed before the run. 5: mean of arm less today, DN, at the named dark places (60 x 60 px) and over ALL px that today has under 16 DN (blur 6 px, 300 px inside). 6: the tenth of inner dark cells of
extent.py with least drawing: spread of the fine band over today's, middle. 7: every glint (today over 6,000 DN in green, 12 px or more joined, 300 px inside): in the ring 2 to 8 px outside it the share of
px brighter than every plane from q-5 to q+5 by a quarter and 10 DN (blur 1 px), q the plane where the ring has most detail. The mean over all glints and how many are worse by 5 % or more."""
from lib import *
from scipy import ndimage as nd
n = sys.argv[1]; x0, y0, WW, HH = frame(n); P = pathlib.Path('G:/strehl-work/qf-pitcard/out') / n
A = {'today': arm(n, 'today'), 'haze': arm(n, 'haze'), 'form': arm(n, 'pits'), 'haze from 1': arm(n, 'haze from 1'), 'form from 1': np.load(P / 'pits-from-1.npy', mmap_mode='r')}
T = np.array(A['today'][..., 1]); g = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), s)
for x, y in {'beetle': [(5198, 3032), (5310, 2913)], 'scarab': [(4798, 5299), (4763, 5299)], 'dragonfly': [(3330, 5000)]}[n]:
    s = np.s_[max(y - y0 - OFF - 30, 0):y - y0 - OFF + 30, max(x - x0 - OFF - 30, 0):x - x0 - OFF + 30]; print('%s 5. %d,%d over today, DN r g b:' % (n, x, y), '; '.join('%s %s' % (a, (np.asarray(v[s]) - A['today'][s]).mean((0, 1)).round(2)) for a, v in A.items() if a != 'today'))
m = g(T, 6.) < 16; m[:44] = m[-44:] = False; m[:, :44] = m[:, -44:] = False
if m.sum() > 2000: print('   all dark px (%d): ' % m.sum() + '; '.join('%s mean %.2f, 99 %% %.2f' % (a, (np.asarray(v[..., 1])[m] - T[m]).mean(), np.percentile(g(np.asarray(v[..., 1]) - T, 6.)[m], 99)) for a, v in A.items() if a != 'today'))
z = np.load(OUT / n / 'extent.npz'); band = lambda a: g(a, .8) - g(a, 2.5); sp = lambda b, x, y: b[y - y0 - OFF - 20:y - y0 - OFF + 20, x - x0 - OFF - 20:x - x0 - OFF + 20].std(); B = {a: band(np.asarray(v[..., 1])) for a, v in A.items()}
dark = z['inside'] & (np.median(z['light'], 0) < 60); flat = np.argwhere(dark & (z['top'] < np.quantile(z['top'][dark], .1))); r = {a: np.median([sp(b, z['x'][i, j], z['y'][i, j]) / max(sp(B['today'], z['x'][i, j], z['y'][i, j]), 1e-6) for i, j in flat]) for a, b in B.items()}; print('%s 6. %d flat dark cells, spread over today, middle:' % (n, len(flat)), '; '.join('%s %.2f' % (a, v) for a, v in r.items()))
lab, k = nd.label(T > 6000); size = nd.sum_labels(T > 6000, lab, np.arange(k + 1)); box = nd.find_objects(lab); G = []
for i in range(1, k + 1):
    b = box[i - 1]
    if size[i] < 12 or b[0].start < 60 or b[1].start < 60 or b[0].stop > T.shape[0] - 60 or b[1].stop > T.shape[1] - 60 or max(b[0].stop - b[0].start, b[1].stop - b[1].start) > 120: continue
    s = np.s_[b[0].start - 14:b[0].stop + 14, b[1].start - 14:b[1].stop + 14]; d = nd.distance_transform_edt(~(lab[s] == i)); other = nd.binary_dilation((T[s] > 6000) & (lab[s] != i), iterations=4); ring = (d > 2) & (d <= 8) & ~other
    if ring.sum() > 40: G.append((s, ring, i))
rng = np.random.default_rng(5); G = [G[i] for i in rng.permutation(len(G))[:60]]; N = len(numbers(n)); E = np.zeros((N, len(G))); C = [[] for _ in G]
for q in range(N):
    p = plane(n, q, (1,))[..., 0]
    for j, (s, ring, _) in enumerate(G): c = p[s[0].start + OFF:s[0].stop + OFF, s[1].start + OFF:s[1].stop + OFF]; E[q, j] = np.abs(band(c))[ring].mean() / np.sqrt(np.maximum(np.median(c[ring]), 0) + 4.4); C[j].append(g(c, 1.)[ring].astype('f4'))
q = E.argmax(0); W_ = {a: [] for a in A}
for j, (s, ring, i) in enumerate(G):
    near = np.array(C[j][max(q[j] - 5, 0):q[j] + 6]); hi, lo = near.max(0), near.min(0)
    for a, v in A.items(): u = g(np.asarray(v[..., 1][s]), 1.)[ring]; W_[a].append((100 * (u > hi * 1.25 + 10).mean(), 100 * (u < lo * .75 - 10).mean()))
W_ = {a: np.array(v) for a, v in W_.items()}
print('%s 7. %d glints, too bright / too dark %% of the ring, mean: ' % (n, len(G)) + '; '.join('%s %.1f/%.1f' % (a, *v.mean(0)) for a, v in W_.items()))
for a, base in (('haze', 'today'), ('form', 'today'), ('form', 'haze'), ('form from 1', 'haze from 1')): d = W_[a] - W_[base]; w = np.argmax(d[:, 0]); s = G[w][0]; print('   %s against %s: bright worse by 5 %% at %d, better at %d; dark worse at %d, better at %d; worst bright %+.1f at %d,%d' % (a, base, (d[:, 0] >= 5).sum(), (d[:, 0] <= -5).sum(), (d[:, 1] >= 5).sum(), (d[:, 1] <= -5).sum(), d[w, 0], x0 + OFF + (s[1].start + s[1].stop) // 2, y0 + OFF + (s[0].start + s[0].stop) // 2))
