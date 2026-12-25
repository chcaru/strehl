import sys, numpy as np, torch, cure as c, replay as r
w = r.window(); G = r.G; raw = torch.from_numpy(np.load(G / 'out/raw-rule.npy')); L = torch.load(G / 'out/levels-rule.pt')
def go(name, fixed, m, L=L):
    raw2, img = c.finish(c.mix(L, fixed, m)); u = r.upright(w, img.numpy()); np.save(G / f'out/{name}.npy', u)
    mk = np.rot90(m.numpy(), 1).repeat(2, 0).repeat(2, 1); np.save(G / f'out/{name}-mask.npy', mk)
    print(name, 'mask over 0.5: %.1f %%; still outside the planes by over 2 spreads: %.2f %% of the sites, was %.2f' % (100 * float((m > .5).float().mean()), 100 * float((c.outside(raw2) > 2).float().mean()), 100 * float((c.outside(raw) > 2).float().mean())))
if __name__ == '__main__':
    m = c.mask(raw); go('c1', torch.load(G / 'out/levels-fix3.pt'), m)
