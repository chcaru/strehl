"""Lane p4-proto: does a group obey the exact assembly's model? Green has eight lattices for four aliases, so
the least-squares fit leaves a residual with (8 - aliases in band) degrees of freedom per lattice frequency.
If the members are rigid displacements of one band-limited picture at the given positions, the residual is
sensor noise: its power over the noise prediction reads 1. Blur that differs between members, motion
inside a tile, or wrong positions raise it.

  python -X faulthandler consistency.py <out.json> [--groups 0,1,...] [--plant]

Noise prediction per lattice sample: var = GAIN * level + (READ * GAIN)^2 in DN (ea's constants), times the
sum of the squared taper, times the residual's degrees of freedom at that frequency. Reported per textured
tile and as a median over tiles, by lattice-frequency ring (cycles/photosite, the lattice's band is 0 to
0.25 per axis). Controls (--plant): planted members that obey the model must read about 1; the same with one
member blurred by a 1 px box in y (motion during its exposure) and with one member's position wrong by
0.1 photosite must read above 1.
"""
import json
import sys

import numpy as np

from common_p4 import ea, SCR

N, H2 = ea.N, ea.H2
RINGS = [(0.0, 0.05), (0.05, 0.10), (0.10, 0.15), (0.15, 0.20), (0.20, 0.36)]
fl = np.fft.fftfreq(H2) / 2.0                                       # lattice frequency in cycles/photosite
FRL = np.hypot(fl[:, None], fl[None, :])


def residual_ratio(crops, d, st):
    crops = [np.asarray(c, float) for c in crops]
    m0 = crops[0].mean()
    crops = [c * (m0 / c.mean()) for c in crops]
    mu = float(np.mean([crops[k][cy::2, cx::2].mean() for k in range(4) for cy, cx in st]))
    V, W2 = [], []
    for k in range(4):
        for cy, cx in st:
            yy = cy + 2 * np.arange(H2) + d[k, 0]
            xx = cx + 2 * np.arange(H2) + d[k, 1]
            w = ea.taper(yy)[:, None] * ea.taper(xx)[None, :]
            V.append(np.fft.fft2((crops[k][cy::2, cx::2] - mu) * w))
            W2.append(float((w ** 2).sum()))
    V = np.stack(V, -1)
    A = ea.system(d, st)
    AH = np.conj(np.swapaxes(A, -1, -2))
    Mx = AH @ A
    idx = np.arange(4)
    Mx[..., idx, idx] += ea.LAM
    Z = np.linalg.solve(Mx, (AH @ V[..., None]))[..., 0]
    R = V - (A @ Z[..., None])[..., 0]
    rp = (np.abs(R) ** 2).sum(-1)
    dof = len(V[0, 0]) - ea.INBAND.sum(-1)
    var = ea.GAIN * max(mu, 0) + (ea.READ * ea.GAIN) ** 2
    pred = var * np.mean(W2) * dof
    out = []
    for lo, hi in RINGS:
        m = (FRL >= lo) & (FRL < hi) & (dof > 0)
        out.append(float(rp[m].sum() / pred[m].sum()))
    return out


def plant_checks():
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    pattern = meta['pattern']
    st = ea.sites(pattern, 'green')
    g0 = np.load(SCR / 'crops' / 'g01.npy')
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:4]
    w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
    lp = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
    rng = np.random.default_rng(11)
    pos = ea.load_positions()
    res = {}
    for name in ('model', 'member 3 blurred 1 px in y', 'member 3 position off 0.1 in y', 'member 3 position off 0.03 in y'):
        vals = []
        for t in tex:
            crops = [np.asarray(c, float) for c in g0[t]]
            tr = {}
            for colour in ('green', 'red', 'blue'):
                img = ea.nominal(crops, ea.sites(pattern, colour))
                mu = img[ea.P:N - ea.P, ea.P:N - ea.P].mean()
                tr[colour] = mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
            for g in (11, 20):
                d = pos[g]
                pl = ea.plant_members(tr, d, pattern, rng, noise=False)
                if name.startswith('member 3 blurred'):
                    # member 3 sees the picture averaged over a 1 px move in y during its exposure
                    tb = {}
                    for colour, img in tr.items():
                        F = np.fft.fft2(img)
                        tb[colour] = np.fft.ifft2(F * np.sinc(ea.FYN * 1.0)).real
                    pl[2] = ea.plant_members(tb, d, pattern, rng, noise=False)[2]
                for k in range(4):
                    var = ea.GAIN * np.maximum(pl[k], 0) + (ea.READ * ea.GAIN) ** 2
                    pl[k] = pl[k] + rng.standard_normal((N, N)) * np.sqrt(var)
                dd = d.copy()
                if 'off 0.1' in name:
                    dd[2, 0] += 0.1
                if 'off 0.03' in name:
                    dd[2, 0] += 0.03
                vals.append(residual_ratio(pl, dd, st))
        res[name] = np.median(vals, 0).tolist()
        print('plant, %-34s residual over noise by ring %s' % (name, ' / '.join('%.2f' % v for v in res[name])), flush=True)
    return res


def main():
    a = sys.argv[1:]
    opt = dict(zip(a[1::2], a[2::2]))
    out = {'rings': RINGS}
    if '--plant' in a:
        out['plant'] = plant_checks()
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    st = ea.sites(meta['pattern'], 'green')
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    flat = [t for t, k in enumerate(meta['kind']) if k == 'flat'][:6]
    groups = [int(g) for g in opt['--groups'].split(',')] if '--groups' in opt else list(range(meta['groups']))
    out['groups'] = {}
    for gi in groups:
        crops = np.load(SCR / 'crops' / ('g%02d.npy' % gi))
        ds = np.load(SCR / 'planes' / ('g%02d-d.npy' % gi))
        tx = [residual_ratio(crops[t], ds[t], st) for t in tex]
        fx = [residual_ratio(crops[t], ds[t], st) for t in flat]
        out['groups'][gi] = {'textured_median': np.median(tx, 0).tolist(), 'textured_max': np.max(tx, 0).tolist(), 'flat_median': np.median(fx, 0).tolist()}
        print('g%02d textured median %s  max %s  | flat %s' % (gi, ' / '.join('%.2f' % v for v in np.median(tx, 0)),
                                                           ' / '.join('%.2f' % v for v in np.max(tx, 0)),
                                                           ' / '.join('%.2f' % v for v in np.median(fx, 0))), flush=True)
    json.dump(out, open(a[0], 'w'), indent=1)


if __name__ == '__main__':
    main()
