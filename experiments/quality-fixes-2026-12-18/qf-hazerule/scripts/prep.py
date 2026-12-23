"""The reviewer's own replay of the pyramid fold, part 1: what every arm shares. Written from pyramid.rs, not from the author's fold.py.

    python prep.py <rect> <out folder> [noise]        about 3 GB; under locked.py

All twelve site planes, no site lift (the clamp then acts on the same planes). Levels 0 and 1 are folded here once and for all, since the rule acts from
level 2. For levels 2 to the base every plane's weight, band and evidence are kept, so an arm is one weighted sum. `noise`: adds normal noise of the
frame's own variance to every site plane (what an arm lets through).
Written: <out>/r<rect>.npz
"""
import pathlib
import re
import sys

import numpy as np
import torch
import torch.nn.functional as TF

torch.set_num_threads(10)
D = pathlib.Path('C:/strehl-scratch/impl/qf-haze/dump')
RECTS = [(1024, 1792, 1280, 1376), (512, 0, 1280, 1152), (3456, 1792, 1280, 1152)]
NB = 7
GATE = 2.0
SNR = 64.0
B5 = torch.tensor([1., 4., 6., 4., 1.]) / 16


def blur5(v, st):
    """v: c x h x w. The 1 4 6 4 1 kernel both ways, edges repeated, every st-th sample."""
    c = v.shape[0]
    v = TF.pad(v[None], (2, 2, 2, 2), mode='replicate')
    v = TF.conv2d(v, B5.view(1, 1, 1, 5).expand(c, 1, 1, 5), stride=(1, st), groups=c)
    return TF.conv2d(v, B5.view(1, 1, 5, 1).expand(c, 1, 5, 1), stride=(st, 1), groups=c)[0]


def up(v, h, w):
    """Even samples 1 6 1 over 8, odd samples the mean of the two beside them, edges repeated."""
    for ax, n in ((2, w), (1, h)):
        m = v.shape[ax]
        i = torch.arange(m)
        a, b = v.index_select(ax, (i - 1).clamp(min=0)), v.index_select(ax, (i + 1).clamp(max=m - 1))
        e, o = .125 * a + .75 * v + .125 * b, .5 * (v + b)
        s = list(v.shape)
        s[ax] = 2 * m
        v = torch.stack([e, o], ax + 1).reshape(s).narrow(ax, 0, n)
    return v


def gauss(v):
    g = [v]
    for _ in range(NB):
        g.append(blur5(g[-1], 2))
    return g


def lap(g):
    return [a - up(b, *a.shape[1:]) for a, b in zip(g[:-1], g[1:])] + [g[-1]]


def frames():
    """(beta, p) of every frame of the last pass, in plane order."""
    o = []
    for q in open(D / 'notes.txt'):
        m = re.match(r'frame pass 2 n (\d+) acc \d+ beta \[(.*?)\] p \[(.*?)\] gate 2 ratio 2$', q.strip())
        if m:
            assert int(m[1]) == len(o)
            o.append(([float(v) for v in m[2].split(',')], [float(v) for v in m[3].split(',')]))
    return o


def main():
    r, out, noisy = int(sys.argv[1]), pathlib.Path(sys.argv[2]), len(sys.argv) > 3
    _, _, w, h = RECTS[r]
    fr = frames()
    n = len(fr)
    W, L, E = [None] * (NB + 1), [None] * (NB + 1), {}
    num, den, mean = [None, None], [None, None], [None, None]
    lo = hi = None
    for j, (beta, p) in enumerate(fr):
        v = torch.from_numpy(np.fromfile(D / ('p2-f%03d-r%d.f32' % (j, r)), np.float32).reshape(13, h, w))
        s, var = v[:12], v[12:]
        if noisy:
            s = s + torch.randn(s.shape, generator=torch.Generator().manual_seed(1000 + j)) * var.clamp(min=0).sqrt()
        lo = s.clone() if lo is None else torch.minimum(lo, s)
        hi = s.clone() if hi is None else torch.maximum(hi, s)
        gl, gv, bs = lap(gauss(.5 * (s[1:2] + s[2:3]))), gauss(var), lap(gauss(s))
        ev = own = None
        for k in range(NB):
            e = blur5(gl[k] ** 2, 1)
            bv = beta[k] * gv[k].clamp(min=0)
            unit = bv.clamp(min=1.)
            ev = e / unit if ev is None else 2 * blur5(ev, 2) + e / unit
            floor = GATE * bv
            ex = (unit * ev / (2 ** (k + 1) - 1) - floor).clamp(min=0)
            x = ex / floor.clamp(min=1.) / SNR
            wt = torch.where(ex > 0, torch.exp((p[k] * torch.log(x.clamp(min=1e-38))).clamp(-60, 80)), torch.zeros_like(x)).double()
            if k <= 2:          # the band's own evidence, alone, carried down to every coarser grid
                own = e / unit
                g = own
                for q in range(k, NB + 1):
                    if q > k:
                        g = blur5(g, 2)
                    if q >= 2:
                        E.setdefault((k, q), torch.empty((n, *g.shape[1:])))[j] = g[0]
            if k < 2:
                if num[k] is None:
                    num[k], den[k], mean[k] = torch.zeros_like(bs[k], dtype=torch.float64), torch.zeros_like(wt), torch.zeros_like(bs[k])
                num[k] += wt * bs[k]
                den[k] += wt
                mean[k] += bs[k] / n
            else:
                if W[k] is None:
                    W[k], L[k] = torch.empty((n, *wt.shape[1:])), torch.empty((n, *bs[k].shape))
                W[k][j], L[k][j] = wt[0].float(), bs[k]
        if L[NB] is None:
            L[NB] = torch.empty((n, *bs[NB].shape))
        L[NB][j] = bs[NB]
    res = {'lo': lo, 'hi': hi, 'beta2': torch.tensor([b[0][2] for b in fr])}
    for k in range(NB + 1):
        f = D / ('finish3-blend%d-r%d.f32' % (k, r))
        f = f if f.exists() else D / ('finish2-blend%d-r%d.f32' % (k, r))
        sz = lo.shape[1:] if k == 0 else (mean[1].shape[1:] if k == 1 else L[k].shape[2:])
        bl = torch.from_numpy(np.fromfile(f, np.float32).reshape(sz)) if f.exists() else torch.ones(sz)
        res['blend%d' % k] = bl
        if k < 2:
            sel = (num[k] / den[k].clamp(min=1e-300)).float()
            res['fine%d' % k] = torch.where(den[k] > 0, mean[k] + bl * (sel - mean[k]), mean[k])
        else:
            res['L%d' % k] = L[k]
            if k < NB:
                res['W%d' % k] = W[k]
    for (a, q), e in E.items():
        res['e%d_%d' % (a, q)] = e
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / ('r%d.npz' % r), **{k: v.numpy() for k, v in res.items()})
    print('rect', r, 'planes', n, 'written', flush=True)


if __name__ == '__main__':
    main()
