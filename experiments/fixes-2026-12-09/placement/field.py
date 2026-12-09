"""Local placement field from the in-focus solve's tile rows (placement lane, fix round 2026-12-09).

  python field.py <report dir> <render log.txt> <out.json> [--node=192] [--sk=0.05] [--ss=0.05] [--s0=1.0]
                  [--fit=all|even] [--grid-out=<npz>]

Input: STREHL_ALIGN_INFOCUS_REPORT's infocus-tiles.csv / infocus-tracks.csv, and the render's log for
kappa and which map the census chose (in-focus track or the ladder).

Model: frame k's content at reference point x (centre-relative plane px) sits at A_k x + B_k + u_k(x),
u_k bilinear on a node grid in reference coordinates. A kept tile row (i, j, p, d) reads
d - pred_ij(p) ~ u_j(x) - u_i(x), x = A_i^-1 (p - B_i), whitened by the row's own covariance (as
align-infocus.rs rows_of, with the log's kappa). Priors (least squares, independent):
  frame direction   (u_{k+1,n} - u_{k,n}) / sk      (sk px per plane)
  space             (u_{k,n} - u_{k,n'}) / ss       (ss px per node step, 4-neighbours)
  ridge             u_{k,n} / s0                    (fixes the per-node common mode, the gauge)
Held-out score (the census's rule): with --fit=even, rows of odd tile parity are scored by the
absolute residual along the tile's best-measured direction, before (map alone) and after (map + field),
by span. A field that only fits its own rows does not lower the held-out residual.
"""
import csv
import json
import re
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
rep, logp, outp = args
NODE = float(opt.get('node', 192))
SK, SS, S0 = float(opt.get('sk', 0.05)), float(opt.get('ss', 0.05)), float(opt.get('s0', 1.0))
FIT = opt.get('fit', 'all')
SHIFT_FLOOR = 0.03

log = open(logp, errors='replace').read()
kappa = float(re.search(r'kappa ([0-9.]+)', log).group(1))
chose = re.search(r'in-focus census, span 4: .*?(in-focus map|ordinary map|ladder) chosen', log)
chosen_txt = re.search(r'in-focus census, span 4:[^\n]*', log).group(0)
use_ladder = 'in-focus map chosen' not in log
tr = list(csv.DictReader(open(f'{rep}/infocus-tracks.csv')))
n = len(tr)
if use_ladder:
    A = np.array([complex(1 + float(r['ladder_g']), float(r['ladder_rot'])) for r in tr])
    B = np.array([complex(float(r['ladder_tx']), float(r['ladder_ty'])) for r in tr])
else:
    A = np.array([complex(1 + float(r['g']), float(r['rot'])) for r in tr])
    B = np.array([complex(float(r['tx']), float(r['ty'])) for r in tr])

rows = [r for r in csv.DictReader(open(f'{rep}/infocus-tiles.csv')) if r['kept'] == '1']
i = np.array([int(r['i']) for r in rows])
j = np.array([int(r['j']) for r in rows])
p = np.array([complex(float(r['px']), float(r['py'])) for r in rows])
d = np.array([complex(float(r['dx']), float(r['dy'])) for r in rows])
a11, a12, a22 = (np.array([float(r[k]) for r in rows]) for k in ('a11', 'a12', 'a22'))
resid = np.array([float(r['resid']) for r in rows])
scored = np.array([r['scored'] == '1' for r in rows])
tx = np.array([int(r['tx']) for r in rows]); ty = np.array([int(r['ty']) for r in rows])

x = (p - B[i]) / A[i]
pred = A[j] * x + B[j] - p
r = d - pred
# whitening (rows_of)
det = a11 * a22 - a12 * a12
k2 = kappa * kappa * resid
c11 = k2 * a22 / det + SHIFT_FLOOR ** 2
c12 = -k2 * a12 / det
c22 = k2 * a11 / det + SHIFT_FLOOR ** 2
cd = c11 * c22 - c12 * c12
i11, i12, i22 = c22 / cd, -c12 / cd, c11 / cd
u11 = np.sqrt(i11); u12 = i12 / u11; u22 = np.sqrt(np.maximum(i22 - u12 * u12, 1e-30))
th = 0.5 * np.arctan2(2 * a12, a11 - a22)
nbest = np.cos(th) + 1j * np.sin(th)

# node grid over the reference plane
ext_x = np.abs(p.real).max() + 96 + NODE
ext_y = np.abs(p.imag).max() + 96 + NODE
gx = np.arange(-ext_x, ext_x + 1e-9, NODE)
gy = np.arange(-ext_y, ext_y + 1e-9, NODE)
NX, NY = len(gx), len(gy)
NN = NX * NY


def bil(z):
    fx = (z.real - gx[0]) / NODE
    fy = (z.imag - gy[0]) / NODE
    ix = np.clip(np.floor(fx).astype(int), 0, NX - 2)
    iy = np.clip(np.floor(fy).astype(int), 0, NY - 2)
    ax, ay = fx - ix, fy - iy
    idx = [iy * NX + ix, iy * NX + ix + 1, (iy + 1) * NX + ix, (iy + 1) * NX + ix + 1]
    w = [(1 - ax) * (1 - ay), ax * (1 - ay), (1 - ax) * ay, ax * ay]
    return idx, w


def var(k, node, comp):  # unknown index: frame k, node, component (0 x, 1 y)
    return (k * NN + node) * 2 + comp


def solve(sel):
    R, C, V, rhs = [], [], [], []
    row = 0
    idx, w = bil(x[sel])
    ii, jj = i[sel], j[sel]
    U = (u11[sel], u12[sel], u22[sel])
    rr = r[sel]
    m = sel.sum()
    # whitened residual e1 = u11 rx + u12 ry, e2 = u22 ry ; model rx = sum w (ujx - uix)
    for q in range(4):
        for frame, sgn in ((jj, 1.0), (ii, -1.0)):
            # e1 row: u11 * x-comp + u12 * y-comp
            R += [np.arange(m) * 2, np.arange(m) * 2, np.arange(m) * 2 + 1]
            C += [var(frame, idx[q], 0), var(frame, idx[q], 1), var(frame, idx[q], 1)]
            V += [sgn * w[q] * U[0], sgn * w[q] * U[1], sgn * w[q] * U[2]]
    rhs.append(U[0] * rr.real + U[1] * rr.imag)
    rhs.append(U[2] * rr.imag)
    b_data = np.empty(2 * m)
    b_data[0::2], b_data[1::2] = rhs[0], rhs[1]
    row = 2 * m
    Rs, Cs, Vs = [np.concatenate(R)], [np.concatenate(C)], [np.concatenate(V)]
    nv = n * NN * 2
    allv = np.arange(nv)
    # ridge
    Rs.append(row + allv); Cs.append(allv); Vs.append(np.full(nv, 1 / S0)); row += nv
    # frame direction
    k = np.arange(n - 1)
    a = (k[:, None] * NN + np.arange(NN)[None, :]).ravel()
    for comp in (0, 1):
        va, vb = a * 2 + comp, (a + NN) * 2 + comp
        m2 = len(va)
        Rs += [row + np.arange(m2)] * 2; Cs += [va, vb]; Vs += [np.full(m2, -1 / SK), np.full(m2, 1 / SK)]
        row += m2
    # space
    nodes = np.arange(NN)
    nx_, ny_ = nodes % NX, nodes // NX
    for (dx_, dy_) in ((1, 0), (0, 1)):
        ok = (nx_ + dx_ < NX) & (ny_ + dy_ < NY)
        na, nb = nodes[ok], nodes[ok] + dx_ + dy_ * NX
        for kk in range(n):
            for comp in (0, 1):
                va, vb = (kk * NN + na) * 2 + comp, (kk * NN + nb) * 2 + comp
                m2 = len(va)
                Rs += [row + np.arange(m2)] * 2; Cs += [va, vb]; Vs += [np.full(m2, -1 / SS), np.full(m2, 1 / SS)]
                row += m2
    J = sp.csr_matrix((np.concatenate(Vs), (np.concatenate(Rs), np.concatenate(Cs))), shape=(row, nv))
    b = np.zeros(row); b[:2 * m] = b_data
    N_ = (J.T @ J).tocsc()
    sol = spl.spsolve(N_, J.T @ b)
    return sol.reshape(n, NN, 2)


def field_at(F, k, z):
    idx, w = bil(z)
    ux = sum(w[q] * F[k, idx[q], 0] for q in range(4))
    uy = sum(w[q] * F[k, idx[q], 1] for q in range(4))
    return ux + 1j * uy


fit = np.ones(len(rows), bool) if FIT == 'all' else ~scored
F = solve(fit)
model = field_at(F, j, x) - field_at(F, i, x)
after = r - model
span = j - i
out = {'kappa': kappa, 'census_line': chosen_txt, 'map': 'ladder' if use_ladder else 'infocus', 'rows': int(len(rows)),
       'node': NODE, 'sk': SK, 'ss': SS, 's0': S0, 'fit': FIT, 'grid': [NX, NY], 'by_span': {}}
evalset = scored if FIT == 'even' else np.ones(len(rows), bool)
for s in sorted(set(span)):
    sel = evalset & (span == s)
    if sel.sum() < 10:
        continue
    eb = np.abs((r[sel] * np.conj(nbest[sel])).real)
    ea = np.abs((after[sel] * np.conj(nbest[sel])).real)
    out['by_span'][int(s)] = {'count': int(sel.sum()), 'median_before': float(np.median(eb)),
                             'median_after': float(np.median(ea)), 'p90_before': float(np.percentile(eb, 90)),
                             'p90_after': float(np.percentile(ea, 90)),
                             'rms_x_before': float(np.sqrt(np.mean(r[sel].real ** 2))),
                             'rms_y_before': float(np.sqrt(np.mean(r[sel].imag ** 2))),
                             'rms_x_after': float(np.sqrt(np.mean(after[sel].real ** 2))),
                             'rms_y_after': float(np.sqrt(np.mean(after[sel].imag ** 2)))}
# where the field has data: frames x nodes with any row weight
idx, w = bil(x[fit])
touched = np.zeros((n, NN), bool)
for q in range(4):
    touched[i[fit], idx[q]] |= w[q] > 0.05
    touched[j[fit], idx[q]] |= w[q] > 0.05
U_ = F[touched]
out['field_supported'] = {'cells': int(touched.sum()), 'rms_x': float(np.sqrt(np.mean(U_[:, 0] ** 2))),
                          'rms_y': float(np.sqrt(np.mean(U_[:, 1] ** 2))),
                          'max': float(np.abs(U_).max())}
# per-frame rigid part (mean over supported nodes) against the local part
rig, loc = [], []
for k in range(n):
    s_ = touched[k]
    if s_.sum() < 3:
        continue
    m_ = F[k, s_].mean(axis=0)
    rig.append(m_)
    loc.append(F[k, s_] - m_)
rig, loc = np.array(rig), np.concatenate(loc)
out['field_rigid_rms'] = [float(np.sqrt(np.mean(rig[:, 0] ** 2))), float(np.sqrt(np.mean(rig[:, 1] ** 2)))]
out['field_local_rms'] = [float(np.sqrt(np.mean(loc[:, 0] ** 2))), float(np.sqrt(np.mean(loc[:, 1] ** 2)))]
if 'grid-out' in opt:
    np.savez(opt['grid-out'], F=F, gx=gx, gy=gy, touched=touched, A=A, B=B)
json.dump(out, open(outp, 'w'), indent=1)
print(json.dumps(out, indent=1))
