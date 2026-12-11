"""Review of p4-proto, questions 3 and 4: the kernel design (kernel.design) without any image data.

For each s2 and each of the 30 groups' positions (median of the per-tile model fits), red and green, R 2.5:
  - in-band transfer Hbar(f) = mean over the four output parities of H_q(f) = sum_i w_i exp(2 pi i f . p_i),
    averaged over angle on each ring, and the leaked alias power (what a parity-dependent kernel puts at
    f + a/2), so a transfer that moves group to group is visible;
  - noise gain sum w^2 per parity (white noise of one sample = 1), and the noise power per ring from a white-
    noise Monte Carlo through the kernel, over the nominal assembly's (the prediction flat tiles should meet);
  - the bound (ea.bound: all four aliases, no prior) for the same positions.
Then the near-coincident sweep: red member 2 moved from its place (1, 0) towards member 1's parity (0, 0).

  python design.py <lane p4-proto dir> <out.json>
"""
import json
import sys

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

from common_p4 import ea, SCR  # noqa: E402
import kernel  # noqa: E402

meta = json.load(open(SCR / 'crops' / 'meta.json'))
pattern = meta['pattern']
tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
POS = [np.median(np.load(SCR / 'fitted' / ('g%02d-d.npy' % g))[tex], 0) for g in range(30)]
RINGS = ea.BANDS + [(0.35, 0.42), (0.42, 0.47)]
ANG = np.linspace(0, np.pi / 2, 24, endpoint=False)          # quarter plane suffices up to symmetry (use both signs below)


def transfer(d, st, R, prior):
    """-> in-band |Hbar| per ring, alias leakage power per ring (sum over a != 0), sum w^2 per parity."""
    designs = []
    for oy in (0, 1):
        for ox in (0, 1):
            tp, w, g, e = kernel.design(d, st, (oy, ox), R, prior)
            _, p = kernel.taps(d, st, (oy, ox), R)
            designs.append(((oy, ox), p, w, g))
    Hin, Leak = [], []
    for lo, hi in RINGS:
        hs, ls = [], []
        for fr in np.linspace(lo, hi, 4):
            for th in np.concatenate([ANG, ANG + np.pi / 2]):
                f = np.array([fr * np.cos(th), fr * np.sin(th)])
                Hq = {q: (w * np.exp(2j * np.pi * (p @ f))).sum() for q, p, w, _ in designs}
                hbar = np.mean(list(Hq.values()))
                leak = 0.0
                for a in ((0, 1), (1, 0), (1, 1)):
                    leak += abs(np.mean([Hq[q] * np.exp(-1j * np.pi * (a[0] * q[0] + a[1] * q[1])) for q in Hq])) ** 2
                hs.append(hbar.real)
                ls.append(leak)
        Hin.append(float(np.mean(hs)))
        Leak.append(float(np.mean(ls)))
    return Hin, Leak, [x[3] for x in designs]


def mc_noise(d, st, R, prior, rng, reps=2):
    """White noise (1 per sample) through the kernel and through the nominal assembly; ring power ratio."""
    num = np.zeros(len(RINGS))
    den = np.zeros(len(RINGS))
    for _ in range(reps):
        crops = [rng.standard_normal((ea.N, ea.N)) for _ in range(4)]
        img, _ = kernel.apply(crops, d, st, R, prior)
        nom = ea.nominal(crops, st)
        for out, acc in ((img, num), (nom, den)):
            w = out[ea.P:ea.N - ea.P, ea.P:ea.N - ea.P]
            pw = np.abs(np.fft.fft2(w[ea.M:ea.M + ea.T, ea.M:ea.M + ea.T] * ea.HANN)) ** 2
            acc += np.array([pw[(ea.FRT >= lo) & (ea.FRT < hi)].mean() for lo, hi in RINGS])
    return (num / den).tolist()


def main():
    rng = np.random.default_rng(5)
    res = {'rings': RINGS, 's2': {}}
    f3 = lambda v: ' / '.join('%.3f' % x for x in v)
    for s2 in (1.0, 0.3, 0.1, 0.03, 0.01, 0.003, 0.001):
        prior = 'prior@%g' % s2
        r = {}
        for colour in ('red', 'green'):
            st = ea.sites(pattern, colour)
            Hn, Ln, gn = transfer(ea.SEQ, st, 2.5, prior)
            H, L, G = [], [], []
            for d in POS:
                h, l, g = transfer(d, st, 2.5, prior)
                H.append(h)
                L.append(l)
                G.append(g)
            H, L, G = np.array(H), np.array(L), np.array(G)
            r[colour] = {'nominal_transfer': Hn, 'nominal_leak': Ln, 'nominal_gain': gn,
                         'transfer_min': H.min(0).tolist(), 'transfer_max': H.max(0).tolist(), 'transfer_sd': H.std(0).tolist(),
                         'leak_max': L.max(0).tolist(), 'gain_mean_per_group': G.mean(1).tolist(), 'gain_max_parity_per_group': G.max(1).tolist()}
            print('s2 %-6g %-5s nominal transfer %s | over groups min %s max %s | gain nominal %.3f, groups mean %.3f max %.3f' % (
                s2, colour, f3(Hn), f3(H.min(0)), f3(H.max(0)), np.mean(gn), G.mean(), G.max()), flush=True)
        res['s2'][str(s2)] = r
    # Monte Carlo noise for s2 = 0.01 and 1 at every group's positions, against the design's sum w^2 and the bound
    res['mc'] = {}
    for s2 in (0.01, 1.0):
        prior = 'prior@%g' % s2
        for colour in ('red', 'green'):
            st = ea.sites(pattern, colour)
            rows = []
            for g, d in enumerate(POS):
                mc = mc_noise(d, st, 2.5, prior, rng)
                rows.append({'g': g, 'mc_ring_ratio': mc, 'bound': ea.bound(d, pattern, colour)})
            res['mc']['%s-%s' % (prior, colour)] = rows
            mcr = np.array([x['mc_ring_ratio'] for x in rows])
            b = np.array([x['bound'] for x in rows])
            print('MC noise over nominal, %s %s: median per ring %s, max %s; bound median %.3f max %.3f' % (
                prior, colour, f3(np.median(mcr, 0)), f3(mcr.max(0)), np.median(b), b.max()), flush=True)
    # near-coincident sweep (red): member 2 at (1 - u, 0), u from 0 to 1 (u = 1 is member 1's parity)
    st = ea.sites(pattern, 'red')
    res['sweep'] = []
    for u in (0.0, 0.5, 0.7, 0.8, 0.9, 0.95, 0.97, 0.98, 0.99, 0.995, 1.0):
        d = ea.SEQ.copy()
        d[1] = [1.0 - u, 0.0]
        row = {'u': u, 'bound': ea.bound(d, pattern, 'red')}
        for s2 in (0.01, 0.1, 0.3, 1.0):
            g = [kernel.design(d, st, o, 2.5, 'prior@%g' % s2)[2] for o in ((0, 0), (0, 1), (1, 0), (1, 1))]
            row['gain@%g' % s2] = g
        res['sweep'].append(row)
        print('sweep u %.3f (distance to parity %.3f): bound %s | gain per parity s2 0.01 %s | 0.1 %s | 0.3 %s | 1 %s' % (
            u, 1 - u, '%.2f' % row['bound'] if np.isfinite(row['bound']) else 'inf',
            np.round(row['gain@0.01'], 2).tolist(), np.round(row['gain@0.1'], 2).tolist(), np.round(row['gain@0.3'], 2).tolist(),
            np.round(row['gain@1'], 2).tolist()), flush=True)
    json.dump(res, open(sys.argv[2], 'w'), indent=1)


if __name__ == '__main__':
    main()
