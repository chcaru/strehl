"""True noise: every plane gets its own noise once more, everything is chosen and merged again, and the difference of the two pictures is the noise.
Written beside the clean results, in noisy/out. The planes' noise is correlated by the placing; what is added is white of the same variance a site, so both arms see the same."""
import numpy as np, torch, replay as r
H = r.G; r.G = H / 'noisy'
import cure as c
c.G = r.G; real = r.frames; W = r.bench.Window(H / 'store/beetle', H / 'bin/strehl-r5.exe', H / 'store').wide
def frames(w):
    for num, p, luma, var, beta in real(w):
        g = torch.Generator().manual_seed(1000 + num); p = p + torch.randn(p.shape, generator=g) * torch.sqrt(1.8 + .4 * p.clamp(min=0)); yield num, p, .5 * (p[1] + p[2]), var, beta
r.frames = frames; r.window = lambda: W
if __name__ == '__main__':
    r.first_pass(W); L = []; raw = r.merge(W, r.weights(True), clamp=False, keep=L)
    f = c.fix_group(W, r.weights(True), L); lo, hi = (torch.from_numpy(np.load(r.G / f'out/{n}.npy')) for n in ('lo', 'hi'))
    m = c.mask(raw, 4, 8); torch.save((L, f, m), r.G / 'out/state.pt')
    for n, u in (('my-rule', torch.minimum(torch.maximum(raw, lo), hi)), ('c2', c.finish(c.mix(L, f, m))[1]), ('c3', c.finish(c.mix(L, f, torch.ones(1296, 1296)))[1])): np.save(r.G / f'out/{n}.npy', r.upright(W, u.numpy()))
    print('noisy done')
