"""The scores of every pair of masters, and the draw of the places, by rule.txt.   python -B places.py harsh|crossed"""
from lib import *
from shots import cells
c = sys.argv[1]; Q = np.zeros((H // 40, W // 40, 2), 'i4') - 1; rng = np.random.default_rng(20261226 + (c == 'crossed')); n, m = H // 40, W // 40; pairs = [p for p in PAIRS[c] if set(p) <= set(have(c))]
L, F = {p: np.zeros((n, m), 'f4') for p in pairs}, {p: np.zeros((n, m), 'f4') for p in pairs}
for y in range(0, H, 880):
    a0, a1 = max(y - 40, 0), min(y + 920, H); s = {a: steady(part(c, a, a0, a1)) for a in have(c)}
    for p in pairs:
        d = s[p[1]] - s[p[0]]; l, f = np.abs(gb(d, 4.)).max(-1), (band(d) ** 2); f = f.max(-1)
        for t, v in ((L, l), (F, f)): v = v[y - a0:y - a0 + 880]; k = v.shape[0] // 40; t[p][y // 40:y // 40 + k] = v[:k * 40, :m * 40].reshape(k, 40, m, 40).mean((1, 3))
an = animal(c)[:n * 40, :m * 40].reshape(n, 40, m, 40).mean((1, 3)) == 1; yy, xx = np.indices((n, m)) * 40 + 20
ok = an & (xx >= 1540 + 60) & (xx < 4920 - 60) & (yy >= 510 + 60) & (yy < 9290 - 60); print(c, 'cells on the animal %d, of them in the windows %d' % (an.sum(), ok.sum()))
flat = np.zeros((n, m), bool); u = np.concatenate([part(c, 'unset', y, y + 40)[:, :m * 40, 1].reshape(40, m, 40).mean((0, 2))[None] for y in range(0, n * 40, 40)])
for q in range(3):
    z = np.load(OUT / f'shots-{c}-{q}.npz'); e = np.sqrt(np.maximum(z['E'].max(0), 0)) / z['left']; i, j = int(z['i0']), int(z['j0']); s = np.s_[i:i + e.shape[0], j:j + e.shape[1]]; Q[s] = np.stack([np.full(e.shape, q), z['E'].argmax(0)], -1); flat[s] |= (e < 3)      # rule-change.txt, 3
flat &= ok & (u >= 5) & (u <= 60); np.savez(OUT / f'cells-{c}.npz', ok=ok, animal=an, flat=flat, unset=u, shot=Q); print('flat dark cells', flat.sum()); D = []
for p in pairs:
    got = []; far = lambda x, y, d: all(np.hypot(x - a, y - b) >= d for a, b, *_ in got); L[p][~ok] = F[p][~ok] = 0; o = [np.argsort(-t[p], None) for t in (L, F)]; at = [0, 0]
    for k in range(10):
        t = k % 2
        while True:
            i, j = divmod(int(o[t][at[t]]), m); at[t] += 1; x, y = j * 40 + 20, i * 40 + 20
            if far(x, y, 300): got.append((x, y, ('light', 'fine')[t])); break
    def lot(mask, k, name):
        z = np.argwhere(mask); g = 0
        for i, j in z[rng.permutation(len(z))]:
            x, y = int(j) * 40 + 20, int(i) * 40 + 20
            if g < k and far(x, y, 120): got.append((x, y, name)); g += 1
    lot(ok, 10, 'lot'); lot(flat, 4, 'flat dark') if p == ('unset', 'cure') else None
    D += [dict(c=c, pair=p, x=x, y=y, kind=k, light=float(L[p][y // 40, x // 40]), fine=float(F[p][y // 40, x // 40])) for x, y, k in got]
    print('/'.join(p), 'LIGHT middle, 99 %%, most %.2f %.2f %.2f' % (*np.percentile(L[p][ok], (50, 99)), L[p].max()), '| FINE %.3f %.3f %.3f' % (*np.percentile(np.sqrt(F[p][ok]), (50, 99)), np.sqrt(F[p].max())))
(OUT / f'places-{c}.json').write_text(json.dumps(D)); np.savez(OUT / f'scores-{c}.npz', **{f'{t}-{"-".join(p)}': v[p] for t, v in (('light', L), ('fine', F)) for p in pairs}); print(len(D), 'places')
