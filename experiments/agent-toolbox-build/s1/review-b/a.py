"""(a) each measure against my own script on the same arrays; (b) replay at three places, by_size at pit 2, the one-pass key."""
import sys; sys.stdout.reconfigure(line_buffering=True); sys.path.insert(0, 'G:/strehl-work/tb-review-s1b/py/new'); from common import *
import cv2; from scipy import ndimage as nd
A, C2 = (np.load(O / f'{n}.npy') for n in ('my-rule', 'v-c2')); mask = np.clip(np.load(O / 'v-c2-mask.npy'), 0, 1).astype('f4'); m = mask > .5; C = 24
Gs = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE); fine = lambda v: Gs(v, .8) - Gs(v, 3)
def cut(v, c): h, k = v.shape[0] // c, v.shape[1] // c; return v[:h * c, :k * c].reshape(h, c, k, c).mean((1, 3), dtype='f8')
z = np.load(O / 'blocks.npz'); ev = np.load(O / 'ev.npz')
def mine_t(v): f = fine(v[..., 1].copy()); q = z['ref']; cv = lambda a, b: cut(a * b, C) - cut(a, C) * cut(b, C); a, b = cv(f, f), cv(q, q); return np.sqrt(np.maximum(a, 0) / np.maximum(b, 1e-9)), cv(f, q) / np.sqrt(np.maximum(a * b, 1e-12))
print('=====', W, 'TEXTURE'); num = {p: k for k, p in enumerate(w.numbers)}
for n, v in (('today', A), ('cure 2', C2), ('today blurred by 1 px', np.dstack([Gs(A[..., c].copy(), 1) for c in range(3)]))):
    t = bench.texture(w, v); s, a = mine_t(v if v.dtype == np.float32 else v.astype('f4')); k = np.vectorize(num.get)(t.plane); same = k == z['s2']; my_sure = (z['light'] > 20) & (z['common'] > .7) & (np.abs(z['s1'] - z['s2']) <= 5); j = same & (z['light'] > 20)
    print(n, '| same plane named in %.3f of all, %.4f of cells both call sure | 99 %% of cells within %.4f strength, %.4f alike | sure: theirs %.2f mine %.2f both %.2f | under a half: theirs %d of %d, mine %d of %d' % (same.mean(), same[t.sure & my_sure].mean(), np.quantile(np.abs(t.strength - s)[j], .99), np.quantile(np.abs(t.alike - a)[j], .99), t.sure.mean(), my_sure.mean(), (t.sure & my_sure).mean(), (t.sure & ((t.strength < .5) | (t.alike < .5))).sum(), t.sure.sum(), (my_sure & ((s < .5) | (a < .5))).sum(), my_sure.sum()))
if W == 'beetle':
    for (px, py), k, box in (((4950, 3580), 84, (4900, 3530, 4990, 3625)), ((4587, 3810), 95, (4560, 3775, 4615, 3840))):
        ref = fine(w.planes[num[k]][..., 1].copy())
        for n, v in (('today', A), ('cure 2', C2)):
            t = bench.texture(w, v, plane=k); i, j = (py - Y0) // 24, (px - X0) // 24; f = fine(v[..., 1].copy()); s = np.s_[i * 24:i * 24 + 24, j * 24:j * 24 + 24]; print('   pit', px, py, n, 'the cell: theirs %.3f / %.3f, mine %.3f / %.3f' % (t.strength[i, j], t.alike[i, j], f[s].std() / ref[s].std(), np.corrcoef(f[s].ravel(), ref[s].ravel())[0, 1]))
print('=====', W, 'FOREIGN'); K = 48; big = lambda q: np.kron(q, np.ones((K, K), bool)); ok = np.zeros(m.shape, bool); q = big(ev['ok']); ok[:q.shape[0], :q.shape[1]] = q
spots = A.copy(); rng = np.random.default_rng(1)
for _ in range(int(.01 * m.size / 24 ** 2)): i, j = rng.integers(200, m.shape[0] - 224), rng.integers(200, m.shape[1] - 224); spots[i:i + 24, j:j + 24] *= 2
for n, v in (('today', A), ('cure 2', C2), ('patches of twice the light', spots)):
    f = bench.foreign(w, v); g = Gs(v[..., 1].copy(), 1.5) > np.maximum(1.2 * ev['top'], ev['top'] + 3); print(n, '| theirs: share %.3f %% of what it judges (%.2f of the place) | mine: skin %.3f %%, sure cells %.3f %% | theirs over my sure cells %.3f %%, over my skin %.3f %% | mine over its cells %.3f %% | skin that it does not judge %.2f' % (100 * f.share, f.judged.mean(), 100 * g[ev['skin']].mean(), 100 * g[ok].mean(), 100 * (f.over > 0)[ok].mean(), 100 * (f.over > 0)[ev['skin']].mean(), 100 * g[f.judged].mean(), 1 - f.judged[ev['skin']].mean()), 'named pair differs in %.4f of cells' % (np.vectorize(num.get)(f.plane) != ev['pair']).mean(), flush=True)
    rim = f.judged & ~ok; print('      where mine does not look, theirs finds %.3f %%; what of that is the rim of 4 cells: %.2f' % (100 * (f.over > 0)[rim].mean(), (lambda e: (rim & ~e).sum() / rim.sum())(np.pad(np.ones((m.shape[0] - 384, m.shape[1] - 384), bool), 192))))
print('=====', W, 'SEAM'); C3 = np.load(O / 'v-c3.npy'); e = np.s_[300:-300, 300:-300]; plant = C2 * np.where(m, 1.08, 1)[..., None].astype('f4')
for n, v in (('cure 2', C2), ('today', A), ('8 % planted', plant)): print(n, '|', bench.seam(v[e], m[e], C3[e]))
print('=====', W, 'REPLAY'); a = today(); print(a, a.off, a.off_total)
eng = [np.load(H / f'run/{W}/engine-rule{x}.npz')['light'] for x in ('', '-unclamped')]
bad = bench.replay(w, REC, choose=lambda h: {s: 1 for s in range(8)}, filled_by=w.build)
for px, py in (((4950, 3580), (4587, 3810)) if W == 'beetle' else ((4197, 5024), (4133, 4517))):
    s = np.s_[py - Y0 - 64:py - Y0 + 64, px - X0 - 64:px - X0 + 64]; print('   round', px, py, 'against my own folds: ', *('%s 99 %% %.4f, farthest %.3f;' % (n, np.quantile(np.abs(p[s] - q[s]), .99), np.abs(p[s] - q[s]).max()) for n, p, q in (('merge', a.light, eng[0]), ('before the clamp', a.total, eng[1]), ('MUST BREAK, no averaging', bad.light, eng[0]), ('my old replay', A, eng[0]))))
del bad
if W == 'beetle':
    x, y = 4587, 3810; t = bench.by_size(a, (x, y), 32, plane=95); print(t); print('lights add up to the total within', np.abs(sum(t.light) - t.total).max())
    d = np.load(O / 'disc-P2.npz')['m']; bx = (4560, 3775, 4615, 3840); s = np.s_[bx[1] - Y0:bx[3] - Y0, bx[0] - X0:bx[2] - X0]; print('sum over my disc: theirs %.1f, my old replay\'s engine fold %.1f' % (a.total[..., 1][s][d].mean(), eng[1][..., 1][s][d].mean()))
    t1 = bench.by_size(a, (x, y), 1); print('one pixel, first planes', [q[0] for q in t1.took])
def score(v): f = Gs(v[..., 1].astype('f4').copy(), 1.5) > np.maximum(1.2 * ev['top'], ev['top'] + 3); return 100 * f[ev['skin']].mean(), 100 * f[ok].mean()
if W == 'beetle':
    def PP(v, p, bx):
        q = np.load(O / f'place-{p}.npz'); d, rf = q['m'], q['ref']; s = np.s_[bx[1] - Y0:bx[3] - Y0, bx[0] - X0:bx[2] - X0]; nn = d.astype(float); f = lambda u: (lambda B: (B(.8) - B(3))[d])(lambda o: nd.gaussian_filter(u * nn, o) / np.maximum(nd.gaussian_filter(nn, o), 1e-9)); x, y = f(v[..., 1][s].astype(float)), f(rf); return x.std() / y.std(), np.corrcoef(x, y)[0, 1]
    PIT = [lambda v: PP(v, 'P1', (4900, 3530, 4990, 3625)), lambda v: PP(v, 'P2', (4560, 3775, 4615, 3840))]; print('pits, my own one-pass replay: %.2f %.2f, %.2f %.2f' % (*PIT[0](np.load(O / 'v-one4.npy')), *PIT[1](np.load(O / 'v-one4.npy'))))
print('=====', W, 'ONE-PASS KEY in replay; my count of foreign light'); base = np.load(O / 'v-one4.npy'); print('my own replay %.3f %.3f' % score(base))
for raw, back in ((True, False), (True, True), (False, False)):
    b = bench.replay(w, REC, vote=onepass(raw, back), choose=ALL, inside=mask, filled_by=w.build); dd = np.abs(b.light - base); print('ranked by', ('the plain weights, as mine' if raw else 'h.weights') + (', and today where the key holds nothing, as mine' if back else ''), '| foreign %.3f %.3f' % score(b.light), '| against mine 50, 99 %% inside the mask: %.4f %.2f DN, farthest %.0f' % (*np.quantile(dd[m][::7], (.5, .99)), dd.max()), '| P1 %.2f %.2f P2 %.2f %.2f' % sum((P(b.light) for P in PIT), ()) if W == 'beetle' and 'PIT' in globals() else '', flush=True)
    np.save(O / f'bench-one4-{int(raw)}.npy', b.light)
b = bench.replay(w, REC, vote=cure2, choose=ALL, inside=mask, filled_by=w.build); np.save(O / 'bench-c2.npy', b.light); print('cure 2 as their vote: my count %.3f %.3f, theirs' % score(b.light), bench.foreign(w, b), '| today theirs', bench.foreign(w, a))
print('=====', W, 'NOISE'); n = bench.noise_in(b, 2); np.savez(O / 'bench-noise.npz', now=n.now, today=n.today, one=n.one); print(n)
old = b._m.merged
def louder(weights=None, chosen=None, planes=None): out = old(weights, chosen, planes); return {k: v * (1.5 if k < 2 else 1) for k, v in out.items()} if weights is not None else out
b._m.merged = louder; q = bench.noise_in(b, 1); b._m.merged = old; print('MUST BREAK, the two finest sizes 1.5 times as loud, where it acts on lit skin: median %.3f' % np.median((q.now / np.maximum(q.today, .05))[m & (Gs(A[..., 1].copy(), 6) > 12)]))
N = np.load(O / 'noise1.npy', mmap_mode='r'); rms = [np.sqrt(sum(Gs(np.array(N[s, k]) ** 2, 4) for s in range(len(N))) / len(N)) for k in (0, 1, 3, 4)]; g = A[..., 1]; lit = Gs(g.copy(), 6) > 12; inn = np.zeros_like(m); inn[e] = True
for word, k in (('lit, acts', lit & m & inn), ('dark, acts', ~lit & m & inn), ('dark, acts, whole place', ~lit & m), ('lit, not', lit & ~m & (mask < .01) & inn), ('dark, not', ~lit & (mask < .01) & inn)):
    if k.sum() < 50: print(word, k.sum(), 'px'); continue
    f = lambda r: '%.3f, 1 in 20 over %.2f' % tuple(np.quantile(r[k], (.5, .95))); r1, r2 = n.now / np.maximum(n.today, .05), rms[1] / np.maximum(rms[0], .05); print('%-24s %7d px | cure over today: theirs %s, mine %s | in DN: today theirs %.2f mine %.2f; cure theirs %.2f mine %.2f; one plane theirs %.2f, by the window\'s variance %.2f, mine drawn %.2f | light at the median %.1f' % (word, k.sum(), f(r1), f(r2), *(np.median(q[k]) for q in (n.today, rms[0], n.now, rms[1], n.one, np.sqrt(1.8 + .4 * np.maximum(g, 0)), rms[3], g))), flush=True)
