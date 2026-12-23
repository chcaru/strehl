"""Question 1: how much true fine detail does pass B lose as its planes are thinned to a step of 24, 48 and 96 units?

    python dose.py OUT.json CELL FULL.tiff WITNESS.tiff DEPTH.tif BODY.npy N=THIN.tiff [N=THIN.tiff ...] [plant]

Differs from the author's finer.py in four choices. (1) Cells are chosen by the witness and the full arm, never by a thinned one: a cell that
thinning has blurred must stay in. (2) Three bands apart (0.10-0.18, 0.18-0.28, 0.28-0.40 cycles a px): blur takes the finest first. (3) The
distance of a cell to the nearest plane kept is read in units, for each thinning; and with the kept planes moved by half a step (the wrong
planes: the trend must turn round). (4) Cells are sorted by the slope of the depth map, before any arm is read.
Gain = sum Re(arm x conj witness) / sum Re(full x conj witness) over a band, each cell registered on the witness first (1/8 px), so a placement
difference costs neither. Bootstrap over cells. `plant` blurs the first thinned arm's file by 0.5 px instead of reading it (the measure must fall)."""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

import finer as fp

BANDS = [(.10, .18), (.18, .28), (.28, .40)]


def main(out, s, full, wit, depth, body, *arms):
    s = int(s)
    plant = arms[-1] == 'plant'
    arms = [a.split('=') for a in (arms[:-1] if plant else arms)]

    F = np.array(tifffile.memmap(full)[..., 1])
    W = fp.place(F, np.array(tifffile.memmap(wit)[..., 1]))
    f, con = tifffile.imread(depth)
    k = s // 16
    H, V = min(F.shape[0] // s, f.shape[0] // k), min(F.shape[1] // s, f.shape[1] // k)
    win = np.outer(np.hanning(s), np.hanning(s)).astype(np.float32)
    fr = np.fft.fftfreq(s)
    rad = np.hypot(fr[:, None], fr[None])
    mask = np.array([(rad >= a) & (rad < b) for a, b in BANDS])
    ph = np.exp(2j * np.pi * np.outer(np.arange(-16, 17) / 8, fr))

    def spec(v):
        c = v[:H * s, :V * s].reshape(H, s, V, s).swapaxes(1, 2).reshape(-1, s, s)
        c = c - c.mean((1, 2), keepdims=True)
        return np.fft.fft2(c * win).astype(np.complex64)

    sW = spec(W)
    pW = np.stack([(np.abs(sW) ** 2 * m).sum((1, 2)) for m in mask], 1)

    def read(v):
        sp = spec(v)
        x = sp * np.conj(sW)
        r = np.empty((len(x), 3), np.float32)
        for i in range(0, len(x), 512):
            c = x[i:i + 512]
            t = np.einsum('ty,nyx,ux->ntu', ph, c * mask.any(0), ph, optimize=True).real
            j = t.reshape(len(c), -1).argmax(1)
            a, b = np.divmod(j, 33)
            c = c * (ph[a][:, :, None] * ph[b][:, None, :])
            r[i:i + 512] = np.stack([(c.real * m).sum((1, 2)) for m in mask], 1)
        return r, np.stack([(np.abs(sp) ** 2 * m).sum((1, 2)) for m in mask], 1)

    xF, pF = read(F)
    q = lambda v: v[:H * k, :V * k].reshape(H, k, V, k).swapaxes(1, 2).reshape(H * V, k, k)      # noqa: E731
    d, cn = q(f), q(con)
    gy, gx = np.gradient(nd.median_filter(f, 3))
    slope = np.median(np.hypot(q(gy), q(gx)).reshape(H * V, -1), 1) * 8 / 16          # focus units a px
    span = (d.max((1, 2)) - d.min((1, 2))) * 8
    b = np.kron(np.load(body), np.ones((8, 8), bool))
    b = np.pad(b, ((0, max(0, H * s - b.shape[0])), (0, max(0, V * s - b.shape[1]))))[:H * s, :V * s]
    ins = b.reshape(H, s, V, s).mean((1, 3)).ravel()
    ground = np.median(pW[ins == 0], 0)
    ok = (ins == 1) & (cn.min((1, 2)) > 0) & (d.min((1, 2)) > 1) & (d.max((1, 2)) < 167)
    corr = xF.sum(1) / np.sqrt(pF.sum(1) * pW.sum(1))
    good = ok & (pW[:, 2] > 50 * ground[2]) & (corr > .7)
    cen = np.median(d.reshape(H * V, -1), 1)
    sl = np.percentile(slope[good], [0, 50, 80, 95, 100])
    rng = np.random.default_rng(3)

    def gain(a, k, w=None):
        """Sum ratio, each cell weighed by one over the witness's own power, so that a few bright glints do not rule."""
        i = np.where(k)[0]
        n, m = a[i] / pW[i], xF[i] / pW[i]
        if len(i) < 25:
            return None
        g = n.sum(0) / m.sum(0)
        j = rng.integers(0, len(i), (300, len(i)))
        bs = n[j].sum(1) / m[j].sum(1)
        return {'cells': len(i), 'gain': g.round(4).tolist(), 'half width of the 95 % range': ((np.percentile(bs, 97.5, 0) - np.percentile(bs, 2.5, 0)) / 2).round(4).tolist()}

    res = {'cell px': s, 'cells': int(good.sum()), 'bands, cycles a px': BANDS, 'slope classes, units a px': sl.round(3).tolist(), 'arms': {}}
    keep = dict(good=good, cen=cen, slope=slope, span=span, xF=xF, pF=pF, pW=pW, ins=ins, H=H, V=V)
    for n, p in arms:
        v = nd.gaussian_filter(F, .5) if plant else np.array(tifffile.memmap(p)[..., 1])
        x, pw = read(v)
        name, n = n, int(''.join(c for c in n if c.isdigit()))
        keep['x' + name], keep['p' + name] = x, pw
        r = {'all': gain(x, good)}
        dist = lambda off: np.abs(cen + off - n * np.round((cen + off) / n)) * 8      # noqa: E731
        lim = n * 4
        ed = np.linspace(0, lim, 5)
        thin_cell = good & (span < max(16, lim))
        r['by distance to the nearest kept plane, units (cells whose own depth spans under %d)' % max(16, lim)] = {'%g-%g' % (a, z): gain(x, thin_cell & (dist(0) >= a) & (dist(0) <= z)) for a, z in zip(ed, ed[1:])}
        r['the same with the wrong planes (half a step off)'] = {'%g-%g' % (a, z): gain(x, thin_cell & (dist(n / 2) >= a) & (dist(n / 2) <= z)) for a, z in zip(ed, ed[1:])}
        r['by slope'] = {'%.2f-%.2f units a px' % (a, z): gain(x, good & (slope >= a) & (slope <= z)) for a, z in zip(sl, sl[1:])}
        g = ins == 0
        r['ground, power of the bands: arm over full, amplitude'] = np.sqrt(np.median(pw[g] / pF[g], 0)).round(3).tolist()
        rr = (x / xF)[good]
        r['share of cells under 0.95, over 1.05, finest band'] = [round(float((rr[:, 2] < .95).mean()), 3), round(float((rr[:, 2] > 1.05).mean()), 3)]
        res['arms'][name] = r
    print(json.dumps(res, indent=1))
    json.dump(res, open(out, 'w'), indent=1)
    np.savez_compressed(out.replace('.json', '.npz'), **keep)


if __name__ == '__main__':
    main(*sys.argv[1:])
