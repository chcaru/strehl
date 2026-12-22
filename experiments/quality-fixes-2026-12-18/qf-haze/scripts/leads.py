"""Leads the fold could follow by itself, each as one arm on the crop, green only. Nothing from outside: no map, no raws. One plane in memory at a time.

    python leads.py <rect> <out json> <arm> [...]
default     today's weights
ratio-q     the finer levels count q times more for each octave (STREHL_PYRAMID_POOLED_RATIO; 2 today)
exp-p       the exponent of the coarse levels (4, 5.6 and 7.84 today at levels 6, 5 and 4)
own-c       a plane's own energy at a level, in noise units, counts for no more than c times the mean of the same plane's finer evidence there. Inside one
            plane, no other plane is asked: the glint lane's rule for replaced samples, here for every sample
ownfb-c     own-c, and today's weights at a coefficient where own-c leaves every plane under the gate (needs own-c and default in the list, before it)
finer       levels 1 and up are ranked on the same plane's finer evidence alone (own-0)
follow-m    from level m up a plane has its own share of the weight times the share the election gave it at level m - 1, carried up by the reduction; where
            that finer level has no plane above the gate, today's weights
contrast    above the gate the rank reads energy over light squared, not over light: the evidence is multiplied by the planes' mean light there over the
            plane's own (both one level blurrier)
forced-a-b  levels a to b take the hunt's sharp plane (from outside: a bracket)
"""
import json
import sys

import numpy as np
import torch

import blocks as B
import fold as F

r, out, want = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
R = B.Rect(r)
pas, fin = F.last()
N = F.notes(pas)
sl = F.SLOTS['g']
groups = {**{n: R.at(*b) & R.use for n, b in B.PLACES[r].items()}, 'lost by default (master)': R.lost, 'held, dark': R.held, 'all textured': R.use}
x, y, w0, h0 = F.RECTS[r]
kt = None
if any(a.startswith('forced') for a in want):
    from scipy.ndimage import distance_transform_edt
    ix = distance_transform_edt(~B.use_[R.s], return_distances=False, return_indices=True)
    kt = torch.from_numpy(np.repeat(np.repeat(B.k_[R.s][tuple(ix)].astype(np.int64), 16, 0), 16, 1))


def planes():
    for j, n in enumerate(N):
        v = F.raw('p%d-f%03d' % (pas, j), r, 13)
        yield j, v, n[1:]


def weigh(v, note, light=None, ratio=None, exp=None, own=None, contrast=False):
    beta, p, gate, rt = note
    g = F.gauss(.5 * (v[1] + v[2]))
    L, V = F.lap(g), F.gauss(v[12])
    q = ratio or rt
    W, ev, evc = [], None, None
    for k in range(7):
        bv = beta[k] * V[k].clamp(min=0)
        unit = bv.clamp(min=1.)
        z = F.smooth(L[k] ** 2) / unit
        up = F.reduce(ev) if k else None
        if own is not None and k:
            z = torch.minimum(z, own * up / ((q ** k - 1) / (q - 1)))
        ev = z if k == 0 else q * up + z
        top = ev
        if contrast:
            zc = z * light[k].clamp(min=1.) / F.expand(g[k + 1], z.shape).clamp(min=1.)
            evc = zc if k == 0 else q * F.reduce(evc) + zc
            top = evc
        lv = (q ** (k + 1) - 1) / (q - 1)
        floor = gate * bv
        ex = (unit * ev / lv - floor).clamp(min=0)
        a = (ex if not contrast else unit * top / lv) / floor.clamp(min=1.) / F.SNR_REF
        pk = p[k] if exp is None else max(p[k], exp)
        W.append(torch.where(ex > 0, torch.exp((pk * torch.log(a.clamp(min=1e-30))).clamp(-60, 80)), torch.zeros_like(a)))
    return W + [F.reduce(W[6])]


# pass one: today's total weight at each level, the planes' mean light, the range, the plain mean of each band
den1 = light = mean = lo = hi = near = None
NEAR = ((74, 75, 76), (64, 65, 66))[r]            # the planes where the bright things are sharp: their own light is the measure for glow and loss
for j, v, note in planes():
    W = weigh(v, note)
    e = [F.expand(b, a.shape) for a, b in (lambda g: zip(g[:-1], g[1:]))(F.gauss(.5 * (v[1] + v[2])))]
    L = F.lap(F.gauss(v[sl].mean(0)))
    s = v[sl]
    if j in NEAR:
        near = s.mean(0) / 3 if near is None else near + s.mean(0) / 3
    if j == 0:
        den1, light, mean, lo, hi = [w.double() for w in W], e, L, s.clone(), s.clone()
    else:
        den1 = [a + b for a, b in zip(den1, W)]
        light = [a + b for a, b in zip(light, e)]
        mean = [a + b for a, b in zip(mean, L)]
        lo, hi = torch.minimum(lo, s), torch.maximum(hi, s)
n = len(N)
light, mean, lo, hi = [a / n for a in light], [a / n for a in mean], lo.mean(0), hi.mean(0)
blend = [torch.from_numpy(np.fromfile(F.D / ('finish%d-blend%d-r%d.f32' % (fin, k, r)), np.float32).reshape(mean[k].shape)) for k in range(8)]


def arm(a, v, note, W):
    t, _, m = a.partition('-')
    if t == 'default':
        return W
    if t in ('ratio', 'exp', 'own'):
        return weigh(v, note, **{t: float(m)})
    if t == 'finer':
        return weigh(v, note, own=0.)
    if t == 'contrast':
        return weigh(v, note, light, contrast=True)
    if t == 'follow':
        m = int(m)
        d = den1[m - 1]
        s, c = (W[m - 1].double() / d.clamp(min=1e-300)).float(), (d > 0).float()
        o = W[:m]
        for k in range(m, 8):
            s, c = F.reduce(s), F.reduce(c)
            o.append((W[k].double() / den1[k].clamp(min=1e-300)).float() * (s + 1 - c) if k < 7 else F.reduce(o[6]))
        return o
    lo_, hi_ = (int(q) for q in m.split('-'))
    s, o = (kt == cur).float(), []
    for k in range(8):
        o.append(s if lo_ <= k <= hi_ else W[k])
        s = F.reduce(s)
    return o


acc = {a: [[torch.zeros(q.shape, dtype=torch.float64) for q in mean] for _ in range(2)] for a in want if not a.startswith('ownfb')}
for cur, v, note in planes():
    W = weigh(v, note)
    L = F.lap(F.gauss(v[sl].mean(0)))
    for a in acc:
        num, den = acc[a]
        for k, w in enumerate(arm(a, v, note, W)):
            num[k] += w.double() * L[k]
            den[k] += w
bl = lambda v: v[:R.k.shape[0] * 16, :R.k.shape[1] * 16].reshape(R.k.shape[0], 16, R.k.shape[1], 16).mean((1, 3))  # noqa: E731
sharp = np.load('C:/strehl-scratch/impl/qf-haze/arms/sharplight-r%d.npy' % r)
for a in want:
    if a.startswith('ownfb'):
        o, d = acc['own' + a[5:]], acc['default']
        acc[a] = [[torch.where(e > 0, p, q) for p, q, e in zip(o[0], d[0], o[1])], [torch.where(e > 0, e, q) for q, e in zip(d[1], o[1])]]
res = {}
near = near.numpy()
import cv2  # noqa: E402
hot = near > 2000
dist = cv2.distanceTransform((~hot).astype(np.uint8), cv2.DIST_L2, 5)
ring = [(dist > p) & (dist <= q) for p, q in ((1, 3), (3, 6), (6, 12), (12, 24))]
for a in want:
    S = None
    for k in range(7, -1, -1):
        num, den = acc[a][0][k], acc[a][1][k]
        b = torch.where(den > 0, mean[k] + blend[k] * ((num / den.clamp(min=1e-300)).float() - mean[k]), mean[k])
        S = b if S is None else F.expand(S, b.shape) + b
    c = torch.minimum(torch.maximum(S, lo), hi).numpy()
    q, u, li = R.kept(c), bl((S < lo - .01).float()).numpy(), bl(c) / bl(sharp)
    f = [float(c[w].sum() / near[w].sum()) for w in [hot] + ring]
    print('== %s | light over planes %s: bright px %.3f; outside them at 1 to 3, 3 to 6, 6 to 12, 12 to 24 px %s' % (a, NEAR, f[0], ' '.join('%.3f' % v for v in f[1:])))
    res[a] = {'bright_and_rings_over_sharp_planes': f}
    np.save('C:/strehl-scratch/impl/qf-haze/arms/lead-r%d-%s.npy' % (r, a), c)
    for gn, w in groups.items():
        print('   ', B.line(gn, q, w), '| light over the sharp plane %.2f | before the clamp under the range %4.1f %%' % (np.median(li[w]), 100 * u[w].mean()), flush=True)
        res[a][gn] = {'blocks': int(w.sum()), 'median': float(np.median(q[w])), 'u3': float((q[w] < .3).mean()), 'u6': float((q[w] < .6).mean()),
                      'light': float(np.median(li[w])), 'under_range': float(u[w].mean())}
json.dump(res, open(out, 'w'), indent=1)
