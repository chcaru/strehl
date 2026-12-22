"""The program's fold on a crop, for looking inside it: every plane's weight and coefficient at every pyramid level.

A replay of strehl-core's pyramid.rs (soft power, hard floor, pooled evidence, ensemble gate, weighted base) on the planes the device
folded (the dump of the lane's diagnostic build). It works on the mean of each colour's four sites, which is the first plane of the site
lift and is folded linearly, so it equals the mean of the program's four finished site planes wherever no clamp acts.
`check.py` compares it with what the device gave back; nothing here may be believed before that agrees.

Dump files: p<pass>-f<nnn>-r<r>.f32 (12 site planes, then the luma variance), finish<n>-r<r>.f32 (12 planes, clamped),
finish<n>-blend<k>-r<r>.f32, notes.txt. the last n is the whole stack (the two before it are the
half-stacks).
"""
import pathlib
import re

import numpy as np
import torch
import torch.nn.functional as TF

torch.set_num_threads(8)
D = pathlib.Path('C:/strehl-scratch/impl/qf-haze/dump')
RECTS = [(1024, 1792, 1280, 1376), (512, 0, 1280, 1152), (3456, 1792, 1280, 1152)]        # x, y, w, h in level-0 px (one per 2 x 2 picture px)
SLOTS = {'r': [0, 6, 8, 10], 'g': [4, 1, 2, 11], 'b': [5, 7, 9, 3]}
KER = torch.tensor([1., 4., 6., 4., 1.]) / 16
SNR_REF = 64.


def notes(pas):
    """Per folded frame of that pass: (accumulator, beta per level, p per level, gate, ratio)."""
    out = []
    for line in open(D / 'notes.txt'):
        m = re.match(r'frame pass (\d+) n (\d+) acc (\d+) beta \[(.*?)\] p \[(.*?)\] gate (\S+) ratio (\S+)', line)
        if m and int(m[1]) == pas:
            out.append((int(m[3]), [float(v) for v in m[4].split(',')], [float(v) for v in m[5].split(',')], float(m[6]), float(m[7])))
    return out


def last():
    """(pass, finish number) of the whole stack: the last finish of all."""
    m = [re.match(r'finish (\d+) pass (\d+)', line) for line in open(D / 'notes.txt')]
    m = [q for q in m if q][-1]
    return int(m[2]), int(m[1])


def raw(name, r, n):
    x, y, w, h = RECTS[r]
    return torch.from_numpy(np.fromfile(D / ('%s-r%d.f32' % (name, r)), np.float32).reshape(n, h, w))


def smooth(v, stride=1):
    v = TF.pad(v[None, None], (2, 2, 2, 2), mode='replicate')
    v = TF.conv2d(v, KER.view(1, 1, 1, 5), stride=(1, stride))
    return TF.conv2d(v, KER.view(1, 1, 5, 1), stride=(stride, 1))[0, 0]


def reduce(v):
    return smooth(v, 2)


def _up(v, n):
    """Along the last axis, to n samples: even [1 6 1]/8, odd [1 1]/2, edges repeated."""
    p = TF.pad(v[None], (1, 1), mode='replicate')[0]
    e = .125 * p[:, :-2] + .75 * p[:, 1:-1] + .125 * p[:, 2:]
    o = .5 * (p[:, 1:-1] + p[:, 2:])
    return torch.stack([e, o], -1).reshape(v.shape[0], -1)[:, :n]


def expand(v, shape):
    return _up(_up(v, shape[1]).T.contiguous(), shape[0]).T.contiguous()


def gauss(v, nb=7):
    g = [v]
    for _ in range(nb):
        g.append(reduce(g[-1]))
    return g


def lap(g):
    return [a - expand(b, a.shape) for a, b in zip(g[:-1], g[1:])] + [g[-1]]


def weights(luma, var, beta, p, gate, ratio, unit_min=1.):
    """One plane's weight at each level, base last; also each band's own evidence (energy in noise units, not pooled)."""
    L, V = lap(gauss(luma)), gauss(var)
    W, E = [], []
    ev = None
    for k in range(len(L) - 1):
        sq = smooth(L[k] ** 2)
        bv = beta[k] * V[k].clamp(min=0)
        unit = bv.clamp(min=unit_min)
        ev = sq / unit if k == 0 else ratio * reduce(ev) + sq / unit
        levels = k + 1. if ratio == 1 else (ratio ** (k + 1) - 1) / (ratio - 1)
        floor = gate * bv
        ex = (unit * ev / levels - floor).clamp(min=0)
        x = ex / floor.clamp(min=1.) / SNR_REF
        w = torch.where(ex > 0, torch.exp((p[k] * torch.log(x.clamp(min=1e-30))).clamp(-60, 80)), torch.zeros_like(x))
        W.append(w)
        E.append(sq / unit)
    W.append(reduce(W[-1]))
    return W, E


class Stack:
    """All planes of one rectangle: S.W[k][j], S.L[c][k][j], S.G[c][k][j] (Gaussian), site range, blend per level."""

    def __init__(self, r, pas=0, colours='g', gaussians=True, evidence=False):
        pas = pas or last()[0]
        n = notes(pas)
        self.r, self.n = r, len(n)
        self.W, self.L, self.G, self.E = None, {}, {}, None
        for j, (acc, beta, p, gate, ratio) in enumerate(n):
            v = raw('p%d-f%03d' % (pas, j), r, 13)
            s = v[:12]
            self.site_lo = s.clone() if j == 0 else torch.minimum(self.site_lo, s)
            self.site_hi = s.clone() if j == 0 else torch.maximum(self.site_hi, s)
            W, E = weights(.5 * (s[1] + s[2]), v[12], beta, p, gate, ratio)
            if self.W is None:
                new = lambda like: [torch.empty((self.n, *w.shape)) for w in like]  # noqa: E731
                self.W, self.E = new(W), new(E) if evidence else None
                self.L = {c: new(W) for c in colours}
                self.G = {c: new(W) for c in colours} if gaussians else {}
            for k, w in enumerate(W):
                self.W[k][j] = w
            if evidence:
                for k, e in enumerate(E):
                    self.E[k][j] = e
            for c in colours:
                g = gauss(s[SLOTS[c]].mean(0))
                for k, q in enumerate(lap(g)):
                    self.L[c][k][j] = q
                    if gaussians:
                        self.G[c][k][j] = g[k]
        self.p = n[0][2]
        self.blend = []
        for k in range(8):
            f = D / ('finish%d-blend%d-r%d.f32' % (last()[1], k, r))
            self.blend.append(torch.from_numpy(np.fromfile(f, np.float32).reshape(self.W[k].shape[1:])) if f.exists() else None)

    def bands(self, c='g', W=None, blend=True):
        """The merged coefficient at each level, base last."""
        W = self.W if W is None else W
        out = []
        for k, (w, lv) in enumerate(zip(W, self.L[c])):
            num, den = torch.zeros(w.shape[1:], dtype=torch.float64), torch.zeros(w.shape[1:], dtype=torch.float64)
            for j in range(self.n):
                num += w[j].double() * lv[j]
                den += w[j]
            mean = lv.mean(0)
            sel = (num / den.clamp(min=1e-300)).float()
            b = self.blend[k] if blend and self.blend[k] is not None else torch.ones_like(mean)
            out.append(torch.where(den > 0, mean + b * (sel - mean), mean))
        return out

    def running(self, B, bound=None):
        """The sum from the base down, returned finest first; `bound(acc, k)` may change each partial sum."""
        acc = B[-1]
        out = []
        for k in range(len(B) - 1, -1, -1):
            if k < len(B) - 1:
                acc = expand(acc, B[k].shape) + B[k]
            if bound:
                acc = bound(acc, k)
            out.append(acc)
        return out[::-1]


def finish(r, n=None):
    return raw('finish%d' % (last()[1] if n is None else n), r, 12)


def quad(v, c='g'):
    return v[SLOTS[c]].mean(0)
