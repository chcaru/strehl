"""Point D: measures that do not take the glint's sharp shot for their reference.
1 'strange': how far the arm's 5 x 5 patch, in roots of the light, lies from the NEAREST of all the shots there (each shot through the
  same restoration, no layer), as a share of the patch's own size; mean over the disc of 24 px, and the share of pixels over 0.25.
2 'ground': the arm against the shot that is sharpest round the glint (8 to 28 px out, the glint's own light left out), there only.
3 'fine': the arm's fine structure (green, less its blur of 1.5 px) as a share of the most that any single shot has, 5 px pooled, on the disc.
judge.py scarab|dragonfly"""
import sys; from w import *; from scipy import ndimage as nd
name = sys.argv[1]; Z = np.load(G/'cols'/f'stackcrops-{name}.npz'); ks = Z['ks']; X, Y = corner(WIN[name]); Q = 40
arms = {'scarab': ['today', 'pit-cure', 'pit-cure-ring-8', 'join-mended'], 'dragonfly': ['today', 'layer-off', 'ring-8']}[name]
A = {a: np.load(G/'cols'/name/f'{a}.npy') for a in arms}
yy, xx = np.mgrid[-Q:Q+1, -Q:Q+1]; rr = np.hypot(yy, xx); rt = lambda v: np.sqrt(np.clip(v, 0, None)+2e-4)
box = lambda v: nd.uniform_filter(v, 5)
best = {}; wins = {m: {a: 0 for a in arms} for m in ('strange', 'ground', 'glint')}
print('place | arm: strange mean, share over .25 | off the ground shot | off the glint shot | fine share')
for key in [k for k in Z.files if k != 'ks']:
    x, y = map(int, key.split('-')); S = rt(Z[key]); n = len(ks); disc = rr <= 24
    g = S[..., 1]; hp = np.array([nd.gaussian_filter(np.pad(q, 6, 'edge'), .6)[6:-6, 6:-6]-nd.gaussian_filter(np.pad(q, 6, 'edge'), 1.6)[6:-6, 6:-6] for q in g])
    bright = np.median(g, 0) > np.percentile(np.median(g, 0)[rr <= 34], 85); bright = nd.binary_dilation(g.max(0) > 3*np.median(g.max(0)[rr <= 34]), iterations=2)
    ring = (rr > 6) & (rr < 30) & ~bright; core = rr <= 7
    kg = int(np.argmax([(h[ring]**2).mean() for h in hp])); kc = int(np.argmax([(h[core]**2).mean() for h in hp])); most = np.sqrt(np.max([box(h**2) for h in hp], 0))
    row = {}
    for a in arms:
        v = rt(A[a][y-Y-Q:y-Y+Q+1, x-X-Q:x-X+Q+1]); near = np.full(rr.shape, np.inf)
        for q in S: near = np.minimum(near, box(((v-q)**2).sum(2)))
        s = np.sqrt(near/np.maximum(box((v**2).sum(2)), 1e-9)); hv = nd.gaussian_filter(v[..., 1], .6)-nd.gaussian_filter(v[..., 1], 1.6)
        off = lambda k, m: float(np.sqrt(((v-S[k])**2).sum(2)[m].mean()/(S[k]**2).sum(2)[m].mean()))
        row[a] = (float(s[disc].mean()), float((s[disc] > .25).mean()), off(kg, ring & (rr < 28)), off(kc, rr <= 12), float(np.sqrt(box(hv**2))[disc].mean()/most[disc].mean()))
    best[key] = dict(ground=int(ks[kg]), glint=int(ks[kc]))
    print((x, y), f'ground shot {ks[kg]}, glint shot {ks[kc]}, ground pixels {int(ring.sum())}'); [print(f'     {a:16s} {v[0]:.3f} {v[1]:.3f} | {v[2]:.3f} | {v[3]:.3f} | {v[4]:.2f}') for a, v in row.items()]
    for m, i in (('strange', 0), ('ground', 2), ('glint', 3)): wins[m][min(row, key=lambda a: row[a][i])] += 1
print('best at so many places:', wins); (G/'cols'/f'shots-{name}.json').write_text(json.dumps(best))
