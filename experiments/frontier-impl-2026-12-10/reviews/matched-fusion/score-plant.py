"""Review of lane matched-fusion: score the planted stacks dumped by `review_plant_dump`
(crates/strehl-core/src/pyramid-lifted-arm-review.rs, copied beside this file).

    python -I score-plant.py <dump dir> <out.json>

Per variant and arm, error against the planted scene over A0's, B1 / B2 / B3, three ways:
  lane   the lane's score: overlapping binomial band-pass stand-ins, one best gain per band, whole image
  ring   crisp rings 0.02 cy/px (B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.48), one best gain per ring (fold.md:
         "after the best gain per tile and ring"; here the image is the tile)
  tring  the same per 128 px tile and 0.03 cy/px ring (16 tiles)
Arm "oracle" (flat-depth variants only): the per-frequency matched filter with the true transfer,
sum_k H_k Y_k / sum_k H_k^2, H_k = exp(-(k - D)^2 / 2 s_bin^2), applied to the dumped planes by FFT. Spectral
leakage of the non-periodic sinusoids across bins of different width makes it inexact where signal dominates
(B1, B2); where noise dominates (B3) it agrees with the exact construction of controls-plant.py.
For the dense variants (four interleaved sub-stacks at a quarter-plane offset): fold.md's criterion 0b statistic
as zerob.py computes it (rings, offsets 1..3), against each arm's true error, so that 0b can be checked against
a truth.
"""
import json
import pathlib
import re
import sys

import numpy as np

D = pathlib.Path(sys.argv[1])
OUT = sys.argv[2]
N = 512
M = 24
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.48))
ARMS = ['a0', 'p1g', 'p1n', 'p2g', 'mean']


def load(name):
    return np.fromfile(D / name, dtype='<f4').astype(np.float64).reshape(N, N)


meta = (D / 'meta.txt').read_text()
WIDTHS = {m.group(1): json.loads(m.group(2)) for m in re.finditer(r'^(\S+) widths (\[.*\])$', meta, re.M)}
KS = {}
for m in re.finditer(r'^(\S+) sub (\d+) .* k (\[.*\])$', meta, re.M):
    KS[(m.group(1), int(m.group(2)))] = json.loads(m.group(3))


# ---------- the lane's score (reproduced, to check the dump) ----------
def blur5(a):
    k = np.array([1, 4, 6, 4, 1], float) / 16
    p = np.pad(a, 2, mode='edge')
    t = sum(k[j] * p[:, j:j + a.shape[1]] for j in range(5))
    return sum(k[j] * t[j:j + a.shape[0], :] for j in range(5))


def bands3(img):
    g = img.copy()
    out = []
    for passes in (1, 3, 9):
        n = g.copy()
        for _ in range(passes):
            n = blur5(n)
        out.append(g - n)
        g = n
    return out  # B3, B2, B1 stand-ins


def lane_err(est, truth):
    e, t = bands3(est), bands3(truth)
    res = []
    for b in (2, 1, 0):  # B1, B2, B3
        tt = (t[b][M:-M, M:-M] ** 2).sum()
        te = (t[b][M:-M, M:-M] * e[b][M:-M, M:-M]).sum()
        ee = (e[b][M:-M, M:-M] ** 2).sum()
        res.append(tt - te * te / ee)
    return np.array(res)


# ---------- ring scores ----------
def ring_setup(T, width):
    fy = np.fft.fftfreq(T)[:, None]
    fx = np.fft.fftfreq(T)[None, :]
    fr = np.hypot(fy, fx)
    edges = np.arange(0.0, 0.5 + 1e-9, width)
    lab = np.digitize(fr, edges) - 1
    centre = 0.5 * (edges[:-1] + edges[1:])
    bor = np.array([next((b for b, (lo, hi) in enumerate(BANDS) if lo <= f < hi), -1) for f in centre])
    return lab, bor, len(centre)


def ring_err_tiles(est, truth, T, width, starts):
    lab, bor, nr = ring_setup(T, width)
    win = np.outer(np.hanning(T), np.hanning(T))
    ok = (lab >= 0) & (lab < nr)
    err = np.zeros(3)
    sig = np.zeros(3)
    for y in starts:
        for x in starts:
            a = est[y:y + T, x:x + T]
            t = truth[y:y + T, x:x + T]
            Fa = np.fft.fft2((a - a.mean()) * win)
            Ft = np.fft.fft2((t - t.mean()) * win)
            tt = np.bincount(lab[ok], (np.abs(Ft) ** 2)[ok], nr)
            ee = np.bincount(lab[ok], (np.abs(Fa) ** 2)[ok], nr)
            te = np.bincount(lab[ok], (Fa * np.conj(Ft)).real[ok], nr)
            e = tt - np.where(ee > 0, te * te / np.maximum(ee, 1e-300), 0)
            for b in range(3):
                err[b] += e[bor == b].sum()
                sig[b] += tt[bor == b].sum()
    return err, sig


def ring_err(est, truth):
    return ring_err_tiles(est, truth, N - 2 * 32, 0.02, [32])


def tring_err(est, truth):
    return ring_err_tiles(est, truth, 128, 0.03, [32, 144, 256, 352])


def oracle(variant, sub, dep):
    ks = KS[(variant, sub)]
    widths = WIDTHS[variant]
    fy = np.fft.fftfreq(N)[:, None]
    fx = np.fft.fftfreq(N)[None, :]
    fr = np.hypot(fy, fx)
    f0, f1 = 0.03, 0.48
    with np.errstate(divide='ignore'):
        t = np.log(np.maximum(fr, 1e-9) / f0) / np.log(f1 / f0)
    b = np.clip(np.floor(t * 16), 0, 15).astype(int)
    s = np.array(widths)[b]
    num = np.zeros((N, N), complex)
    den = np.zeros((N, N))
    for j, k in enumerate(ks):
        y = load('%s-s%d-plane%03d.f32' % (variant, sub, j))
        H = np.exp(-(k - dep) ** 2 / (2 * s * s))
        H[0, 0] = 1.0
        num += H * np.fft.fft2(y)
        den += H * H
    return np.fft.ifft2(num / den).real


res = {}
variants = sorted({m.group(1) for m in re.finditer(r'^(\S+) sub 0 ', meta, re.M)})
for v in variants:
    subs = sorted(s for (vv, s) in KS if vv == v)
    truth = load('%s-truth.f32' % v)
    flat = re.search(r'^%s sub 0 .* flat Some\(([\d.]+)\)' % re.escape(v), meta, re.M)
    arms = list(ARMS) + (['oracle'] if flat and (D / ('%s-s0-plane000.f32' % v)).exists() else [])
    out = {}
    ests = {}
    for s in subs:
        for a in arms:
            if a == 'oracle':
                ests[(s, a)] = oracle(v, s, float(flat.group(1)))
            else:
                ests[(s, a)] = load('%s-s%d-%s.f32' % (v, s, a))
    for kind, fn in (('lane', lane_err), ('ring', lambda e, t: ring_err(e, t)[0]),
                     ('tring', lambda e, t: tring_err(e, t)[0])):
        rows = {}
        for a in arms:
            errs = np.array([fn(ests[(s, a)], truth) for s in subs]).mean(axis=0)
            rows[a] = errs
        out[kind] = {a: (rows[a] / rows['a0']).tolist() for a in arms}
        out[kind + '_a0_abs'] = rows['a0'].tolist()
    _, sig = ring_err(ests[(subs[0], 'a0')], truth)
    out['ring_a0_err_over_signal'] = (np.array(out['ring_a0_abs']) / sig).tolist()
    # per-ring transfer (projection) of each arm against the scene, B3 rings, sub 0
    lab, bor, nr = ring_setup(N - 64, 0.02)
    win = np.outer(np.hanning(N - 64), np.hanning(N - 64))
    ok = (lab >= 0) & (lab < nr)
    Ft = np.fft.fft2((truth[32:-32, 32:-32] - truth[32:-32, 32:-32].mean()) * win)
    tt = np.bincount(lab[ok], (np.abs(Ft) ** 2)[ok], nr)
    tr = {}
    for a in arms:
        e = ests[(subs[0], a)][32:-32, 32:-32]
        Fa = np.fft.fft2((e - e.mean()) * win)
        te = np.bincount(lab[ok], (Fa * np.conj(Ft)).real[ok], nr)
        tr[a] = [round(float(x), 4) for x in (te / np.maximum(tt, 1e-300))[3:24]]
    out['transfer_rings_0.07_to_0.47'] = tr
    if len(subs) == 4:
        # criterion 0b on the plant (zerob.py's statistic on one 448 px tile), and each arm's true error
        T = N - 64
        lab, bor, nr = ring_setup(T, 0.02)
        ok = (lab >= 0) & (lab < nr)

        def sp(img):
            a = img[32:32 + T, 32:32 + T]
            return np.fft.fft2((a - a.mean()) * win)

        S = {k: sp(e) for k, e in ests.items()}
        X = lambda p, q: np.bincount(lab[ok], (S[p] * np.conj(S[q])).real[ok], nr)
        A = lambda p: np.bincount(lab[ok], (np.abs(S[p]) ** 2)[ok], nr)
        zb = {}
        for a in arms:
            if a == 'a0':
                continue
            per = {}
            for d in (1, 2, 3):
                tot = [np.zeros(nr) for _ in range(5)]
                for r in range(4 - d):
                    p, q = r, r + d
                    s0, sa = X((p, 'a0'), (q, 'a0')), X((p, a), (q, a))
                    n0 = 0.5 * (A((p, 'a0')) + A((q, 'a0'))) - s0
                    na = 0.5 * (A((p, a)) + A((q, a))) - sa
                    xm = X((p, a), (q, 'a0'))
                    for i, vv in enumerate((s0, sa, n0, na, xm)):
                        tot[i] += vv
                s0, sa, n0, na, xm = tot
                row = {}
                for bnd in range(3):
                    sel = (bor == bnd) & (s0 > 0) & (sa > 0)
                    nmt = float((na[sel] * s0[sel] / sa[sel]).sum() / n0[sel].sum())
                    notnoise = 1.0 - xm[sel] ** 2 / (s0[sel] * sa[sel])
                    row['B%d' % (bnd + 1)] = {'noise_removed': 1 - nmt,
                                              'not_noise': float((notnoise * s0[sel]).sum() / n0[sel].sum())}
                per[d] = row
            zb[a] = per
        out['zerob'] = zb
    res[v] = out
    print(v, json.dumps({k: out[k] for k in ('lane', 'ring', 'tring', 'ring_a0_err_over_signal')}), flush=True)
json.dump(res, open(OUT, 'w'), indent=1)
