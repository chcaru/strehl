"""Item 2: does pass B's step of 8 show over the same pass thinned to a step of 24?

    python finer.py FULL.tiff THIN.tiff WITNESS.tiff DEPTH.tif BODY.npy OUT.json [plant]

Fine detail: the green channel, a band-pass between about 0.12 and 0.4 cycles a px (Gaussian 0.7 px less Gaussian 1.6 px). A third render of
the same animal from other frames (pass A) is the witness: its noise is independent of both arms, so mean(arm x witness) over a cell is the
arm's true detail and holds no noise. Gain = sum(full x witness) / sum(thin x witness), each cell weighed by the witness's own detail.
The mean product is read at the peak of each cell's own cross-correlation with the witness (to 1/8 px), so that neither arm is charged for a
different placement. The causal control: a cell whose best focus lies on one of the thinned pass's own planes can gain little; one half way
between two of them can gain most. `plant` blurs FULL by 0.5 px first and must turn the gain under 1. Noise: the band's rms on cells of
flat ground (outside the outline) and the rms the witness does not share on dark skin.
"""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd


def band(g):
    return nd.gaussian_filter(g, .7) - nd.gaussian_filter(g, 1.6)


def shift(a, b):
    """How far b's content lies from a's, (dy, dx) px, from the peak of the cross-correlation of the bands (parabola)."""
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    a, b = (a - a.mean()) * w, (b - b.mean()) * w
    p = np.fft.ifft2(np.fft.fft2(b) * np.conj(np.fft.fft2(a))).real
    i = np.unravel_index(np.argmax(p), p.shape)
    out = []
    for ax in (0, 1):
        q = []
        for d in (-1, 0, 1):
            j = list(i)
            j[ax] = (j[ax] + d) % p.shape[ax]
            q.append(p[tuple(j)])
        n = p.shape[ax]
        out.append((i[ax] + n // 2) % n - n // 2 + .5 * (q[0] - q[2]) / (q[0] - 2 * q[1] + q[2]))
    return out


def place(ref, im, t=512):
    """An affine placement of im on ref from shifts of tiles, robust; returns im on ref's grid."""
    P, D = [], []
    a0, b0 = np.sqrt(np.abs(band(ref))), np.sqrt(np.abs(band(im)))      # the square root keeps a mirror patch from ruling a tile
    for y in range(t, ref.shape[0] - 2 * t, t):
        for x in range(t, ref.shape[1] - 2 * t, t):
            d = shift(a0[y:y + t, x:x + t], b0[y:y + t, x:x + t])
            if max(map(abs, d)) < 80:
                P.append((1, y + t / 2, x + t / 2))
                D.append(d)
    P, D = np.array(P), np.array(D)
    c = np.zeros((3, 2))
    c[0] = np.median(D, 0)
    k = np.hypot(*(P @ c - D).T) < 40
    for _ in range(15):
        c = np.linalg.lstsq(P[k], D[k], rcond=None)[0]
        e = np.hypot(*(P @ c - D).T)
        k = e < max(3 * np.median(e[k]), .15)
    print('placement: %d of %d tiles, median residual %.3f px, shift at the centre %s, scale %.6f' % (
        k.sum(), len(k), np.median(e[k]), (np.array([1, ref.shape[0] / 2, ref.shape[1] / 2]) @ c).round(2), 1 + (c[1, 0] + c[2, 1]) / 2))
    if np.abs((P @ c)).max() < .03:
        return im
    m = np.array([[1 + c[1, 0], c[2, 0]], [c[1, 1], 1 + c[2, 1]]])
    return nd.affine_transform(im, m, offset=c[0], order=3, output_shape=ref.shape, mode='nearest')


def peak(a, b):
    """Largest cross-correlation of two cells per px, over shifts within 2 px, read to 1/8 px."""
    s = a.shape[-1]
    c = np.fft.fft2(a) * np.conj(np.fft.fft2(b))
    t = np.arange(-16, 17) / 8
    e = np.exp(2j * np.pi * np.outer(t, np.arange(s) - s * (np.arange(s) > s // 2)) / s)
    v = np.einsum('ty,nyx,ux->ntu', e, c, e, optimize=True).real / s ** 4
    return v.reshape(len(a), -1).max(1)


def boot(n, d, reps=400):
    i = np.random.default_rng(1).integers(0, len(n), (reps, len(n)))
    return np.percentile(n[i].sum(1) / d[i].sum(1), [2.5, 97.5]).round(4).tolist()


def main(full, thin, wit, depth, body, out, *plant):
    F, T, W = (np.array(tifffile.memmap(f)[..., 1]) for f in (full, thin, wit))
    if plant:
        F = nd.gaussian_filter(F, .5)
    W = place(F, W)
    f, con = tifffile.imread(depth)
    s, k = 128, 8
    H, V = F.shape[0] // s, F.shape[1] // s
    H = min(H, f.shape[0] // k)
    win = np.outer(np.hanning(s), np.hanning(s)).astype(np.float32)
    cut = lambda v: v[:H * s, :V * s].reshape(H, s, V, s).swapaxes(1, 2).reshape(-1, s, s)      # noqa: E731
    q = lambda v: v[:H * k, :V * k].reshape(H, k, V, k).swapaxes(1, 2).reshape(H * V, -1)      # noqa: E731
    bF, bT, bW = (cut(band(v)) for v in (F, T, W))
    lv = np.median(cut(F).reshape(H * V, -1), 1)
    fw, tw = np.empty(H * V), np.empty(H * V)
    for i in range(0, H * V, 256):
        w = bW[i:i + 256] * win
        fw[i:i + 256], tw[i:i + 256] = peak(bF[i:i + 256] * win, w), peak(bT[i:i + 256] * win, w)
    ff, tt, ww = (((v * win) ** 2).mean((1, 2)) for v in (bF, bT, bW))
    F_, C_ = q(f), q(con)
    c = tw / np.sqrt(tt * ww)      # chosen by the thinned arm, so no choice favours the full one
    b = np.load(body)
    b = np.kron(b, np.ones((8, 8), bool))[:H * s, :V * s]
    ins = cut(np.pad(b, ((0, max(0, H * s - b.shape[0])), (0, max(0, V * s - b.shape[1]))))).mean((1, 2))
    good = (c > .5) & (np.median(C_, 1) > 0) & (F_.min(1) > 1) & (F_.max(1) < 167) & (ins == 1)
    ph = np.abs(F_ - 3 * np.round(F_ / 3)).mean(1)      # 0: on a plane the thinned pass has; 1.5: half way
    n, d = fw / ww, tw / ww
    r3 = lambda a: round(float(a), 4)      # noqa: E731
    res = {'cells of 128 px': int(good.sum()), 'gain all': [r3(n[good].sum() / d[good].sum()), boot(n[good], d[good])],
           'share of cells with gain over 1.05, under 0.95': [r3((n / d > 1.05)[good].mean()), r3((n / d < .95)[good].mean())], 'by distance': {}}
    for a, z in zip([0, .5, .65, .8, .95], [.5, .65, .8, .95, 1.5]):
        g = good & (ph >= a) & (ph < z)
        if g.sum() > 15:
            res['by distance']['%.2f to %.2f planes of 8 units' % (a, z)] = [int(g.sum()), r3(n[g].sum() / d[g].sum()), boot(n[g], d[g])]
    gr = ins == 0
    res['noise, ground: band rms, full, thin, ratio'] = [float('%.3g' % np.median(np.sqrt(v[gr]))) for v in (ff, tt)] + [r3(np.median(np.sqrt(ff[gr] / tt[gr])))]
    dk = (ins == 1) & (lv < np.percentile(lv[ins == 1], 25))
    lone = lambda aa, aw: np.sqrt(np.maximum(aa - aw ** 2 / ww, 1e-30))      # noqa: E731
    res['dark quarter of the body: band rms ratio; rms the witness does not share, ratio; shared ratio'] = [
        r3(np.median(np.sqrt(ff / tt)[dk])), r3(np.median((lone(ff, fw) / lone(tt, tw))[dk])), r3(np.median((fw / tw)[dk]))]
    print(json.dumps(res))
    json.dump(res, open(out, 'w'), indent=1)
    np.savez_compressed(out.replace('.json', '.npz'), n=n, d=d, good=good, ph=ph, lv=lv, c=c, ff=ff, tt=tt, ins=ins)


if __name__ == '__main__':
    main(*sys.argv[1:])
