"""Does the camera filter the RAW below some exposure time? Tonight's lit ladder at one position (rig night
11, `D-early-LIT-not-dark`: four-shot groups at focus 59523, ISO 100, 0.01, 1, 2.5, 4, 5 and 8 s).

(1) Noise: the same member of two groups (same sensor position, seconds apart), green G2 lattice. The
difference, second frame scaled per 64 x 64 block, over sqrt(1 + k^2), is temporal noise plus whatever the
scene did between them. Blocks whose difference variance is within 1.25 x the model (g S + RN^2) and whose
level is 100 to 12000 DN are noise-only; in those, the correlation of horizontal and vertical neighbours.
A white sensor gives 0; a smoothing filter in the camera gives a positive value.
(2) Signal: member 1 of the first group, green G2 lattice, 128 x 128 tiles with the most texture; power
spectrum (Hann window) in radial bands, the model's white noise subtracted; the share of the 0.30-0.50
cycles/lattice-px band over the 0.05-0.15 band, median over the 60 most textured tiles (same tiles for all
exposures, chosen on the 1 s frame).

Usage: python litfilter.py DIR...
"""
import os
import sys

import numpy as np

import rawio

G, RN = 0.4040, 1.334
B = 64
tiles = None
for d in sys.argv[1:]:
    fi = rawio.frame_index(d)
    by = {}
    for n, v in fi.items():
        by.setdefault(v["member"], []).append(n)
    sh = fi[sorted(fi)[0]]["shutter_s"]
    tmp = os.path.join(rawio.TMP, "lit")

    def g2(n):
        p = rawio.restore(os.path.join(d, n + ".straw"), tmp)
        a, info = rawio.read_tiff(p)
        os.remove(p)
        act, _ = rawio.active(a, info)
        return act[1::2, 0::2].astype(np.float64) - 512

    ch, cv, nb = [], [], 0
    first = None
    for m in (1, 2):
        ns = sorted(by[m])[:2]
        a, b = g2(ns[0]), g2(ns[1])
        if m == 1:
            first = a
        h, w = a.shape[0] // B * B, a.shape[1] // B * B
        A = a[:h, :w].reshape(h // B, B, w // B, B)
        Bb = b[:h, :w].reshape(h // B, B, w // B, B)
        ma, mb = A.mean(axis=(1, 3)), Bb.mean(axis=(1, 3))
        k = np.where(mb > 1, ma / np.maximum(mb, 1), 1)
        D = (A - k[:, None, :, None] * Bb) / np.sqrt(1 + k[:, None, :, None] ** 2)
        D = D - D.mean(axis=(1, 3), keepdims=True)
        model = G * ma + RN ** 2
        var = D.var(axis=(1, 3))
        ok = (ma > 100) & (ma < 12000) & (var < 1.25 * model) & (A.max(axis=(1, 3)) < 15800)
        for (i, j) in np.argwhere(ok):
            blk = D[i, :, j, :]
            ch.append(np.mean(blk[:, :-1] * blk[:, 1:]) / blk.var())
            cv.append(np.mean(blk[:-1, :] * blk[1:, :]) / blk.var())
        nb += int(ok.sum())
    # signal spectrum on textured tiles of member 1
    T = 128
    h, w = first.shape[0] // T * T, first.shape[1] // T * T
    X = first[:h, :w].reshape(h // T, T, w // T, T).transpose(0, 2, 1, 3)
    lev = X.mean(axis=(2, 3))
    gx = np.abs(np.diff(X, axis=3)).mean(axis=(2, 3)) / np.maximum(lev, 1)
    if tiles is None:
        cand = np.argwhere((lev > 300) & (X.max(axis=(2, 3)) < 15000))
        order = np.argsort(-gx[cand[:, 0], cand[:, 1]])
        tiles = cand[order[:60]]
    win = np.outer(np.hanning(T), np.hanning(T))
    fy = np.fft.fftfreq(T)[:, None]
    fx = np.fft.fftfreq(T)[None, :]
    fr = np.hypot(fy, fx)
    hi_b = (fr >= 0.30) & (fr <= 0.50)
    lo_b = (fr >= 0.05) & (fr <= 0.15)
    ratios = []
    for (i, j) in tiles:
        t = X[i, j]
        t = (t - t.mean()) * win
        P = np.abs(np.fft.fft2(t)) ** 2
        noise = (G * lev[i, j] + RN ** 2) * (win ** 2).sum()
        ratios.append((P[hi_b].mean() - noise) / (P[lo_b].mean() - noise))
    print(f"{sh:>5g} s: noise-only blocks {nb}, neighbour corr along row {np.median(ch):+.4f}, along column "
          f"{np.median(cv):+.4f}; signal high/low band power {np.median(ratios):.5f} (60 tiles)", flush=True)
