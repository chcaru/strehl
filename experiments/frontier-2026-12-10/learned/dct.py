"""The classical baseline with the same information as the network: a two-stage sliding-window DCT filter
(hard threshold, then an empirical Wiener stage with the first stage as pilot; Yu and Sapiro 2011 describe
the one-stage form) that knows the noise level of every neighbourhood (the same noise map) and the noise's
colour (the variance of every DCT coefficient of the half-difference, robustly, per opponent channel).

  python dct.py --a A --b B --out Z.npy [--tune] [--t1 2.7 --t2 1.0] [--patch 16 --stride 2]

A is filtered (B only supplies the noise map and the noise spectrum, as for the network). --tune picks
(t1, t2) from a small grid by the held-out risk |Z - B|^2 on six TRAIN blocks (never on test blocks).
Written from the papers' descriptions; no outside code.
"""
import argparse
import itertools
import math

import numpy as np
import torch
import torch.nn.functional as F

import lib

OPP = torch.tensor([[1 / math.sqrt(3)] * 3, [1 / math.sqrt(2), 0.0, -1 / math.sqrt(2)],
                    [1 / math.sqrt(6), -2 / math.sqrt(6), 1 / math.sqrt(6)]])


def basis(n):
    k = torch.arange(n)[:, None].float()
    x = torch.arange(n)[None, :].float()
    d = torch.cos(math.pi * (x + 0.5) * k / n) * math.sqrt(2.0 / n)
    d[0] /= math.sqrt(2.0)
    b = torch.einsum('iy,jx->ijyx', d, d).reshape(n * n, 1, n, n)
    return b.to(lib.DEV)


def opp(t):
    return torch.einsum('oc,chw->ohw', OPP.to(t.device), t)


def unopp(t):
    return torch.einsum('oc,ohw->chw', OPP.to(t.device), t)


def coef_var(a, b, s, B, stride, blocks):
    """Robust variance of every DCT coefficient of (A - B) / (sqrt(2) s) over the given blocks: the noise's
    colour, 1 for white noise. a, b, s: (3, H, W) opponent pictures and noise sd. -> (3, n*n)."""
    n = int(round(math.sqrt(B.shape[0])))
    acc = []
    for y0, x0 in blocks:
        d = ((a - b) / (math.sqrt(2.0) * s))[:, y0:y0 + lib.BLOCK, x0:x0 + lib.BLOCK]
        c = F.conv2d(d[:, None], B, stride=n)                       # non-overlapping patches
        acc.append(c.reshape(3, n * n, -1))
    c = torch.cat(acc, 2)
    med = c.abs().median(2).values / 0.6745
    return med ** 2


def run(a, s, q, B, stride, t1, t2, region=None):
    """a, s: (3, H, W) opponent picture and noise sd; q: (3, n*n). -> filtered opponent picture."""
    n = int(round(math.sqrt(B.shape[0])))
    _, H, W = a.shape
    out = torch.zeros_like(a)
    tile = 768
    pad = n
    ys = range(0, H, tile) if region is None else [region[0]]
    xs = range(0, W, tile) if region is None else [region[1]]
    th = tile if region is None else region[2]
    for y0 in ys:
        for x0 in xs:
            ya, yb = max(0, y0 - pad), min(H, y0 + th + pad)
            xa, xb = max(0, x0 - pad), min(W, x0 + th + pad)
            x = a[:, ya:yb, xa:xb]
            sg = s[:, ya:yb, xa:xb]
            hh, ww = x.shape[1], x.shape[2]
            ph, pw = (-(hh - n)) % stride, (-(ww - n)) % stride
            xp = F.pad(x[None], (0, pw, 0, ph), mode='reflect')[0]
            sp = F.pad(sg[None], (0, pw, 0, ph), mode='reflect')[0]
            c = F.conv2d(xp[:, None], B, stride=stride)                      # 3, n*n, h, w
            v = F.avg_pool2d(sp[:, None] ** 2, n, stride=stride) * q[:, :, None, None]
            keep = (c * c > (t1 * t1) * v).float()
            keep[:, 0] = 1.0
            ones = torch.ones(1, 1, c.shape[2], c.shape[3], device=a.device)
            cnt = F.conv_transpose2d(ones, torch.ones(1, 1, n, n, device=a.device), stride=stride)[0, 0]
            pilot = F.conv_transpose2d(c * keep, B, stride=stride)[:, 0] / cnt
            cp = F.conv2d(pilot[:, None], B, stride=stride)
            w = cp * cp / (cp * cp + t2 * v)
            w[:, 0] = 1.0
            z = F.conv_transpose2d(c * w, B, stride=stride)[:, 0] / cnt
            z = z[:, :hh, :ww]
            out[:, y0:min(H, y0 + th), x0:min(W, x0 + th)] = z[:, y0 - ya:y0 - ya + min(th, H - y0),
                                                              x0 - xa:x0 - xa + min(th, W - x0)]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--a', required=True)
    ap.add_argument('--b', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--tune', action='store_true')
    ap.add_argument('--t1', type=float, default=2.7)
    ap.add_argument('--t2', type=float, default=1.0)
    ap.add_argument('--patch', type=int, default=16)
    ap.add_argument('--stride', type=int, default=2)
    ap.add_argument('--block', type=int)
    a = ap.parse_args()
    if a.block:
        lib.BLOCK = a.block
    with torch.no_grad():
        A, Bh = lib.to_t(lib.load(a.a)), lib.to_t(lib.load(a.b))
        d = lib.highpass_diff(A, Bh)
        k, r = lib.noise_model(A, Bh, d=d)
        g = lib.mismatch(A, Bh, lib.noise_map(A, Bh, d=d, r=r), d=d, grow=lib.GUARD)   # the network's guard
        del d
        srgb = lib.sd_from(A, k, r)                                        # the same map as the network
        del k
        s = torch.sqrt(torch.einsum('oc,chw->ohw', OPP.to(A.device) ** 2, srgb * srgb))
        del srgb
        ao, bo = opp(A), opp(Bh)
        del Bh
        B = basis(a.patch)
        tr, te = lib.blocks(ao.shape[1:])
        rng = np.random.default_rng(5)
        pick = [tr[i] for i in rng.choice(len(tr), 6, replace=False)]
        q = coef_var(ao, bo, s, B, a.stride, pick)
        print('noise colour: coefficient variance min %.3f median %.3f max %.3f (1 = white)' % (q.min(), q.median(), q.max()))
        t1, t2 = a.t1, a.t2

        def held(z, y0, x0):
            sl = (slice(None), slice(y0, y0 + lib.BLOCK), slice(x0, x0 + lib.BLOCK))
            k = (1 - g[sl[1:]])[None]
            return ((k * ((z - bo[sl]) / s[sl]) ** 2).sum() / (3 * k.sum()).clamp_min(1.0)).item()
        if a.tune:
            best = None
            for c1, c2 in itertools.product((1.5, 2.0, 2.5, 3.0), (0.5, 1.0, 2.0, 4.0)):
                r = 0.0
                for y0, x0 in pick:
                    z = run(ao, s, q, B, a.stride, c1, c2, region=(y0, x0, lib.BLOCK))[:, y0:y0 + lib.BLOCK, x0:x0 + lib.BLOCK]
                    r += held(z, y0, x0)
                r /= len(pick)
                print('  t1 %.1f t2 %.2f loss on train blocks %.4f' % (c1, c2, r), flush=True)
                if best is None or r < best[0]:
                    best = (r, c1, c2)
            _, t1, t2 = best
            ident = np.mean([held(ao[:, y0:y0 + lib.BLOCK, x0:x0 + lib.BLOCK], y0, x0) for y0, x0 in pick])
            print('chosen t1 %.1f t2 %.2f (loss %.4f, identity %.4f)' % (t1, t2, best[0], ident))
        z = unopp(run(ao, s, q, B, a.stride, t1, t2))
        z = A + (1 - g)[None] * (z - A)
        np.save(a.out, lib.to_n(z))
        print('wrote', a.out)


if __name__ == '__main__':
    main()
