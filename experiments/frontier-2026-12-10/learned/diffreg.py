"""How much of the half-difference is PICTURE (the halves chose different planes, or sit a fraction of a pixel
apart) and how much is noise?

  python diffreg.py A B [--block N]

Per 32 px cell of the TEST blocks, green channel: regress the high-passed half-difference D = A - B on five
pictures made from the half-mean M = (A + B) / 2: its fine detail at two scales (M - box3 M, box3 M - box9 M:
"one half is sharper"), its two gradients ("one half is shifted") and M itself high-passed ("one half is
brighter"). Noise is independent of all five, so a cell of pure noise explains 5 / 1024 = 0.5 % of its
variance by chance; whatever is explained beyond that is picture. (M carries half of each half's noise, which
correlates with D only through var(nA) - var(nB): zero for equal halves.)

Printed by level bin and detail quartile: the share of the difference variance the regression explains, and
the unexplained variance over the level (constant for shot noise: the noise floor of the fold there).
A placebo follows: the same regression with M taken from a cell 64 px away (must read about 0.5 %).
"""
import sys

import numpy as np
import torch

import lib

args = [a for a in sys.argv[1:] if not a.startswith('--')]
if '--block' in sys.argv:
    lib.BLOCK = int(sys.argv[sys.argv.index('--block') + 1])
    args = [a for a in args if a != str(lib.BLOCK)]
A, B = lib.to_t(lib.load(args[0])), lib.to_t(lib.load(args[1]))
g, h = A[1].double(), B[1].double()
_, te = lib.blocks(A.shape[1:])
C = 32


def cells(t):
    n = t.shape[-1] // C
    return t.reshape(*t.shape[:-2], n, C, n, C).transpose(-3, -2).reshape(*t.shape[:-2], n * n, C * C)


def regress(d, R):
    """d: (cells, px); R: (k, cells, px). -> explained share per cell, residual variance per cell."""
    R = R - R.mean(-1, keepdim=True)
    d = d - d.mean(-1, keepdim=True)
    G = torch.einsum('icp,jcp->cij', R, R)
    r = torch.einsum('icp,cp->ci', R, d)
    G = G + 1e-12 * torch.eye(G.shape[-1], device=G.device, dtype=G.dtype) * G.diagonal(dim1=-2, dim2=-1).mean(-1)[:, None, None]
    w = torch.linalg.solve(G, r[..., None])[..., 0]
    fit = torch.einsum('ci,icp->cp', w, R)
    tot = (d * d).mean(-1)
    res = ((d - fit) ** 2).mean(-1)
    return 1 - res / tot.clamp_min(1e-300), res


rows = []
for y0, x0 in te:
    a, b = g[y0:y0 + lib.BLOCK, x0:x0 + lib.BLOCK], h[y0:y0 + lib.BLOCK, x0:x0 + lib.BLOCK]
    m = 0.5 * (a + b)
    d = a - b
    d = d - lib.box(d[None].float(), 9)[0].double()
    b3, b9 = lib.box(m[None].float(), 3)[0].double(), lib.box(m[None].float(), 9)[0].double()
    gx = torch.zeros_like(m)
    gy = torch.zeros_like(m)
    gx[:, 1:-1] = 0.5 * (m[:, 2:] - m[:, :-2])
    gy[1:-1, :] = 0.5 * (m[2:, :] - m[:-2, :])
    R = torch.stack([m - b3, b3 - b9, gx, gy, m - b9])
    Rc, dc = cells(R), cells(d)
    ex, res = regress(dc, Rc)
    # placebo: regressors from the cell two to the right (same statistics, unrelated picture)
    n = lib.BLOCK // C
    Rp = Rc.reshape(5, n, n, C * C).roll(2, 2).reshape(5, n * n, C * C)
    exp_, _ = regress(dc, Rp)
    lev = cells(m).mean(-1)
    det = cells((m - b9) ** 2).mean(-1)
    tot = (dc - dc.mean(-1, keepdim=True)).pow(2).mean(-1)
    rows.append(torch.stack([lev, det, tot, ex, res, exp_]).cpu().numpy())
lev, det, tot, ex, res, exp_ = np.concatenate(rows, 1)
ok = lev > 0
lev, det, tot, ex, res, exp_ = (v[ok] for v in (lev, det, tot, ex, res, exp_))
edges = np.percentile(lev, [0, 5, 20, 40, 60, 80, 95, 100])
print('level | cells | by detail quartile (least .. most): explained share % [placebo %], total/2/level x1e4, unexplained/2/level x1e4')
for lo, hi in zip(edges[:-1], edges[1:]):
    s = (lev >= lo) & (lev <= hi)
    dq = det[s] / lev[s] ** 2
    q = np.percentile(dq, [0, 25, 50, 75, 100])
    line = []
    for a_, b_ in zip(q[:-1], q[1:]):
        t = s.copy()
        t[s] = (dq >= a_) & (dq <= b_)
        share = 1 - res[t].sum() / tot[t].sum()
        line.append('%4.1f [%3.1f] %6.2f %6.2f' % (100 * share, 100 * np.median(exp_[t]), 1e4 * np.median(tot[t] / 2 / lev[t]),
                                                    1e4 * np.median(res[t] / 2 / lev[t])))
    print('%.4f | %5d | %s' % (np.median(lev[s]), s.sum(), ' | '.join(line)))
print('all cells: explained share of the summed difference variance %.1f %%; subject cells (level > 0.01): %.1f %%'
      % (100 * (1 - res.sum() / tot.sum()), 100 * (1 - res[lev > 0.01].sum() / tot[lev > 0.01].sum())))
