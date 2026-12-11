"""Control for sharp.py: planted members of one truth at real positions (model), and member 1 blurred by a
1.4 px box in y. A healthy instrument reads the same for every member of the model, and member 1 under its
siblings on vertical detail when blurred.

  python sharp_plant.py   (P4_SCRATCH must point at the crops; run from the lane's p4-proto folder on sys.path)
"""
import json
import sys

import numpy as np

sys.path.insert(0, sys.argv[1])
from common_p4 import ea, SCR  # noqa: E402

sys.argv = [sys.argv[0], str(SCR / 'crops')]
import sharp  # noqa: E402  (reads meta; its main() is not run)

meta = json.load(open(SCR / 'crops' / 'meta.json'))
pattern = meta['pattern']
N, P = ea.N, ea.P
tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
g1 = np.load(SCR / 'crops' / 'g01.npy')
w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
lp = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
truths = []
for t in tex:
    crops = [np.asarray(c, float) for c in g1[t]]
    tr = {}
    for colour in ('green', 'red', 'blue'):
        img = ea.nominal(crops, ea.sites(pattern, colour))
        mu = img[P:N - P, P:N - P].mean()
        tr[colour] = mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
    truths.append(tr)
rng = np.random.default_rng(11)
pos = ea.load_positions()
for case in ('model', 'm1 blurred 1.4 px box in y', 'plane defocused, Gaussian 0.4 px'):
    out = []
    for g in (0, 10, 12, 21, 29):
        d = pos[g]
        cr = np.zeros((len(tex) + max(tex) + 1, 4, N, N))
        for n, t in enumerate(tex):
            tr = truths[n]
            if case.startswith('plane'):
                tr = {c: np.fft.ifft2(np.fft.fft2(im) * np.exp(-2 * np.pi ** 2 * 0.16 * ea.FRN ** 2)).real for c, im in tr.items()}
            pl = ea.plant_members(tr, d, pattern, rng)
            if case.startswith('m1'):
                tb = {c: np.fft.ifft2(np.fft.fft2(im) * np.sinc(ea.FYN * 1.4)).real for c, im in tr.items()}
                pl[0] = ea.plant_members(tb, d, pattern, rng)[0]
            cr[t] = np.array(pl)
        out.append(sharp.group_ratios(cr))
    R = np.array(out)
    base = None
    print(case)
    for n, g in enumerate((0, 10, 12, 21, 29)):
        print('  positions of g%02d: vertical %s  horizontal %s' % (g, (R[n, :, 0] / R[n, :, 0].mean()).round(3).tolist(), (R[n, :, 1] / R[n, :, 1].mean()).round(3).tolist()))
    print('  absolute ratio, mean of members (v, h): %s' % R.mean((0, 1)).round(4).tolist())
