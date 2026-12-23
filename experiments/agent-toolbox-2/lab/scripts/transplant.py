"""Chimera captures: could the false patches of the haze rule have been found on the animal it was written on?   python -u -B transplant.py <number of trials> [seed]

A captured plane is linear light, so the light of one glint through all planes (its column) can be cut out of a capture and added to another place at another depth. The result is a
capture that never was, made of real optics, with the truth known: every single plane still says what light belongs there. Source and target: Cyphogastra, pass 1, the stack on which the
rule was chosen (rectangles 0 to 2 of the haze lane's dump, READ ONLY). The Sternocera, on which the fault was found a day later, is not used.

Column: 256 x 256 half-size px round a glint; from each plane the 90th percentile of its rim is taken off, and the rest is faded out to the edge. It goes over dark textured skin, so that the
glint is sharp d planes behind or before the skin, d = +-12, +-25, +-40. The noise of the added light is added to the variance plane, not to the picture.
False patch: a block of 16 px whose light is over 1.5 times the brightest of the eight planes to each side of its skin's sharp plane in the SAME made stack, and over 10 DN more. Reported for the
default, the rule, and the rule with the 4 % floor; and for the same places with no glint added (the base rate)."""
import sys

import numpy as np
import torch
from scipy.ndimage import distance_transform_edt, maximum_filter

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-review-hazerule/experiments/quality-fixes-2026-12-18/reviews/qf-hazerule/scripts')
import st as T  # noqa: E402
from st import S  # noqa: E402

torch.set_num_threads(6)
N, C = 384, 256
fr, last, _ = S.notes('jav')
n = len(fr)
mm = lambda r: [np.memmap(S.folder('jav') / ('p%d-f%03d-r%d.f32' % (last, j, r)), np.float32, 'r', shape=(13, S.RECTS['jav'][r][3], S.RECTS['jav'][r][2])) for j in range(n)]  # noqa: E731
F = {r: mm(r) for r in (0, 1, 2)}
rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 5)


def glints():
    out = []
    for r in F:
        h, w = F[r][0].shape[1:]
        top, at = np.zeros((h // 4, w // 4), np.float32), np.zeros((h // 4, w // 4), int)
        for j in range(0, n, 3):
            g = np.asarray(F[r][j][1])[:h // 4 * 4:4, :w // 4 * 4:4]
            m = g > top
            top[m], at[m] = g[m], j
        pk = (maximum_filter(top, 33) == top) & (top > 1500)
        for y, x in np.argwhere(pk) * 4:
            if C // 2 <= y < h - C // 2 and C // 2 <= x < w - C // 2:
                c = [float(np.asarray(F[r][j][1][y - 4:y + 5, x - 4:x + 5]).max()) for j in range(n)]
                out.append((r, int(y), int(x), int(np.argmax(c)), max(c)))
    return out


yy, xx = np.mgrid[:C, :C] - C / 2 + .5
rad = np.hypot(yy, xx)
WIN, RIM = np.clip((C / 2 - rad) / 32, 0, 1).astype(np.float32), (rad > C / 2 - 28) & (rad < C / 2)
LINE = None


def column(g):
    r, y, x, _, _ = g
    V = np.stack([np.asarray(F[r][j][:12, y - C // 2:y + C // 2, x - C // 2:x + C // 2]) for j in range(n)])
    b = np.percentile(V[:, :, RIM], 90, axis=2)
    return np.maximum(V - b[..., None, None], 0) * WIN


def floor4(P):
    O, L = dict(P), T.light(P)
    beta = torch.tensor([f[0][0] for f in fr]).view(-1, 1, 1)
    for q in range(2, 8):
        l = L[q].clamp(min=1.)
        c = ((P['e0_%d' % q] - 1).clamp(min=0) * (beta * (LINE[0] * l + LINE[1])).clamp(min=1.)).sqrt() / l
        O['e0_%d' % q] = P['e0_%d' % q] * (c / .04 - 1).clamp(0, 1)
    return O


def judge(V, kb):
    P = S.fold(lambda j: V[j], fr, (N, N), lift=False)
    o = {}
    b = N // 16
    m = lambda g: g.reshape(b, 16, b, 16).mean((1, 3))  # noqa: E731
    G = np.stack([m(S.green(V[j][:12])) for j in range(n)])
    near = np.where(np.abs(np.arange(n)[:, None, None] - kb) <= 8, G, 0).max(0)
    for a, X, s in (('default', P, None), ('rule', P, {}), ('floor', floor4(P), {})):
        g = m(S.green(S.finish(X, S.bands(X, s)).numpy()))
        o[a] = g
    return o, near


GL = glints()
print('%d glints over 1500 DN to take from' % len(GL), flush=True)
s = np.stack([np.asarray(F[0][j][:, ::16, ::16]) for j in range(0, n, 12)])
a_, b_ = s[:, 1:3].mean(1).ravel(), s[:, 12].ravel()
k = (a_ > 3) & (a_ < 3000)
LINE = np.linalg.lstsq(np.stack([a_[k], np.ones(k.sum())], 1) / np.maximum(b_[k], 1)[:, None], b_[k] / np.maximum(b_[k], 1), rcond=None)[0]
J = {r: T.Judge('jav', r) for r in (0, 1)}
KB = {r: q.k[tuple(distance_transform_edt(~q.tex, return_distances=False, return_indices=True))] for r, q in J.items()}
spots = []
for r, q in J.items():
    dark = q.tex & q.inner & (q.capm < 80) & (q.capm > 8)
    for y, x in np.argwhere(dark):
        y0, x0 = int(round((y * 16 + 8 - N / 2) / 128) * 128), int(round((x * 16 + 8 - N / 2) / 128) * 128)
        if 0 <= y0 <= q.h - N and 0 <= x0 <= q.w - N:
            spots.append((r, int(y), int(x), y0, x0))
print('%d dark textured blocks to put them over' % len(spots), flush=True)
tot = {}
print('%5s %4s %5s | %-22s | blocks over 1.5 x near: %8s %8s %8s | without the glint: %4s %4s %4s | worst light over near, rule' % ('trial', 'd', 'peak', 'target px, plane', 'default', 'rule', 'floor', 'def', 'rule', 'flr'))
for t in range(int(sys.argv[1])):
    d = (12, -12, 25, -25, 40, -40)[t % 6]
    while True:
        r, y, x, y0, x0 = spots[rng.integers(len(spots))]
        kt = int(KB[r][y, x])
        if 0 <= kt + d < n:
            break
    g = GL[rng.integers(len(GL))]
    V = np.stack([np.asarray(F[r][j][:, y0:y0 + N, x0:x0 + N]) for j in range(n)])
    kb = KB[r][y0 // 16:(y0 + N) // 16, x0 // 16:(x0 + N) // 16]
    o0, n0 = judge(V, kb)
    A = column(g)
    cy, cx = [min(max(round((v - C / 2) / 16) * 16, 0), N - C) for v in (y * 16 + 8 - y0, x * 16 + 8 - x0)]
    for j in range(n):
        q = A[min(max(j - (kt + d) + g[3], 0), n - 1)]
        V[j, :12, cy:cy + C, cx:cx + C] += q
        V[j, 12, cy:cy + C, cx:cx + C] += LINE[0] * q[S.G4].mean(0)
    o1, n1 = judge(V, kb)
    del V
    # judged inside the column; blocks where the glint, or anything beside it, is itself sharp and bright are left out with their neighbours: there the light is right
    z = np.zeros(kb.shape, bool)
    z[cy // 16 + 1:(cy + C) // 16 - 1, cx // 16 + 1:(cx + C) // 16 - 1] = 1
    own = A[max(g[3] - 3, 0):g[3] + 4][:, S.G4].mean(1).max(0).reshape(C // 16, 16, C // 16, 16).mean((1, 3))
    c = np.zeros(kb.shape, bool)
    c[cy // 16:cy // 16 + C // 16, cx // 16:cx // 16 + C // 16] = own > .25 * n1[cy // 16:cy // 16 + C // 16, cx // 16:cx // 16 + C // 16] + 3
    z &= ~maximum_filter(c, 3)
    bad = lambda o, near: {a: int((z & (v > 1.5 * near) & (v > near + 10)).sum()) for a, v in o.items()}  # noqa: E731
    b1, b0 = bad(o1, n1), bad(o0, n0)
    q = np.where(z & (o1['rule'] > n1 + 10), o1['rule'] / np.maximum(n1, 1), 0)
    w = np.unravel_index(q.argmax(), q.shape)
    print('%5d %4d %5.0f | r%d %5d,%5d plane %3d | %32d %8d %8d | %23d %4d %4d | %.1f (%.0f DN for %.0f, default %.0f)' % (
        t, d, g[4], r, x * 16, y * 16, kt, b1['default'], b1['rule'], b1['floor'], b0['default'], b0['rule'], b0['floor'], q[w], o1['rule'][w], n1[w], o1['default'][w]), flush=True)
    for a in b1:
        tot.setdefault(a, [0, 0, 0, 0])
        tot[a] = [tot[a][0] + b1[a], tot[a][1] + b0[a], tot[a][2] + (b1[a] > 3), tot[a][3] + (b0[a] > 3)]
for a, v in tot.items():
    print('%-8s blocks over the line %5d with a glint, %5d without; stacks with more than 3 such blocks: %d with, %d without, of %d' % (a, *v, int(sys.argv[1])))
