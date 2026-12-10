"""What a half-stack pair is made of: noise against picture differences.

  python pair.py A B

Prints the read-noise level r of the noise model, the share of pixels where the halves differ by more than
their noise allows (lib.mismatch), the share of the half-difference energy those pixels hold, the tail of
the rest, and the noise sd over the level by level decile (green; one half).
"""
import sys

import torch

import lib

a, b = lib.to_t(lib.load(sys.argv[1])), lib.to_t(lib.load(sys.argv[2]))
d = lib.highpass_diff(a, b)
info = {}
s = lib.noise_map(a, b, d=d, info=info)
g = lib.mismatch(a, b, s, d=d)
L = lib.box(((a + b) * 0.5 * torch.tensor(lib.LUMA, device=a.device)[:, None, None]).sum(0)[None], 65)[0]
ref = torch.quantile(L[::9, ::9].flatten(), 0.9)
sub = L > 0.02 * ref
m = g > 0.5
print('level floor r %.3g; 90th percentile level %.4g; subject share of the frame %.1f %%' % (info['r'], ref, 100 * sub.float().mean()))
print('mismatch share of pixels: subject %.2f %%, ground %.2f %%' % (100 * m[sub].float().mean(), 100 * m[~sub].float().mean()))
for c, n in enumerate('RGB'):
    dd = d[c] ** 2
    print('  %s: share of the high-passed half-difference energy inside the mask: subject %.1f %%, ground %.1f %%'
          % (n, 100 * (dd * m)[sub].sum() / dd[sub].sum(), 100 * (dd * m)[~sub].sum() / dd[~sub].sum().clamp_min(1e-30)))
z = (d[1] / (2 ** 0.5 * s[1]))[sub & (g < 0.02)][::101]
print('green z outside the mask, subject: sd %.3f, kurtosis %.2f (Gaussian 3)' % (z.std(), (z ** 4).mean() / (z ** 2).mean() ** 2))
Lg = L[sub][::101]
qs = torch.quantile(Lg, torch.linspace(0, 1, 11, device=Lg.device))
for c, n in enumerate('RGB'):
    rs = s[c][sub][::101] / Lg
    print('  %s noise sd / level by level decile: ' % n + ' '.join('%.4f:%.1f%%' % (0.5 * (qs[i] + qs[i + 1]), 100 * rs[(Lg >= qs[i]) & (Lg < qs[i + 1])].median()) for i in range(10)))
