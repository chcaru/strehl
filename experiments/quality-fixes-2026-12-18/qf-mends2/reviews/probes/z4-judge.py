"""At each judgeable disc of the green scarab's final: is the kept light (the final) or what it replaced (the file from before the disc) nearer to the sharp shot through the finish?
The shot lacks the glint layer and the restoration. So one map is fitted per place and colour, from the ring where the final and the file from before agree (disc edge to 32 px, most weight near), of the shot's three colours and its fine step, and
laid on the shot; the ring's own error after the fit tells how far the shot can be believed. Distances: rms over the disc, in steps of 255; and only over px where the two files part by over 3 steps. Three shots each; also the shot as it is.
Controls: at every place the two files' roles are asked at a twin place of the ring where nothing differs (must be alike), and the author's fully finished shot at the discs over mends."""
import sys; sys.path[:0] = [r'C:\strehl-scratch\impl\root']; import memguard; memguard.limit(2.5)
import json, pathlib, numpy as np, cv2
G = pathlib.Path('G:/strehl-work'); A = G / 'qf-mends'; O = G / 'qf-review-mends2/out/s'; D = json.load(open(O / 'discs2.json')); Y = 181; H = 34; i, j = np.mgrid[-H:H + 1, -H:H + 1]; rr = np.hypot(i, j); npy = lambda p: np.load(p, mmap_mode='r')
F = {'final': npy(A / 'out/finished-both-3.npy'), 'first': npy(A / 'round-1/finished-candidate.npy'), 'cand2': npy(A / 'out/finished-candidate.npy'), 'nogrid': npy(A / 'out/finished-nogrid.npy'), 'both': npy(A / 'out/finished-both.npy'), 'both2': npy(A / 'out/finished-both-2.npy'), 'shots': npy(A / 'round-1/finished-shots-whole.npy'), **{f'sp{k}': npy(O / f'sp{k}.npy') for k in (1, 2, 3)}}
cut = lambda n, d: np.float32(F[n][d['y'] - Y - H:d['y'] - Y + H + 1, d['x'] - H:d['x'] + H + 1]) / 257
def before(q, d):
    if d['kind'] == 'MEND': return ('own', np.float32(np.load(O / f'own-{q}.npy')) / 257) if d.get('own') else ('cand2', cut('cand2', d)) if d.get('last') else ('first', cut('first', d))
    if d['kind'] == 'GRID': return 'nogrid', cut('nogrid', d)
    if d['kind'] == 'BOTH': return ('both2', cut('both2', d)) if d.get('tooth') else ('both', cut('both', d))
    if (O / f'own-{q}.npy').exists(): return 'one-exposure light', np.float32(np.load(O / f'own-{q}.npy')) / 257
    n = next((n for n in ('sp3', 'sp2', 'sp1') if d['off'][n] > 3), 'sp1'); return n, cut(n, d)
def fitted(S, K, ok, w):
    f = S - cv2.GaussianBlur(S, (0, 0), 1.2); X = np.concatenate([S, f, np.ones((*S.shape[:2], 1), np.float32)], 2).reshape(-1, 7).astype(np.float64); out = np.zeros_like(S)
    for c in range(3):
        y = K[..., c].ravel().astype(np.float64); u = (w * ok).ravel().astype(np.float64)
        for _ in range(6): B = np.linalg.solve((X * u[:, None]).T @ X + np.diag([1, 1, 1, 3, 3, 3, .01]) * u.sum() * .5, (X * u[:, None]).T @ y + np.eye(7)[c] * u.sum() * .5); e = np.abs(y - X @ B); u = (w * ok).ravel() * np.minimum(1, 6 / np.maximum(e, 1e-3))
        out[..., c] = (X @ B).reshape(S.shape[:2])
    return out
rms = lambda v, m: float(np.sqrt((v[m] ** 2).mean())) if m.sum() else float('nan')
def run():
    rows = []
    for q, d in enumerate(D):
        if not (O / f'sh-c-{q}.npy').exists(): continue
        if d['kind'] == 'SPECK' and (d['x'], d['y']) in ((3654, 2594), (4421, 4821)): continue        # a mend was laid over these two later: the speck's light is not in the final
        name, B = before(q, d); K = cut('final', d); part = np.abs(K - B).max(-1); m = (rr <= d['r'] + 1) & (part > 0); hard = m & (part > 3); ok = (part < .5) & (rr > d['r'] + 1); w = np.exp(-(rr / 18) ** 2).astype(np.float32); near = ok & (rr < d['r'] + 10); r = dict(q=q, kind=d['kind'], x=d['x'], y=d['y'], r=d['r'], before=name, apart=round(rms(K - B, m), 1), n=int(hard.sum()))
        for s in 'abc': S = np.float32(np.load(O / f'sh-{s}-{q}.npy')) / 257; Z = fitted(S, K, ok, w); np.save(O / f'fit-{s}-{q}.npy', Z); r[s] = [round(rms(K - Z, m), 1), round(rms(B - Z, m), 1), round(rms(K - Z, near), 1), round(rms(K - S, m), 1), round(rms(B - S, m), 1)]
        if d['kind'] == 'MEND' and not d.get('own'): S = cut('shots', d); r['full'] = [round(rms(K - S, m), 1), round(rms(B - S, m), 1), round(rms(K - S, near), 1)]
        v = lambda k, b: 'alike' if .9 * b <= k <= b / .9 else 'nearer' if k < b else 'FARTHER'; r['says'] = {s: v(*r[s][:2]) for s in 'abc'} | ({'full': v(*r['full'][:2])} if 'full' in r else {}); rows.append(r); np.save(O / f'bef-{q}.npy', B)
    return rows
if __name__ == '__main__':
    rows = run(); json.dump(rows, open(O / 'rows.json', 'w'))
    for r in rows: print(r['kind'], r['x'], r['y'], r['r'], r['before'], 'apart', r['apart'], '| fitted: kept, before, ring', *[f"{s} {r[s][:3]}" for s in 'abc'], '| as it is', r['a'][3:], '| full', r.get('full'), '|', *r['says'].values())
