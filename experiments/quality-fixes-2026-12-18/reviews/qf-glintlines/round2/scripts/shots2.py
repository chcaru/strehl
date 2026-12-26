import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
"""Two sharp shots at every place of places.json and at the named ones, through the restoration without a layer; many places in one finish: patches of the shots laid on the merge."""
sys.path.insert(0, 'G:/strehl-work/qf-review-glintlines/py'); from w import *; from shots import choose
EXE2 = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else G/'bin/strehl.exe'
NAMED = dict(dragonfly=[(1820, 5552), (3155, 4707), (3274, 3108), (2794, 3190), (2836, 2718), (2398, 4743), (2778, 3551), (3332, 4087)], scarab=[(4869, 4976), (4137, 4517), (3960, 4561), (4143, 5224), (4343, 5208)], beetle=[(5294, 3247), (4925, 3714), (3957, 3594), (4671, 3003), (4504, 4830)])
REC = lambda n: R/f'qf-glintlines/work/{n}-finish.json'; RP = 80   # half a patch, px (even)
D = json.loads((G/'r2'/sys.argv[1]).read_text())
for n in ('dragonfly', 'scarab', 'beetle'):
    d = WIN[n]; h = head(d); X, Y = corner(d); P = [tuple(q[:2]) for k in D[n] for q in D[n][k]]+NAMED[n]; P = [p for p in dict.fromkeys(P)]; out = G/f'r2/shots/{n}'; out.mkdir(parents=True, exist_ok=True)
    today = np.load(G/f'cols/{n}/today.npy') if (G/f'cols/{n}/today.npy').is_file() else np.load(R/f'qf-glintlines/fin/{n}/today.npy'); wf = out/'which.json'; old = json.loads(wf.read_text()) if wf.is_file() else {}; new = [p for p in P if f'{p[0]},{p[1]}' not in old]; ks = choose(n, new, today)[0] if new else []; old |= {f'{x},{y}': kk for (x, y), kk in zip(new, ks)}; wf.write_text(json.dumps(old)); del today; todo = [(x, y, k) for x, y in P for k in dict.fromkeys(old[f'{x},{y}']) if not (out/f'{x}-{y}-{k}.npy').is_file()]
    if not todo: continue
    _, base, _ = finish(d, 'shotbase', LAYEROFF, REC(n), exe=EXE2); base = base[:12]; S = base.shape; W2, H2 = 2*S[2], 2*S[1]; print(n, len(P), 'places', len(todo), 'patches', S, flush=True)
    while todo:
        now = []
        for q in list(todo):
            if all(max(abs(q[0]-z[0]), abs(q[1]-z[1])) > 2*RP+8 for z in now): now.append(q); todo.remove(q)
        L = base.copy(); by = {}
        for q in now: by.setdefault(q[2], []).append(q)
        for k, Q in by.items():
            p = plane(d, h, k)[:12]
            for x, y, _ in Q:   # upright (x, y) is the lying array's row x', column W2-1-y'
                r, c = x-X, W2-1-(y-Y); s = np.s_[:, max((r-RP)//2, 0):(r+RP)//2, max((c-RP)//2, 0):(c+RP)//2]; L[s] = p[s]
        a = up(finish(d, 'shots', LAYEROFF, REC(n), light=L, exe=EXE2)[0])
        for x, y, k in now: np.save(out/f'{x}-{y}-{k}.npy', a[y-Y-44:y-Y+44, x-X-44:x-X+44])
        print(n, 'done', len(now), 'left', len(todo), flush=True)
