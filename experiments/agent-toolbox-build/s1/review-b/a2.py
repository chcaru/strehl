"""Where `texture` is not sure, and what it and `foreign` say of the two pits themselves."""
import sys; sys.path.insert(0, 'G:/strehl-work/tb-review-s1b/py/new'); from common import *
A, C2 = (np.load(O / f'{n}.npy') for n in ('my-rule', 'v-c2')); z = np.load(O / 'blocks.npz'); mask = np.load(O / 'v-c2-mask.npy') > .5
s0, s1 = bench.texture(w, A), bench.texture(w, C2); my = (z['light'] > 20) & (z['common'] > .7) & (np.abs(z['s1'] - z['s2']) <= 5) & (z['s2'] > 1); low = lambda t: (t.strength < .5) | (t.alike < .5); p = M._picks(w, 24); far = np.abs(p.dim() - p.strong()) > 5
print(W, 'under a half today, by my sure cells %d; of these theirs calls unsure %d (its two ways differ at %d)' % ((my & low(s0)).sum(), (my & low(s0) & ~s0.sure).sum(), (my & low(s0) & far).sum()), '| mended by the cure: my sure cells %.2f; theirs %.2f' % ((~low(s1))[my & low(s0)].mean(), (~low(s1))[s0.sure & low(s0)].mean()))
print('   share of low cells: among cells that both call sure %.3f, among those only I call sure %.3f' % (low(s0)[my & s0.sure].mean(), low(s0)[my & ~s0.sure].mean()), '| clamp wrote over half of', '%.3f and %.3f' % ((z['clamp'] > .5)[my & s0.sure].mean(), (z['clamp'] > .5)[my & ~s0.sure].mean()))
print('   its own two ways agree within 5 planes in %.2f of cells; my two in %.2f' % ((~far).mean(), (np.abs(z['s1'] - z['s2']) <= 5).mean()), ' lit ones %.2f %.2f' % ((~far)[z['light'] > 20].mean(), (np.abs(z['s1'] - z['s2']) <= 5)[z['light'] > 20].mean()))
if W == 'beetle':
    f0, f1 = bench.foreign(w, A), bench.foreign(w, C2)
    for q, bx, k in (('P1', (4900, 3530, 4990, 3625), 84), ('P2', (4560, 3775, 4615, 3840), 95)):
        d = np.load(O / f'disc-{q}.npz')['m']; D = np.zeros(w.shape, bool); D[bx[1] - Y0:bx[3] - Y0, bx[0] - X0:bx[2] - X0] = d; cov = M._cells(D.astype('f4'), 24); i = np.argwhere(cov > .5)
        print(q, 'disc %d px, cells over half in it:' % d.sum(), [(s0.where(a, b), int(s0.plane[a, b]), bool(s0.sure[a, b]), '%.2f/%.2f' % (s0.strength[a, b], s0.alike[a, b]), 'cure %.2f/%.2f' % (s1.strength[a, b], s1.alike[a, b])) for a, b in i])
        print('   foreign light over the disc: today %.3f, cure %.3f, planes it took %s, judged %.2f' % ((f0.over > 0)[D].mean(), (f1.over > 0)[D].mean(), np.unique(f0.plane[np.unique(np.argwhere(D) // 48, axis=0).T[0], np.unique(np.argwhere(D) // 48, axis=0).T[1]]), f0.judged[D].mean()))
        for c in (8, 12, 24):
            t = bench.texture(w, A, plane=k, cell=c); cov = M._cells(D.astype('f4'), c); m = cov > .9; print('   cell=%d, plane=%d: cells wholly in the disc %d, today median %.2f / %.2f; cells half in it %.2f / %.2f' % (c, k, m.sum(), np.median(t.strength[m]) if m.any() else 0, np.median(t.alike[m]) if m.any() else 0, *(np.median(v[(cov > .4) & ~m]) for v in (t.strength, t.alike))))
