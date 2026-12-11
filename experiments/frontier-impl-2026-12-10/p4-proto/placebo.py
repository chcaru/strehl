"""Lane p4-proto: causal tests on planted data (known truth), for the cause and for what remains.

  python -X faulthandler placebo.py <out.json>

Planted scene: six textured and twelve flat tiles of a real group (g01, nominal assembly, low-passed to the
optics' band), sampled at the fitted member positions of ten real groups (the same ten kernel.py uses), with
model noise. Cases:

  drift        every group's scene moved by a rigid drift D_g (y from -0.75 to +0.75 px over the ten groups,
               x 0.2 * that), members placed at D_g + d_k, the assembly given d_k (positions relative to member
               1, as on real data). Scored with the prototype's 1 px limit and with the limit lifted.
               Expected if the registration limit is the cause: (c) reads tens of times on the pairs whose
               drift differs by more than 1 px under the 1 px limit, and 0.92 (its plant value) without it.
  poserr-S     the exact arm given positions with Gaussian errors of S photosite rms per member and axis
               (S = 0.005, 0.01, 0.02, 0.05, 0.1): what position accuracy the assembly needs.
  blurmember   group 4's member 1 blurred by a 1.4 px box in y (as measured on real g12 by member_loo.py):
               the excess that group carries, nominal (a) against exact (c).
  defocus      group 0's four members all blurred alike (Gaussian, sigma 0.6 px): a plane softer than the
               others, as real g00 is; the excess that group carries in (a) and (c).
"""
import json
import sys

import numpy as np

from common_p4 import ea, SCR
import scorefix

N, P = ea.N, ea.P
CHOOSE = [0, 2, 5, 10, 12, 16, 21, 25, 27, 29]


def setup():
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    pattern = meta['pattern']
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:6]
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat'][:12]
    pos = [np.load(SCR / 'fitted' / ('g%02d-d.npy' % g))[tex[0]] for g in CHOOSE]
    g1 = np.load(SCR / 'crops' / 'g01.npy')
    w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
    lp = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
    truths = []
    for t in tex + flat:
        crops = [np.asarray(c, float) for c in g1[t]]
        tr = {}
        for colour in ('green', 'red', 'blue'):
            img = ea.nominal(crops, ea.sites(pattern, colour))
            mu = img[P:N - P, P:N - P].mean()
            tr[colour] = np.full((N, N), max(mu, 5.0)) if t in flat else mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
        truths.append(tr)
    return pattern, pos, truths, len(tex)


def filt(tr, H):
    return {c: np.fft.ifft2(np.fft.fft2(im) * H).real for c, im in tr.items()}


def run_case(pattern, pos, truths, ntex, rng, drift=None, poserr=0.0, blurmember=None, defocus=None, arms='ac'):
    nt = len(truths)
    planes = {arm: {c: [np.zeros((nt, ea.CROP, ea.CROP), np.float32) for _ in pos] for c in ('green', 'red')} for arm in arms}
    for g, d in enumerate(pos):
        for t in range(nt):
            dd = d + (drift[g] if drift is not None else 0)
            tr = truths[t]
            if defocus is not None and g == defocus[0]:
                tr = filt(tr, np.exp(-2 * np.pi ** 2 * defocus[1] ** 2 * ea.FRN ** 2))
            crops = ea.plant_members(tr, dd, pattern, rng)
            if blurmember is not None and g == blurmember[0]:
                k, L = blurmember[1], blurmember[2]
                crops[k] = ea.plant_members(filt(tr, np.sinc(ea.FYN * L)), dd, pattern, rng)[k]
            dgiven = d + (rng.normal(0, poserr, d.shape) * (np.arange(4) > 0)[:, None] if poserr else 0)
            o, _ = ea.assemble_tile(crops, dgiven, pattern, False, refine_d=False)
            for arm in arms:
                for c in ('green', 'red'):
                    planes[arm][c][g][t] = o[arm][c]
    return planes


def main():
    pattern, pos, truths, ntex = setup()
    ti, fi = list(range(ntex)), list(range(ntex, len(truths)))
    pairs = [(i, j) for i in range(len(pos)) for j in range(i + 1, len(pos))]
    rng = np.random.default_rng(21)
    res = {'plant_groups': CHOOSE}
    f = lambda v: ' / '.join('%.2f' % x for x in v)

    D = np.stack([np.linspace(-0.75, 0.75, len(pos)), 0.2 * np.linspace(-0.75, 0.75, len(pos))], 1)[:, None, :]
    pl = run_case(pattern, pos, truths, ntex, rng, drift=D)
    big = [n for n, (i, j) in enumerate(pairs) if abs(D[i, 0, 0] - D[j, 0, 0]) > 1.0]
    res['drift'] = {'pairs_drift_over_1px': len(big)}
    for arm in 'ac':
        for c in ('green', 'red'):
            for lim in (1.0, None):
                allp, per, _ = scorefix.score(pl[arm][c], ti, fi, pairs, lim)
                bigp = np.mean([per[n] for n in big], 0).tolist()
                key = '%s-%s-%s' % (arm, c, 'limit1' if lim else 'unbounded')
                res['drift'][key] = {'all': allp, 'pairs_over_1px_mean': bigp}
                print('drift %-26s all pairs %s | the %d pairs drifting > 1 px: %s' % (key, f(allp), len(big), f(bigp)), flush=True)

    res['poserr'] = {}
    for S in (0.0, 0.005, 0.01, 0.02, 0.05, 0.1):
        pl = run_case(pattern, pos, truths, ntex, rng, poserr=S, arms='c')
        for c in ('green', 'red'):
            allp, _, _ = scorefix.score(pl['c'][c], ti, fi, pairs, None)
            res['poserr']['%g-%s' % (S, c)] = allp
            print('positions given with error %.3f rms, exact (c) %-5s %s' % (S, c, f(allp)), flush=True)

    for name, kw, g in (('blurmember', {'blurmember': (4, 0, 1.4)}, 4), ('defocus', {'defocus': (0, 0.6)}, 0)):
        pl = run_case(pattern, pos, truths, ntex, rng, **kw)
        res[name] = {}
        for arm in 'ac':
            for c in ('green', 'red'):
                _, per, _ = scorefix.score(pl[arm][c], ti, fi, pairs, None)
                withg = np.mean([per[n] for n, (i, j) in enumerate(pairs) if g in (i, j)], 0).tolist()
                without = np.mean([per[n] for n, (i, j) in enumerate(pairs) if g not in (i, j)], 0).tolist()
                res[name]['%s-%s' % (arm, c)] = {'pairs_with_group': withg, 'other_pairs': without}
                print('%-10s (%s) %-5s pairs with the modified group %s | other pairs %s' % (name, arm, c, f(withg), f(without)), flush=True)
    json.dump(res, open(sys.argv[1], 'w'), indent=1)


if __name__ == '__main__':
    main()
