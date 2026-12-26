"""Point C: fresh places. The rule, written before any was looked at: spots of 25 px and more where today's layer (list 1) or ring 8 (list 2) holds under 0.6 of the fine structure that both the layer-off
picture and the sharpest shots have, in the upper quarter of that structure, 300 px inside the cut edges, 100 px and more from every place the author names, and 60 px from one another; by lost structure, the first
six of each list and window. Judged: the share of the layer-off picture's fine structure and of the light of its own sharp shot, within 7 px; 'met' from 0.80, as line H is worded."""
from w import *; from shots import choose, crops; from harms2 import rt, hp as hp2, pool, blobs; import pathlib as pl
KNOWN = dict(dragonfly=[(1820,5552),(3155,4707),(3274,3108),(2794,3190),(2836,2718)], scarab=[(3960,4561),(4137,4517),(3889,5698),(4143,4786),(4240,4515),(4266,4286),(4263,5029),(4100,4904),(4595,4212),(3835,5157),(4869,4976)], beetle=[(5294,3247)])
fine = lambda v: hp2(rt(v)); S = {}
for n in ('dragonfly', 'scarab', 'beetle'):
    o = G/'cols'/n; X, Y = corner(WIN[n]); A = {a: np.load(o/f'{a}.npy') for a in ('layer-off', 'today', 'today+guard', 'ring-8', 'ring-8+guard')}; most = np.load(o/'most.npy'); q0 = pool(fine(A['layer-off'])); e = np.zeros(q0.shape, bool); e[300:-300, 300:-300] = True; ref = np.minimum(q0, 1.2*most); top = np.percentile(q0[e], 75); P = []
    for a in ('today', 'ring-8'):
        q = pool(fine(A[a])); L = []
        for l, x, y, c in blobs(e & (q < .6*ref) & (ref > top), ref-q, 25):
            x, y = x+X, y+Y
            if all(np.hypot(x-u, y-v) > 100 for u, v in KNOWN[n]) and all(np.hypot(x-u, y-v) > 60 for _, u, v in L+P): L.append((a, x, y))
        print(n, a, 'spots by the rule', len(L), flush=True); P += L[:6]
    ks, _ = choose(n, [(x, y) for _, x, y in P], A['layer-off']); C = crops(n, {k: [(x, y) for (_, x, y), kk in zip(P, ks) if kk[0] == k] for k in {kk[0] for kk in ks}})
    for (a, x, y), kk in zip(P, ks):
        F = {b: fine(v[y-Y-24:y-Y+25, x-X-24:x-X+25])[17:32, 17:32] for b, v in A.items()}; s = fine(C[kk[0], x, y])[23:39+0, 23:39+0][:15, :15]; sh = lambda u, r: round(float((u*r).sum()/(r*r).sum()), 2); r = {b: sh(F[b], F['layer-off']) for b in A if b != 'layer-off'}; t = {b: sh(F[b], fine(C[kk[0], x, y])[33:48, 33:48]) for b in A}
        S[f'{n}|{a}|{x},{y}'] = dict(share=r, shot=t, k=kk[0]); print(f'{n:9s} list {a:7s} {x},{y} shot {kk[0]:3d} | of layer off:', *(f'{b} {v:5.2f}' for b, v in r.items()), '| met' if r['today+guard'] >= .8 else '| NOT', '/', 'met' if r['ring-8+guard'] >= .8 else 'NOT', '| of the sharp shot:', *(f'{b} {v:5.2f}' for b, v in t.items()), flush=True)
    np.savez_compressed(G/f'cols/fresh-{n}.npz', **{f'{x}-{y}|{b}': v[y-Y-32:y-Y+32, x-X-32:x-X+32] for _, x, y in P for b, v in A.items()}, **{f'{x}-{y}|shot': C[k[0], x, y][8:72, 8:72] for (_, x, y), k in zip(P, ks)})
(G/'cols/fresh.json').write_text(json.dumps(S, indent=1))
