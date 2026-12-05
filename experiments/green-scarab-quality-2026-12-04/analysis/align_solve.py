"""Global solve from in-focus-only pair measurements; compare with the engine's sidecar; write a corrected sidecar.

usage: align_solve.py <meas.npz> <out_sidecar> [rot=free|zero]
Model per plane (reference -> frame, centre-relative, plane px): q = a p + b, a = (1+g) + i rot.
"""
import re
import struct
import sys
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

meas, out = sys.argv[1], sys.argv[2]
rot_mode = sys.argv[3] if len(sys.argv) > 3 else "free"
SIDE = "C:/Users/chris/AppData/Local/strehl/warpmaps/stack-1796268703331-23913-8a5aaeddca36db32.warpmap.txt"
R = np.load(meas)["rows"]
i, j = R[:, 0].astype(int), R[:, 1].astype(int)
px, py, dx, dy = R[:, 2], R[:, 3], R[:, 4], R[:, 5]
a11, a12, a22, wsum, resid, cover = R[:, 6], R[:, 7], R[:, 8], R[:, 9], R[:, 10], R[:, 11]
n = int(max(j.max(), i.max())) + 1
REF = 91
print("measurements", len(R), "planes", n)

# information matrix per measurement: A / resid, with a model floor of (0.05 px)^2 and a conditioning test
keep = (cover > 0.05) & (resid > 0)
det = a11 * a22 - a12 * a12
tr = a11 + a22
lam_min = 0.5 * (tr - np.sqrt(np.maximum(tr * tr - 4 * det, 0)))
sig2 = resid / np.maximum(lam_min, 1e-30)  # worst-direction variance of the tile's shift
keep &= sig2 < 0.25 ** 2
keep &= np.hypot(dx, dy) < 6.0
print("kept", int(keep.sum()))
i, j, px, py, dx, dy = i[keep], j[keep], px[keep], py[keep], dx[keep], dy[keep]
a11, a12, a22, resid, cover = a11[keep], a12[keep], a22[keep], resid[keep], cover[keep]
FLOOR = 0.05 ** 2
# covariance C = resid * inv(A) + FLOOR I ; whitening matrix L with L^T L = inv(C)
det = a11 * a22 - a12 * a12
c11 = resid * a22 / det + FLOOR
c12 = -resid * a12 / det
c22 = resid * a11 / det + FLOOR
cd = c11 * c22 - c12 * c12
i11, i12, i22 = c22 / cd, -c12 / cd, c11 / cd
# Cholesky of the information matrix: inv(C) = U^T U, U = [[u11, u12], [0, u22]]
u11 = np.sqrt(i11)
u12 = i12 / u11
u22 = np.sqrt(np.maximum(i22 - u12 * u12, 1e-30))

m = len(dx)
NP = 4  # g, rot, tx, ty per plane
g = np.zeros(n); rot = np.zeros(n); tx = np.zeros(n); ty = np.zeros(n)
# engine sidecar for comparison
eng = {}
lines = open(SIDE).read().splitlines()
for line in lines:
    mm = re.match(r"(\d+) placed (\S+) (\S+) (\S+) (\S+)", line)
    if mm:
        v = [struct.unpack(">d", bytes.fromhex(mm.group(k)))[0] for k in range(2, 6)]
        eng[int(mm.group(1))] = v
eg = np.array([eng[k][0] - 1 for k in range(n)]); er = np.array([eng[k][1] for k in range(n)])
etx = np.array([eng[k][2] for k in range(n)]); ety = np.array([eng[k][3] for k in range(n)])


def predict(g, rot, tx, ty, i, j, qx, qy):
    """Exact: reference point of the frame-i position, mapped into frame j; returns the displacement."""
    ai = (1 + g[i]) + 1j * rot[i]
    aj = (1 + g[j]) + 1j * rot[j]
    q = qx + 1j * qy
    p = (q - (tx[i] + 1j * ty[i])) / ai
    qj = aj * p + (tx[j] + 1j * ty[j])
    d = qj - q
    return d.real, d.imag, p.real, p.imag


def whiten(rx, ry):
    return u11 * rx + u12 * ry, u22 * ry


SG2, SR2, ST2 = 3e-6, 1e-6, 0.03  # allowed second differences per plane: scale, rotation, translation (px)
w_h = np.ones(m)
for outer in range(6):
    pdx, pdy, prx, pry = predict(g, rot, tx, ty, i, j, px, py)
    rows, cols, vals, rhs = [], [], [], []
    r0x, r0y = dx - pdx, dy - pdy
    # linearised rows: d(dx) = dg_j prx - dg_i prx - drot_j pry + drot_i pry + dtx_j - dtx_i ; similarly y
    eq = 0
    Jx = [(j * NP + 0, prx), (i * NP + 0, -prx), (j * NP + 1, -pry), (i * NP + 1, pry), (j * NP + 2, np.ones(m)), (i * NP + 2, -np.ones(m))]
    Jy = [(j * NP + 0, pry), (i * NP + 0, -pry), (j * NP + 1, prx), (i * NP + 1, -prx), (j * NP + 3, np.ones(m)), (i * NP + 3, -np.ones(m))]
    sw = np.sqrt(w_h)
    idx = np.arange(m)
    # whitened row 1 = u11 * x-row + u12 * y-row ; row 2 = u22 * y-row
    for c, v in Jx:
        rows.append(idx); cols.append(c); vals.append(sw * u11 * v)
    for c, v in Jy:
        rows.append(idx); cols.append(c); vals.append(sw * u12 * v)
    for c, v in Jy:
        rows.append(idx + m); cols.append(c); vals.append(sw * u22 * v)
    wx, wy = whiten(r0x, r0y)
    b = np.concatenate([sw * wx, sw * wy])
    eq = 2 * m
    # smoothness on the totals (current + delta)
    cur = [g, rot, tx, ty]
    sig = [SG2, SR2, ST2, ST2]
    for u in range(NP):
        k = np.arange(1, n - 1)
        for off, coef in ((-1, 1.0), (0, -2.0), (1, 1.0)):
            rows.append(eq + k - 1); cols.append((k + off) * NP + u); vals.append(np.full(n - 2, coef / sig[u]))
        b = np.concatenate([b, -(cur[u][:-2] - 2 * cur[u][1:-1] + cur[u][2:]) / sig[u]])
        eq += n - 2
    # gauge: reference plane is the identity
    for u in range(NP):
        rows.append(np.array([eq])); cols.append(np.array([REF * NP + u])); vals.append(np.array([1e6]))
        b = np.concatenate([b, [-cur[u][REF] * 1e6]])
        eq += 1
    if rot_mode == "zero":
        k = np.arange(n)
        rows.append(eq + k); cols.append(k * NP + 1); vals.append(np.full(n, 1e6))
        b = np.concatenate([b, -rot * 1e6])
        eq += n
    J = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(eq, n * NP))
    N = (J.T @ J).toarray()
    sol = np.linalg.solve(N + 1e-12 * np.eye(n * NP), J.T @ b)
    g += sol[0::NP]; rot += sol[1::NP]; tx += sol[2::NP]; ty += sol[3::NP]
    pdx, pdy, _, _ = predict(g, rot, tx, ty, i, j, px, py)
    wx, wy = whiten(dx - pdx, dy - pdy)
    rn = np.hypot(wx, wy)
    w_h = np.where(rn > 2.5, 2.5 / rn, 1.0)
    print(f"iter {outer}: whitened rms {np.sqrt((rn ** 2).mean()):.3f}  median |res| px {np.median(np.hypot(dx - pdx, dy - pdy)):.3f}  step {np.abs(sol).max():.2e}")


def residual_table(name, g_, r_, tx_, ty_):
    pdx, pdy, _, _ = predict(g_, r_, tx_, ty_, i, j, px, py)
    e = np.hypot(dx - pdx, dy - pdy)
    span = j - i
    print(f"{name}: residual of in-focus tile shifts, plane px (median / 90th percentile), by span and by stack half")
    for s in (1, 2, 4, 8):
        for lo, hi, lab in ((0, 91, "planes 0-90 "), (91, n, "planes 91-181")):
            sel = (span == s) & (j >= lo) & (j < hi)
            if sel.sum():
                print(f"   span {s} {lab}: {np.median(e[sel]):.3f} / {np.percentile(e[sel], 90):.3f}   ({int(sel.sum())} tiles)")


residual_table("this solve", g, rot, tx, ty)
residual_table("engine sidecar", eg, er, etx, ety)
print("plane   g (ppm) this/engine     rot (urad) this/engine    tx this/engine     ty this/engine")
for k in list(range(0, n, 10)) + [n - 1]:
    print(f"{k:4d}  {g[k] * 1e6:+9.0f} {eg[k] * 1e6:+9.0f}    {rot[k] * 1e6:+8.0f} {er[k] * 1e6:+8.0f}    {tx[k]:+7.2f} {etx[k]:+7.2f}   {ty[k]:+7.2f} {ety[k]:+7.2f}")
# worst displacement between the two maps, at the subject's extremes (lever 2000 plane px), per plane
lever = 2000.0
dd = np.hypot((g - eg) * lever + (tx - etx), (g - eg) * 0 + (ty - ety))
print("largest disagreement along +x lever 2000 px:", f"{dd.max():.1f} plane px at plane {int(dd.argmax())}")

# write the sidecar: same header, new placements. mine -> engine centre: p_e = p_m - (1, 0)
delta = 1.0 + 0.0j


def bits(x):
    return struct.pack(">d", float(x)).hex()


outl = []
for line in lines:
    mm = re.match(r"(\d+) placed ", line)
    if mm:
        k = int(mm.group(1))
        a = complex(1 + g[k], rot[k])
        bm = complex(tx[k], ty[k])
        be = bm + (a - 1) * delta
        outl.append(f"{k} placed {bits(a.real)} {bits(a.imag)} {bits(be.real)} {bits(be.imag)} # g={a.real - 1:+.6e} rot={a.imag:+.6e} dx={be.real:+.4f} dy={be.imag:+.4f}")
    else:
        outl.append(line)
open(out, "w", newline="\n").write("\n".join(outl) + "\n")
np.savez(out + ".npz", g=g, rot=rot, tx=tx, ty=ty, eg=eg, er=er, etx=etx, ety=ety)
print("wrote", out)
