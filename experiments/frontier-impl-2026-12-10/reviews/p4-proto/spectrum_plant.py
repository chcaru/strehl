"""Review of p4-proto, question 3: the kernel's s2 and prior shape against truths whose spectrum is NOT the
prior's (the prior table PRIOR_S was taken from this very series). Noise-free plant at the fitted positions of
ten real groups (placebo.CHOOSE): error power over signal power per ring, kernel prior@s2 for several s2 and
R 2.5 / 3.5, and the Fourier prototype (c), for three truths:
  scene  the lane's truth (a real tile of g01, low-passed to the optics' 0.44)
  white  a Gaussian field with a flat spectrum to 0.40, tapered to zero at 0.44 (far more top-band power)
  steep  a Gaussian field with power falling as f^-3, cut the same way (far less)
Also the in-band transfer the plant delivers (cross power with the truth over the truth's power).

  python spectrum_plant.py <lane p4-proto dir> <out.json>
"""
import json
import sys

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

from common_p4 import ea, SCR  # noqa: E402
import kernel  # noqa: E402
import placebo  # noqa: E402

N, P = ea.N, ea.P
meta = json.load(open(SCR / 'crops' / 'meta.json'))
pattern = meta['pattern']
tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
POS = [np.median(np.load(SCR / 'fitted' / ('g%02d-d.npy' % g))[tex], 0) for g in placebo.CHOOSE]
rng = np.random.default_rng(31)
cut = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)


def field(spec):
    F = np.fft.fft2(rng.standard_normal((N, N))) * np.sqrt(spec) * cut
    img = np.fft.ifft2(F).real
    return 500.0 + 100.0 * img / img.std()


def truths():
    g1 = np.load(SCR / 'crops' / 'g01.npy')
    crops = [np.asarray(c, float) for c in g1[tex[0]]]
    w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
    sc = {}
    for colour in ('green', 'red', 'blue'):
        img = ea.nominal(crops, ea.sites(pattern, colour))
        mu = img[P:N - P, P:N - P].mean()
        sc[colour] = mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * cut).real
    fr = np.maximum(ea.FRN, 0.01)
    wh = field(np.ones((N, N)))
    stp = field(fr ** -3.0)
    return {'scene': sc, 'white': {c: wh for c in ('green', 'red', 'blue')}, 'steep': {c: stp for c in ('green', 'red', 'blue')}}


def main():
    arms = [('c', None, None)] + [('prior@%g R%.1f' % (s2, R), 'prior@%g' % s2, R) for R in (2.5, 3.5) for s2 in (1.0, 0.1, 0.03, 0.01, 0.003)]
    res = {}
    f = lambda v: ' / '.join('%.1e' % x for x in v)
    for tn, tr in truths().items():
        res[tn] = {}
        err = {a[0]: {c: [] for c in ('green', 'red')} for a in arms}
        trn = {a[0]: {c: [] for c in ('green', 'red')} for a in arms}
        for d in POS:
            clean = ea.plant_members(tr, d, pattern, rng, noise=False)
            oc, _ = ea.assemble_tile(clean, d, pattern, False, refine_d=False)
            for name, prior, R in arms:
                img = {c: oc['c'][c] for c in ('green', 'red')} if prior is None else kernel.assemble_tile(clean, d, pattern, R, prior)[0]
                for c in ('green', 'red'):
                    t = tr[c][P:N - P, P:N - P]
                    im = np.asarray(img[c], float)
                    sig = ea.band_mean(ea.power(t))
                    err[name][c].append(ea.band_mean(ea.power(im - t)) / sig)
                    wt = t[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T]
                    wi = im[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T]
                    FT = np.fft.fft2((wt - wt.mean()) * ea.HANN)
                    FI = np.fft.fft2((wi - wi.mean()) * ea.HANN)
                    trn[name][c].append(ea.band_mean((FI * np.conj(FT)).real) / ea.band_mean(np.abs(FT) ** 2))
        for name, _, _ in arms:
            for c in ('green', 'red'):
                e = np.array(err[name][c])
                h = np.array(trn[name][c])
                res[tn]['%s-%s' % (name, c)] = {'err_median': np.median(e, 0).tolist(), 'err_max': e.max(0).tolist(),
                                                'transfer_min': h.min(0).tolist(), 'transfer_max': h.max(0).tolist()}
                print('%-5s %-16s %-5s error/signal median %s max %s | transfer min %s' % (
                    tn, name, c, f(np.median(e, 0)), f(e.max(0)), ' / '.join('%.3f' % x for x in h.min(0))), flush=True)
    json.dump(res, open(sys.argv[2], 'w'), indent=1)


if __name__ == '__main__':
    main()
