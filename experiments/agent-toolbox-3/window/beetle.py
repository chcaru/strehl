"""The first question: the beetle's two flat patches, asked of the kept window and held against what the pit-floor
lane's replay said.   python -B beetle.py <kept folder> <program>
`kept` and `band` are that lane's measure (stage.py), written again here on the upright window."""
import pathlib, sys
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench
w = bench.Window(*sys.argv[1:3]).wide
P, RIGHT = {'P1': (4950, 3580), 'P2': (4587, 3810)}, {'P1': 83, 'P2': 95}
SAID = {'as filled': {'P1': (.38, '84 47 51 50 81 83 89 80', '.55 .04 .00 .02 .28 .59 .51 .47'), 'P2': (.63, '96 95 97 95 97 97 97 98', '.72 .51 .53 .67 .83 .84 .58 .59')},
        'haze rule': {'P1': (.49, '84 47 84 83 83 83 83 82', '.55 .04 .47 .84 .99 .86 .70 .59'), 'P2': (.69, '96 95 95 95 95 96 97 101', '.72 .51 .93 1.00 1.00 1.00 .78 .54')}}
x0, y0 = w.where(0, 0)
at = {p: (y - y0, x - x0) for p, (x, y) in P.items()}
H, half = 36, 24
cut = lambda g, p: g[at[p][0] - H:at[p][0] + H, at[p][1] - H:at[p][1] + H].astype(np.float64)
def band(v): lo = gaussian_filter(v, 3); return (gaussian_filter(v, .8) - lo) / np.maximum(lo, 1e-6)
cov = lambda a, b, m: float(((a[m] - a[m].mean()) * (b[m] - b[m].mean())).mean())
inner = np.zeros((2 * H, 2 * H), bool); inner[12:-12, 12:-12] = True
def msk(r): lo = gaussian_filter(r, 3); return inner & ~binary_dilation(lo > 2 * np.median(lo[inner]), iterations=4)
raw = {p: [] for p in P}
for k in range(len(w.planes)):
    g = w.planes[k][..., 1]
    for p in P: raw[p].append(cut(g, p))
ref = {}
for p in P:
    W = [band(r) for r in raw[p]]; m = [msk(r) for r in raw[p]]
    c = [cov(W[j], W[j + 1], m[j]) for j in range(len(W) - 1)]; b = int(np.argmax(c)); ref[p] = (W[b], m[b], c[b])
    print(p, 'the right plane from the kept planes:', b, 'the lane said', RIGHT[p])
RULE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
assert not any('COARSE' in k for k in w.recipe), w.recipe
for n, a in {'as filled': bench.fold(w, on='processor'), 'haze rule': bench.fold(w, w.recipe | RULE, on='processor')}.items():
    for p in P:
        i, j = at[p]; s = np.s_[i - half:i + half, j - half:j + half]; top, near = [], []
        for k in range(len(a.winner)):
            v = a.winner[k][s]; u, c = np.unique(v, return_counts=True); top.append(int(u[c.argmax()])); near.append(float((np.abs(v - RIGHT[p]) <= 4).mean()))
        W, m, c = ref[p]
        print('%-9s %s grain kept %.3f (the lane: %.2f)' % (n, p, cov(band(cut(a.light[..., 1], p)), W, m) / c, SAID[n][p][0]))
        print('     plane that wins most samples, by size %s\n     the lane, plane with most weight      %s' % (' '.join('%3d' % t for t in top), ' '.join('%3s' % t for t in SAID[n][p][1].split())))
        print('     samples won within 4 of the right     %s\n     the lane, weight within 4             %s' % (' '.join('%.2f' % v for v in near), ' '.join('%4s' % t for t in SAID[n][p][2].split())))
        print('     median share of the winner            %s' % ' '.join('%.2f' % np.median(q[s]) for q in a.sure), flush=True)
