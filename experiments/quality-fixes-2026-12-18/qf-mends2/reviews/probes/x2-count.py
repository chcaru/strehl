"""The blind count without the key: each card's two sides (every third px of the card is a px of the picture) are found in the chosen file and in the trial, and the side with the trial's px is told by them alone.
A side that is neither is a check. The answers were committed first (40affc9cd)."""
from base import *
D = A / 'deck'; ans = {int(l.split()[0]): l.split()[1] for l in (pathlib.Path(__file__).parents[1] / 'blind-answers.txt').read_text('utf-8').splitlines()}; V = {n: np.uint8(np.asarray(part(n)) / 257 + .5) for n in ('chosen', 'trial')}; G = {n: np.ascontiguousarray(v[..., 1]) for n, v in V.items()}; out = {}
for n in range(1, 54):
    q = cv2.imread(str(D / f'card-{n:02d}.png'))[..., ::-1]; s = [q[31:300:3, x + 1:x + 270:3] for x in (280, 560)]; at = {}
    for i, c in enumerate(s):
        for k in V:
            m = cv2.matchTemplate(G[k], np.ascontiguousarray(c[..., 1]), cv2.TM_SQDIFF); _, _, (u, v), _ = cv2.minMaxLoc(m); at[i, k] = (u, v, float(np.abs(np.int16(V[k][v:v + 90, u:u + 90]) - c).mean()))
    (i, k), (u, v, e) = min(at.items(), key=lambda t: t[1][2]); g = {(i, k): float(np.abs(np.int16(V[k][v:v + 90, u:u + 90]) - s[i]).mean()) for i in (0, 1) for k in V}; same = np.abs(np.int16(V['chosen'][v:v + 90, u:u + 90]) - V['trial'][v:v + 90, u:u + 90]).max()
    ok = {i: [k for k in V if g[i, k] < .3] for i in (0, 1)}; kind = 'pair' if ok[0] and ok[1] and ok[0] != ok[1] and same else 'twin' if np.array_equal(s[0], s[1]) else 'check'
    out[n] = {'x': int(X0 + u + 45), 'y': int(Y0 + v + 45), 'kind': kind, 'off': {f"{'AB'[i]} {k}": round(x, 2) for (i, k), x in g.items()}, 'answer': ans[n]}
    if kind == 'pair': t = 'A' if 'trial' in ok[0] else 'B'; out[n]['trial'] = t; out[n]['says'] = 'alike' if ans[n] == 'alike' else 'nearer' if ans[n] == t else 'farther'
seen = {}
for n, r in out.items():
    r['again'] = seen.get((r['x'], r['y'], r['kind'])) if r['kind'] == 'pair' else None; seen.setdefault((r['x'], r['y'], r['kind']), n); print(n, r)
from collections import Counter; p = [r for r in out.values() if r['kind'] == 'pair']; print(Counter(r['kind'] for r in out.values()), 'pairs', Counter(r['says'] for r in p), 'first showings', Counter(r['says'] for r in p if not r['again']), 'repeats', [(n, r['again'], r['says'], out[r['again']]['says']) for n, r in out.items() if r['again']]); json.dump(out, open(O / 'cards.json', 'w'))
