"""Lane p4-proto: is each member the same picture as the others (leave one member out)?

For member k, the four green aliases are solved from the other three members' six green lattices at their
fitted positions, and member k's two lattices are predicted from them. The transfer
    H_k(ring) = sum Re(V_k conj(V_pred)) / sum |V_pred|^2
reads 1 when member k is the same band-limited picture at its position; a member blurred by motion during
its exposure reads under 1, rising with frequency and stronger along the motion. Reported separately for
lattice frequencies with |f_y| > |f_x| (vertical detail, where vertical motion blurs) and |f_x| > |f_y|.

  python -X faulthandler member_loo.py <out.json> [--positions DIR] [--plant]

--plant: control on planted members (model: all four read 1; member 3 blurred 1 px in y: member 3 reads
under 1 on vertical detail only).
"""
import json
import multiprocessing as mp
import pathlib
import sys

import numpy as np

from common_p4 import ea, SCR

N, H2 = ea.N, ea.H2
fl = np.fft.fftfreq(H2) / 2.0
FLY, FLX = fl[:, None] * np.ones((1, H2)), fl[None, :] * np.ones((H2, 1))
FRL = np.hypot(FLY, FLX)
RINGS = [(0.03, 0.08), (0.08, 0.13), (0.13, 0.18), (0.18, 0.23)]
VERT = np.abs(FLY) > 1.5 * np.abs(FLX)
HORZ = np.abs(FLX) > 1.5 * np.abs(FLY)


def lattice_spectra(crops, d, st):
    crops = [np.asarray(c, float) for c in crops]
    m0 = crops[0].mean()
    crops = [c * (m0 / c.mean()) for c in crops]
    mu = float(np.mean([crops[k][cy::2, cx::2].mean() for k in range(4) for cy, cx in st]))
    V, who = [], []
    for k in range(4):
        for cy, cx in st:
            yy = cy + 2 * np.arange(H2) + d[k, 0]
            xx = cx + 2 * np.arange(H2) + d[k, 1]
            w = ea.taper(yy)[:, None] * ea.taper(xx)[None, :]
            V.append(np.fft.fft2((crops[k][cy::2, cx::2] - mu) * w))
            who.append(k)
    return np.stack(V, -1), np.array(who)


def loo(crops, d, st):
    V, who = lattice_spectra(crops, d, st)
    A = ea.system(d, st)                                             # (H2, H2, R, 4)
    out = {}
    for k in range(4):
        keep = who != k
        Ak, Vk = A[..., keep, :], V[..., keep]
        AH = np.conj(np.swapaxes(Ak, -1, -2))
        Mx = AH @ Ak
        Mx[..., np.arange(4), np.arange(4)] += ea.LAM
        Z = np.linalg.solve(Mx, AH @ Vk[..., None])
        P = (A[..., ~keep, :] @ Z)[..., 0]                            # (H2, H2, 2) predicted lattices of member k
        Y = V[..., ~keep]
        cross = (Y * np.conj(P)).real.sum(-1)
        pp = (np.abs(P) ** 2).sum(-1)
        rec = {}
        for nm, msk in (('vertical', VERT), ('horizontal', HORZ)):
            rec[nm] = [float(cross[msk & (FRL >= lo) & (FRL < hi)].sum() / pp[msk & (FRL >= lo) & (FRL < hi)].sum()) for lo, hi in RINGS]
        out[k] = rec
    return out


def one(args):
    gi, pdir = args
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    st = ea.sites(meta['pattern'], 'green')
    crops = np.load(SCR / 'crops' / ('g%02d.npy' % gi))
    ds = np.load(pathlib.Path(pdir) / ('g%02d-d.npy' % gi))
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured']
    rs = [loo(crops[t], ds[t], st) for t in tex]
    med = {k: {o: np.median([r[k][o] for r in rs], 0).tolist() for o in ('vertical', 'horizontal')} for k in range(4)}
    return gi, med


def plant():
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    pattern = meta['pattern']
    st = ea.sites(pattern, 'green')
    g1 = np.load(SCR / 'crops' / 'g01.npy')
    tex = [t for t, k in enumerate(meta['kind']) if k == 'textured'][:4]
    w = ea.taper(np.arange(N))[:, None] * ea.taper(np.arange(N))[None, :]
    lp = np.clip((0.44 - ea.FRN) / 0.04, 0, 1)
    rng = np.random.default_rng(9)
    d = ea.load_positions()[20]
    res = {}
    for case, blur in (('model', 0.0), ('member 3 blurred 1 px in y', 1.0), ('member 3 blurred 0.5 px in y', 0.5)):
        rs = []
        for t in tex:
            crops = [np.asarray(c, float) for c in g1[t]]
            tr = {}
            for colour in ('green', 'red', 'blue'):
                img = ea.nominal(crops, ea.sites(pattern, colour))
                mu = img[ea.P:N - ea.P, ea.P:N - ea.P].mean()
                tr[colour] = mu + np.fft.ifft2(np.fft.fft2((img - mu) * w) * lp).real
            pl = ea.plant_members(tr, d, pattern, rng)
            if blur:
                tb = {c: np.fft.ifft2(np.fft.fft2(im) * np.sinc(ea.FYN * blur)).real for c, im in tr.items()}
                pl[2] = ea.plant_members(tb, d, pattern, rng)[2]
            rs.append(loo(pl, d, st))
        res[case] = {k: {o: np.median([r[k][o] for r in rs], 0).tolist() for o in ('vertical', 'horizontal')} for k in range(4)}
        for k in range(4):
            print('plant %-30s member %d  vertical %s  horizontal %s' % (case, k + 1, ' / '.join('%.3f' % v for v in res[case][k]['vertical']),
                                                                     ' / '.join('%.3f' % v for v in res[case][k]['horizontal'])), flush=True)
    return res


def main():
    a = sys.argv[1:]
    opt = dict(zip(a[1::2], a[2::2]))
    out = {'rings_lattice_cycles_per_photosite': RINGS}
    if '--plant' in a:
        out['plant'] = plant()
    pdir = opt.get('--positions', str(SCR / 'fitted'))
    meta = json.load(open(SCR / 'crops' / 'meta.json'))
    out['groups'] = {}
    with mp.Pool(8) as pool:
        for gi, med in pool.imap(one, [(g, pdir) for g in range(meta['groups'])]):
            out['groups'][gi] = med
            print('g%02d ' % gi + ' | '.join('m%d v %s h %s' % (k + 1, ' '.join('%.3f' % v for v in med[k]['vertical'][1:]),
                                                                ' '.join('%.3f' % v for v in med[k]['horizontal'][1:])) for k in range(4)), flush=True)
    json.dump(out, open(a[0], 'w'), indent=1)


if __name__ == '__main__':
    main()
