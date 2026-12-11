"""Lane p4-proto: member positions fitted to the exact model itself (no binning).

Green gives eight period-two lattices for four aliases. For trial positions d (members 2-4; member 1 is the
origin) the least-squares fit of the four aliases leaves a residual; the positions that minimise it are the
ones under which the members are most nearly one band-limited picture. Unlike the 2 x 2 binned phase
correlation (rig/memberstack.py, ea.refine) this uses every green sample and no cell whose content aliases.

  python -X faulthandler fitpos.py fit <out.npy-dir> [--workers 8]      # every group, every textured tile
  python -X faulthandler fitpos.py plant <out.json>                     # control on planted members

The lattice spectra are taken once with the taper at the starting positions (a change of 0.05 photosite
moves a 48 px taper by nothing that matters); the residual is evaluated on a fixed random subset of lattice
frequencies between 0.03 and 0.20 cycles/photosite, where the signal is strong and the in-band aliases are
well posed.
"""
import json
import multiprocessing as mp
import sys

import numpy as np
from scipy.optimize import least_squares

from common_p4 import ea, SCR

N, H2 = ea.N, ea.H2
fl = np.fft.fftfreq(H2) / 2.0
FRL = np.hypot(fl[:, None], fl[None, :])
_rng = np.random.default_rng(3)
SEL = np.argwhere((FRL >= 0.03) & (FRL < 0.20))
SEL = SEL[_rng.choice(len(SEL), 6000, replace=False)]
SY, SX = SEL[:, 0], SEL[:, 1]


def spectra(crops, d, st):
    crops = [np.asarray(c, float) for c in crops]
    m0 = crops[0].mean()
    crops = [c * (m0 / c.mean()) for c in crops]
    mu = float(np.mean([crops[k][cy::2, cx::2].mean() for k in range(4) for cy, cx in st]))
    V = []
    for k in range(4):
        for cy, cx in st:
            yy = cy + 2 * np.arange(H2) + d[k, 0]
            xx = cx + 2 * np.arange(H2) + d[k, 1]
            w = ea.taper(yy)[:, None] * ea.taper(xx)[None, :]
            V.append(np.fft.fft2((crops[k][cy::2, cx::2] - mu) * w)[SY, SX])
    return np.stack(V, -1)                                          # (S, R)


FY = np.stack([ea.FYN[SY + ay * H2, SX + ax * H2] for ay, ax in ea.ALIAS], -1)    # (S, 4)
FX = np.stack([ea.FXN[SY + ay * H2, SX + ax * H2] for ay, ax in ea.ALIAS], -1)
LAMS = ea.LAM[SY, SX]                                               # (S, 4)


def residual(params, V, st):
    d = np.vstack([[0.0, 0.0], params.reshape(3, 2)])
    rows = []
    for k in range(4):
        for cy, cx in st:
            rows.append(0.25 * np.exp(2j * np.pi * (FY * (cy + d[k, 0]) + FX * (cx + d[k, 1]))))
    A = np.stack(rows, -2)                                          # (S, R, 4)
    AH = np.conj(np.swapaxes(A, -1, -2))
    Mx = AH @ A
    Mx[..., np.arange(4), np.arange(4)] += LAMS
    Z = np.linalg.solve(Mx, AH @ V[..., None])
    R = V - (A @ Z)[..., 0]
    return np.concatenate([R.real.ravel(), R.imag.ravel()])


def fit(crops, d0, st):
    V = spectra(crops, d0, st)
    r0 = residual(d0[1:].ravel(), V, st)
    sol = least_squares(residual, d0[1:].ravel(), args=(V, st), x_scale=0.05, diff_step=1e-4, xtol=1e-6)
    d = np.vstack([[0.0, 0.0], sol.x.reshape(3, 2)])
    return d, float((r0 ** 2).sum()), float((sol.fun ** 2).sum())


def one(gi):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    st = ea.sites(meta['pattern'], 'green')
    crops = np.load(SCR / 'crops' / ('g%02d.npy' % gi))
    ds = np.load(SCR / 'planes' / ('g%02d-d.npy' % gi))           # what the prototype used
    out = ds.copy()
    cost = np.zeros((crops.shape[0], 2))
    for t, kind in enumerate(meta['kind']):
        if kind != 'textured':
            continue
        d, c0, c1 = fit(crops[t], ds[t], st)
        out[t] = d
        cost[t] = (c0, c1)
    return gi, out, cost


def cmd_fit(outdir, workers):
    import pathlib
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    with mp.Pool(workers) as pool:
        for gi, d, cost in pool.imap_unordered(one, range(meta['groups'])):
            np.save(outdir / ('g%02d-d.npy' % gi), d)
            tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
            old = np.load(SCR / 'planes' / ('g%02d-d.npy' % gi))[tex]
            dd = d[tex] - old
            print('g%02d fitted minus refined, median over tiles %s, tile spread of fitted %s, cost ratio median %.3f' % (
                gi, np.round(np.median(dd, 0)[1:], 3).tolist(), np.round(d[tex].std(0)[1:], 3).tolist(),
                float(np.median(cost[tex, 1] / cost[tex, 0]))), flush=True)


def cmd_plant(outp):
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    pattern = meta['pattern']
    st = ea.sites(pattern, 'green')
    g1 = np.load(SCR / 'crops' / 'g01.npy')
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:6]
    w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
    lp = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
    rng = np.random.default_rng(5)
    pos = ea.load_positions()
    res = {}
    for case in ('model', 'member 3 blurred 1 px in y'):
        errs = []
        for t in tex:
            crops = [np.asarray(c, float) for c in g1[t]]
            tr = {}
            for colour in ('green', 'red', 'blue'):
                img = ea.nominal(crops, ea.sites(pattern, colour))
                mu = img[ea.P:N - ea.P, ea.P:N - ea.P].mean()
                tr[colour] = mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
            for g in (0, 10, 12, 29):
                d = pos[g]
                pl = ea.plant_members(tr, d, pattern, rng, noise=True)
                if case != 'model':
                    tb = {c: np.fft.ifft2(np.fft.fft2(im) * np.sinc(ea.FYN * 1.0)).real for c, im in tr.items()}
                    pl[2] = ea.plant_members(tb, d, pattern, rng, noise=True)[2]
                start = d + rng.uniform(-0.08, 0.08, d.shape) * (np.arange(4) > 0)[:, None]
                df, _, _ = fit(pl, start, st)
                ref = ea.refine([np.asarray(c, float) for c in pl], d)
                errs.append((df[1:] - d[1:], ref[1:] - d[1:]))
        e = np.array(errs)                                          # (n, 2 methods, 3, 2)
        res[case] = {'fitted_rms_y_x': np.sqrt((e[:, 0] ** 2).mean((0, 1))).tolist(), 'fitted_max': float(np.abs(e[:, 0]).max()),
                     'binned_refine_rms_y_x': np.sqrt((e[:, 1] ** 2).mean((0, 1))).tolist(), 'binned_refine_max': float(np.abs(e[:, 1]).max())}
        print('plant %-28s fitted error rms (y, x) %s max %.4f | binned refine rms %s max %.4f' % (
            case, np.round(res[case]['fitted_rms_y_x'], 4).tolist(), res[case]['fitted_max'],
            np.round(res[case]['binned_refine_rms_y_x'], 4).tolist(), res[case]['binned_refine_max']), flush=True)
    json.dump(res, open(outp, 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'fit':
        opt = dict(zip(sys.argv[3::2], sys.argv[4::2]))
        cmd_fit(sys.argv[2], int(opt.get('--workers', 8)))
    elif sys.argv[1] == 'plant':
        cmd_plant(sys.argv[2])
