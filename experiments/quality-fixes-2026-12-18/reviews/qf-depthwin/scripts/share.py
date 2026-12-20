"""qf-review-depthwin: what line 7's share (HDR export pixels moved by 4 codes or more) measures.

    python -I share.py decompose <today.avif> <arm.avif> <window dir>
        the share split: where the arm's level moved (the difference low-passed, sigma 8 px, over 4 codes) and where
        only texture moved (the high-pass of the difference over 4 codes, the low-pass under 2); inside and outside
        the window's level-0 windowed cells
    python -I share.py proxy <today master> <today.avif> <a master> <b master> [...]
        fits per channel a lookup from linear master value to export code on today's pair (binned medians, log
        bins), checks it on today (proxy against the real export), then reports the proxy share of px moved by 4
        codes or more between master a and each b
"""
import json
import pathlib
import sys

import imagecodecs
import numpy as np
import tifffile
from scipy import ndimage as ndi


def avif(p):
    return imagecodecs.avif_decode(pathlib.Path(p).read_bytes())[..., :3].astype(np.float32)


def cmd_decompose(pa, pb, wdir):
    A, B = avif(pa), avif(pb)
    d = B - A
    moved = np.abs(d).max(-1) >= 4
    lp = np.stack([ndi.gaussian_filter(d[..., c], 8) for c in range(3)], -1)
    hp = d - lp
    lvl = np.abs(lp).max(-1) >= 4
    tex = (np.abs(hp).max(-1) >= 4) & (np.abs(lp).max(-1) < 2)
    doc = json.loads((pathlib.Path(wdir) / 'window.json').read_text())
    cw, ch = doc['cells']
    raw = np.fromfile(pathlib.Path(wdir) / doc['data'], '<f4').reshape(doc['levels'], 2, ch, cw)
    win0 = raw[0, 0] > -1e8
    winany = (raw[:, 0] > -1e8).any(0)
    H, W = moved.shape
    up = lambda m: np.kron(m, np.ones((16, 16), bool))[:H, :W]
    w0, wa = up(win0), up(winany)
    print('%s vs %s: moved %.4f; of the frame: level moved (low-pass over 4) %.4f, texture only (high-pass over 4, '
          'low-pass under 2) %.4f; moved pixels inside the level-moved area %.4f of all moved' % (
              pa, pb, moved.mean(), lvl.mean(), tex.mean(), (moved & lvl).sum() / max(moved.sum(), 1)))
    print('  windowed at level 0: %.3f of the frame, moved there %.4f; windowed at some level: %.3f, moved there '
          '%.4f; open at every level: moved there %.4f; share of all moved px inside some window %.3f' % (
              w0.mean(), moved[w0].mean(), wa.mean(), moved[wa].mean(), moved[~wa].mean(),
              (moved & wa).sum() / max(moved.sum(), 1)))


def cmd_proxy(pt, pe, pa, pbs):
    mt = tifffile.memmap(pt, mode='r')
    E = avif(pe)
    H, W = E.shape[:2]
    sub = (slice(None, None, 3), slice(None, None, 3))
    M = np.asarray(mt[sub]).astype(np.float32)
    Es = E[sub]
    edges = np.concatenate([[-1e9], np.geomspace(1e-5, 64, 400), [1e9]])
    lut = []
    for c in range(3):
        x, y = M[..., c].ravel(), Es[..., c].ravel()
        idx = np.digitize(x, edges)
        med = np.array([np.median(y[idx == i]) if (idx == i).sum() > 20 else np.nan for i in range(len(edges) + 1)])
        ok = ~np.isnan(med)
        med = np.interp(np.arange(len(med)), np.nonzero(ok)[0], med[ok])
        med = np.maximum.accumulate(med)
        lut.append(med)

    def apply(m):
        out = np.empty(m.shape, np.float32)
        for c in range(3):
            out[..., c] = lut[c][np.digitize(m[..., c], edges)]
        return out

    P = apply(np.asarray(mt[sub]).astype(np.float32))
    err = np.abs(P - Es).max(-1)
    print('proxy fitted on %s / %s (every 3rd px): |proxy - export| p50 %.1f p90 %.1f codes; share over 4 %.3f' % (
        pt, pe, np.median(err), np.percentile(err, 90), (err >= 4).mean()))
    Pa = apply(np.asarray(tifffile.memmap(pa, mode='r')[sub]).astype(np.float32))
    for pb in pbs:
        Pb = apply(np.asarray(tifffile.memmap(pb, mode='r')[sub]).astype(np.float32))
        mv = np.abs(Pb - Pa).max(-1) >= 4
        print('  proxy share moved by 4 or more, %s -> %s: %.4f' % (pa, pb, mv.mean()))


if __name__ == '__main__':
    if sys.argv[1] == 'decompose':
        cmd_decompose(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        cmd_proxy(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
