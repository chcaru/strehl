import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
"""The round-1 places, round 1 beside round 2: share of the layer-off picture's fine structure and of the sharpest shot's within 7 px, the light within 5 px over today's, and at the blob the light round 1 and round 2 bring back."""
sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py'); from w import *; from scipy import ndimage as nd
hp = lambda v: (lambda r: nd.gaussian_filter(r, .7)-nd.gaussian_filter(r, 2.0))(np.sqrt(np.maximum(v[..., 1], 0)+2e-4))
P = dict(dragonfly=[('H hair', 1820, 5552), ('H ridge', 3155, 4707), ('H2 lost glint', 3274, 3108), ('H2 fold', 2794, 3190), ('H2 haze', 2836, 2718), ('blob', 2398, 4743), ('speck', 2778, 3551), ('fresh glint', 3332, 4087)], scarab=[('H2 lost glint', 4869, 4976), ('squarer edge', 4343, 5208)]+[('G', *q) for q in [(3960, 4561), (4137, 4517), (3889, 5698), (4143, 4786), (4240, 4515), (4266, 4286), (4263, 5029), (4100, 4904), (4595, 4212), (3835, 5157)]], beetle=[('H line', 5294, 3247), ('blue line', 4925, 3714), ('red speck', 3957, 3594), ('lit edge', 4671, 3003), ("author's fault", 4504, 4830)])
for n in P:
    X, Y = corner(WIN[n]); A = {a: np.load(G/f'cols/{n}/{a}.npy', mmap_mode='r') for a in ('layer-off', 'today', 'r1', 'r2')}; wh = json.loads((G/f'r2/shots/{n}/which.json').read_text())
    for t, x, y in P[n]:
        c = np.s_[y-Y-40:y-Y+40, x-X-40:x-X+40]; m = np.s_[33:48, 33:48]; f = {a: hp(np.array(v[c]))[m] for a, v in A.items()}; sh = lambda u, r: float((u*r).sum()/(r*r).sum()); L = {a: float(np.array(v[c])[36:45, 36:45, 1].sum()) for a, v in A.items()}
        k = wh.get(f'{x},{y}'); s = hp(np.load(G/f'r2/shots/{n}/{x}-{y}-{k[0]}.npy')[4:84, 4:84])[m] if k else None
        print(f'{n:9s} {t:14s} {x},{y} of layer off:', *(f'{a} {sh(f[a], f["layer-off"]):5.2f}' for a in ('today', 'r1', 'r2')), '| of shot %s:' % (k[0] if k else '-'), *((f'{a} {sh(f[a], s):5.2f}' for a in f) if k else ()), '| light over today:', *(f'{a} {L[a]/L["today"]:.3f}' for a in ('layer-off', 'r1', 'r2')), flush=True)
