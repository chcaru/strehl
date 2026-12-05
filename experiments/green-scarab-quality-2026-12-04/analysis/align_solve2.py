"""Global solve, information-weighted so that a tile only votes along the directions its texture can measure.

usage: align_solve2.py <meas.npz> <out_sidecar> [rot=free|zero] [kappa] [sg2] [keep_sig]
Covariance of a tile's shift = kappa^2 * resid * inv(A) + floor^2 I  (A = weighted structure tensor).
Reports residuals along each tile's best-measured direction (the direction the merge can see), by span and half.
"""
import re
import struct
import sys
import numpy as np
import scipy.sparse as sp

meas, out = sys.argv[1], sys.argv[2]
rot_mode = sys.argv[3] if len(sys.argv) > 3 else "free"
KAPPA = float(sys.argv[4]) if len(sys.argv) > 4 else 12.0
SG2 = float(sys.argv[5]) if len(sys.argv) > 5 else 3e-6
KEEP_SIG = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
SIDE = "C:/Users/chris/AppData/Local/strehl/warpmaps/stack-1796268703331-23913-8a5aaeddca36db32.warpmap.txt"
R = np.load(meas)["rows"]
i, j = R[:, 0].astype(int), R[:, 1].astype(int)
px, py, dx, dy = R[:, 2], R[:, 3], R[:, 4], R[:, 5]
a11, a12, a22, wsum, resid, cover = R[:, 6], R[:, 7], R[:, 8], R[:, 9], R[:, 10], R[:, 11]
n = int(max(j.max(), i.max())) + 1
REF = 91
det = a11 * a22 - a12 * a12
tr = a11 + a22
disc = np.sqrt(np.maximum(tr * tr - 4 * det, 0))
lam_max, lam_min = 0.5 * (tr + disc), 0.5 * (tr - disc)
# best-measured direction (eigenvector of lam_max)
th = 0.5 * np.arctan2(2 * a12, a11 - a22)
nx_, ny_ = np.cos(th), np.sin(th)
sig_best = KAPPA * np.sqrt(resid / np.maximum(lam_max, 1e-30))
keep = (cover > 0.05) & (resid > 0) & (det > 0) & (sig_best < KEEP_SIG) & (np.hypot(dx, dy) < 6.0)
print("measurements", len(R), "kept", int(keep.sum()), " anisotropy lam_max/lam_min median", f"{np.median((lam_max / np.maximum(lam_min, 1e-30))[keep]):.1f}")
sel = keep
i, j, px, py, dx, dy = i[sel], j[sel], px[sel], py[sel], dx[sel], dy[sel]
a11, a12, a22, resid = a11[sel], a12[sel], a22[sel], resid[sel]
nx_, ny_ = nx_[sel], ny_[sel]
det = a11 * a22 - a12 * a12
FLOOR = 0.03 ** 2
c11 = KAPPA ** 2 * resid * a22 / det + FLOOR
c12 = -KAPPA ** 2 * resid * a12 / det
c22 = KAPPA ** 2 * resid * a11 / det + FLOOR
cd = c11 * c22 - c12 * c12
i11, i12, i22 = c22 / cd, -c12 / cd, c11 / cd
u11 = np.sqrt(i11)
u12 = i12 / u11
u22 = np.sqrt(np.maximum(i22 - u12 * u12, 1e-30))
m = len(dx)
NP = 4
g = np.zeros(n); rot = np.zeros(n); tx = np.zeros(n); ty = np.zeros(n)
eng = {}
lines = open(SIDE).read().splitlines()
for line in lines:
    mm = re.match(r"(\d+) placed (\S+) (\S+) (\S+) (\S+)", line)
    if mm:
        eng[int(mm.group(1))] = [struct.unpack(">d", bytes.fromhex(mm.group(k)))[0] for k in range(2, 6)]
eg = np.array([eng[k][0] - 1 for k in range(n)]); er = np.array([eng[k][1] for k in range(n)])
etx = np.array([eng[k][2] for k in range(n)]); ety = np.array([eng[k][3] for k in range(n)])


def predict(g, rot, tx, ty, i, j, qx, qy):
    ai = (1 + g[i]) + 1j * rot[i]
    aj = (1 + g[j]) + 1j * rot[j]
    q = qx + 1j * qy
    p = (q - (tx[i] + 1j * ty[i])) / ai
    d = aj * p + (tx[j] + 1j * ty[j]) - q
    return d.real, d.imag, p.real, p.imag


SR2, ST2 = 1e-6, 0.03
w_h = np.ones(m)
for outer in range(8):
    pdx, pdy, prx, pry = predict(g, rot, tx, ty, i, j, px, py)
    rows, cols, vals = [], [], []
    r0x, r0y = dx - pdx, dy - pdy
    one = np.ones(m)
    Jx = [(j * NP + 0, prx), (i * NP + 0, -prx), (j * NP + 1, -pry), (i * NP + 1, pry), (j * NP + 2, one), (i * NP + 2, -one)]
    Jy = [(j * NP + 0, pry), (i * NP + 0, -pry), (j * NP + 1, prx), (i * NP + 1, -prx), (j * NP + 3, one), (i * NP + 3, -one)]
    sw = np.sqrt(w_h)
    idx = np.arange(m)
    for c, v in Jx:
        rows.append(idx); cols.append(c); vals.append(sw * u11 * v)
    for c, v in Jy:
        rows.append(idx); cols.append(c); vals.append(sw * u12 * v)
    for c, v in Jy:
        rows.append(idx + m); cols.append(c); vals.append(sw * u22 * v)
    b = np.concatenate([sw * (u11 * r0x + u12 * r0y), sw * (u22 * r0y)])
    eq = 2 * m
    cur = [g, rot, tx, ty]
    sig = [SG2, SR2, ST2, ST2]
    for u in range(NP):
        k = np.arange(1, n - 1)
        for off, coef in ((-1, 1.0), (0, -2.0), (1, 1.0)):
            rows.append(eq + k - 1); cols.append((k + off) * NP + u); vals.append(np.full(n - 2, coef / sig[u]))
        b = np.concatenate([b, -(cur[u][:-2] - 2 * cur[u][1:-1] + cur[u][2:]) / sig[u]])
        eq += n - 2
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
    wx, wy = u11 * (dx - pdx) + u12 * (dy - pdy), u22 * (dy - pdy)
    rn = np.hypot(wx, wy)
    w_h = np.where(rn > 2.0, 2.0 / rn, 1.0)
    if outer in (0, 7):
        print(f"iter {outer}: whitened rms {np.sqrt((rn ** 2).mean()):.2f} median {np.median(rn):.2f}  step {np.abs(sol).max():.2e}")


def census(name, g_, r_, tx_, ty_):
    pdx, pdy, _, _ = predict(g_, r_, tx_, ty_, i, j, px, py)
    e = np.abs((dx - pdx) * nx_ + (dy - pdy) * ny_)
    span = j - i
    print(f"{name}: |residual| along each tile's best-measured direction, plane px, median / 90th percentile")
    for s in (1, 2, 4, 8):
        parts = []
        for lo, hi in ((0, 91), (91, n)):
            s_ = (span == s) & (j >= lo) & (j < hi)
            parts.append(f"{np.median(e[s_]):.3f} / {np.percentile(e[s_], 90):.3f} ({int(s_.sum())})")
        print(f"   span {s}:  planes 0-90 {parts[0]}    planes 91-181 {parts[1]}")


census("this solve", g, rot, tx, ty)
census("engine sidecar", eg, er, etx, ety)
print("scale rate, ppm per plane, by 15-plane range:  this solve | engine")
for lo in range(0, 180, 15):
    hi = min(lo + 15, n - 1)
    print(f"   {lo:3d}-{hi:3d}: {(g[hi] - g[lo]) / (hi - lo) * 1e6:+7.1f} | {(eg[hi] - eg[lo]) / (hi - lo) * 1e6:+7.1f}     rot urad/plane {(rot[hi] - rot[lo]) / (hi - lo) * 1e6:+6.1f} | {(er[hi] - er[lo]) / (hi - lo) * 1e6:+6.1f}    t {tx[lo]:+6.2f},{ty[lo]:+6.2f} | {etx[lo]:+6.2f},{ety[lo]:+6.2f}")
delta = 1.0 + 0.0j


def bits(x):
    return struct.pack(">d", float(x)).hex()


outl = []
for line in lines:
    mm = re.match(r"(\d+) placed ", line)
    if mm:
        k = int(mm.group(1))
        a = complex(1 + g[k], rot[k])
        be = complex(tx[k], ty[k]) + (a - 1) * delta
        outl.append(f"{k} placed {bits(a.real)} {bits(a.imag)} {bits(be.real)} {bits(be.imag)} # g={a.real - 1:+.6e} rot={a.imag:+.6e} dx={be.real:+.4f} dy={be.imag:+.4f}")
    else:
        outl.append(line)
open(out, "w", newline="\n").write("\n".join(outl) + "\n")
np.savez(out + ".npz", g=g, rot=rot, tx=tx, ty=ty, eg=eg, er=er, etx=etx, ety=ety)
print("wrote", out)
