"""Review qf-review-huekeep: neighbours straddling the peak's gamut map (it acts on one, not the other),
uncoded light of today (arm 0) and `hue` (arm 2) from a dump: hue steps over 10 degrees (Oklab) and
the ICtCp intensity step, against neighbours where the map acts on neither and on both.

usage: python gamutedge.py <dump prefix> [...]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402

for prefix in sys.argv[1:]:
    idx, rec, flg, meta = col.load_dump(prefix)
    W, H = meta['width'], meta['height']
    A = (idx & 0x80000000) != 0
    lin = (idx[A] & 0x7FFFFFFF).astype(np.int64)
    r = rec[A].astype(np.float64)
    f = flg[A]
    pre = r[:, 0:3] @ col.M709_2020.T * meta['white']
    arms = {'today': (r[:, 3:6], f & 1), 'hue': (r[:, 9:12], (f >> 2) & 1)}
    pos = np.full(H * W, -1, np.int64)
    pos[lin] = np.arange(lin.size)
    pos = pos.reshape(H, W)
    pa, pb = [], []
    for dy, dx in ((0, 1), (1, 0)):
        a, b = pos[:H - dy, :W - dx], pos[dy:, dx:]
        m = (a >= 0) & (b >= 0)
        pa.append(a[m]); pb.append(b[m])
    pa, pb = np.concatenate(pa), np.concatenate(pb)
    del pos
    okp = col.oklab2020(pre)
    colour = np.hypot(okp[:, 1], okp[:, 2]) / np.maximum(np.abs(okp[:, 0]), 1e-9) > 0.08
    hp = np.degrees(np.arctan2(okp[:, 2], okp[:, 1]))
    print(f'== {prefix.split("/")[-1]}')
    for name, (L, g) in arms.items():
        ok = col.oklab2020(L)
        h = np.degrees(np.arctan2(ok[:, 2], ok[:, 1]))
        I = 720 * col.ictcp(L)[:, 0]
        cells = []
        for lab, sel in (('neither', (g[pa] == 0) & (g[pb] == 0)), ('straddle', g[pa] != g[pb]),
                         ('both', (g[pa] == 1) & (g[pb] == 1))):
            s = sel & colour[pa] & colour[pb]
            if s.sum() < 50:
                cells.append(f'{lab} n={s.sum()}')
                continue
            st = np.mean(np.abs(col.dh(h[pa[s]], h[pb[s]])) > 10)
            sp = np.mean(np.abs(col.dh(hp[pa[s]], hp[pb[s]])) > 10)
            cells.append(f'{lab} n={s.sum()}: steps {100 * st:.1f} % (pre {100 * sp:.1f} %), |dI| p50/p95 '
                         f'{np.median(np.abs(I[pa[s]] - I[pb[s]])):.1f}/{np.percentile(np.abs(I[pa[s]] - I[pb[s]]), 95):.1f}')
        print(f'{name}: ' + ' | '.join(cells))
