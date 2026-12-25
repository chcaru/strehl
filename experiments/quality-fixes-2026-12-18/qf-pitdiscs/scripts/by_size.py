"""Where the light goes missing: at each size of detail, what the merge put into the pit floor against what the sharp plane holds there."""
import numpy as np, torch, replay as r
w = r.window(); x0, y0 = w.where(0, 0); P = {'P1': (4950, 3580), 'P2': (4587, 3810)}; SH = {'P1': 83, 'P2': 95}
def band(L, k, c):
    M = [torch.zeros(1, *l.shape[1:]) for l in L]; M[k] = L[k][c:c + 1]; return r.collapse(M)[0].numpy()
def stand(a): return np.rot90(a, w.turn)      # grid samples, upright
lv = {n: torch.load(r.G / f'out/levels-{n}.pt') for n in ('plain', 'rule')}
planes = {}
for num, p, *_ in r.frames(w):
    if num in SH.values(): planes[num] = r.lap(r.lift(p))[0]
W = {n: r.weights(n == 'rule') for n in ('plain', 'rule')}
for p, (x, y) in P.items():
    i, j = (y - y0) // 2, (x - x0) // 2; s = np.s_[i - 8:i + 8, j - 8:j + 8]
    sh = [stand(band(planes[SH[p]], k, 4))[s] for k in range(8)]
    print(p, 'sharp plane', SH[p], 'light %.0f; mean by size 2..256 px and base:' % sum(q.mean() for q in sh), ' '.join('%7.1f' % q.mean() for q in sh))
    for n in ('plain', 'rule'):
        m = [stand(band(lv[n], k, 4))[s] for k in range(8)]
        print('   %-5s merged %.0f                        ' % (n, sum(q.mean() for q in m)), ' '.join('%7.1f' % q.mean() for q in m))
        print('   texture kept (merged on sharp, sd of sharp) by size     ', ' '.join('%7.2f' % ((q - q.mean()) * (z - z.mean())).mean().__truediv__(z.var()) for q, z in zip(m, sh)))
        for k in range(8):
            ww = []
            for q in range(131):
                a = stand(W[n](k, q)); ii, jj = min(int(round(i / 2 ** k)), a.shape[0] - 1), min(int(round(j / 2 ** k)), a.shape[1] - 1); ww.append(a[ii, jj])
            ww = np.array(ww); ww /= max(ww.sum(), 1e-30); o = ww.argsort()[::-1][:5]
            print('      %3d px: %s; share within 4 of the sharp %.2f; blend %.2f' % (2 << k, ' '.join('%d:%.2f' % (w.numbers[q], ww[q]) for q in o), ww[[abs(v - SH[p]) <= 4 for v in w.numbers]].sum(), stand(np.load(r.G / f'out/blend{k}.npy'))[ii, jj]))
