"""Review qf-review-huekeep: the forms on every above-white pixel of a dump (numpy copies, before the
peak's gamut map): the lane's `hue` and `hue-lum`, and my unbuilt `r2` (hand-over from today's own
ratios, smoothstep over two stops, at today's luminance). u'v' hue is kept by the gamut map's blend,
so the u'v' turn here is the file's; luminance and Oklab steps are before the map.

usage: python r2check.py <dump prefix> [<dump prefix> ...]
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-huekeep/scripts')
import col  # noqa: E402
from forms import hue, r2, today  # noqa: E402

FORMS = {'today': today, 'hue': lambda v: hue(v), 'hue-lum': lambda v: hue(v, lum=True),
         'r2-2-lum': lambda v: r2(v, 2, True), 'r2-1-lum': lambda v: r2(v, 1, True)}
rng = np.random.default_rng(7)
for prefix in sys.argv[1:]:
    idx, rec, flg, meta = col.load_dump(prefix)
    W, H = meta['width'], meta['height']
    A = (idx & 0x80000000) != 0
    lin = (idx[A] & 0x7FFFFFFF).astype(np.int64)
    pre = rec[A, 0:3].astype(np.float64)
    Y = pre @ col.Y709
    cyan = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0)
    core = cyan & (Y >= 2)
    out = {k: f(pre) for k, f in FORMS.items()}
    hp, _ = col.hue_of('uv', pre @ col.M709_2020.T)
    okp = col.oklab709(pre)
    colour = np.hypot(okp[:, 1], okp[:, 2]) / np.maximum(np.abs(okp[:, 0]), 1e-9) > 0.08
    print(f'== {prefix.split("/")[-1]}: above-white {A.sum()}, cores {core.sum()}')
    for k, o in out.items():
        h, _ = col.hue_of('uv', o @ col.M709_2020.T)
        t = np.abs(col.dh(h, hp))
        yr = (o @ col.Y709) / (out['today'] @ col.Y709)
        L = o @ col.M709_2020.T * meta['white']
        over = ((L > meta['peak']) | (L < 0)).any(1).sum()
        mxr = o.max(1) / out['today'].max(1)
        print(f'{k:9s} cores |turn| p50 {np.median(t[core]) if core.sum() else float("nan"):.2f}; coloured |turn| p50 '
              f'{np.median(t[colour]):.2f} p95 {np.percentile(t[colour], 95):.2f}; light/today p5/p50 '
              f'{np.percentile(yr, 5):.3f}/{np.median(yr):.3f}; largest channel/today p50/p95 {np.median(mxr):.3f}/'
              f'{np.percentile(mxr, 95):.3f}; outside 0..peak before the map {over}')
    # hue steps between above-white neighbours, Oklab, before the map
    pos = np.full(H * W, -1, np.int64)
    pos[lin] = np.arange(lin.size)
    pos = pos.reshape(H, W)
    mx = pre.max(1)
    pa, pb = [], []
    for dy, dx in ((0, 1), (1, 0)):
        a, b = pos[:H - dy, :W - dx], pos[dy:, dx:]
        m = (a >= 0) & (b >= 0)
        pa.append(a[m]); pb.append(b[m])
    pa, pb = np.concatenate(pa), np.concatenate(pb)
    sel = colour[pa] & colour[pb] & ((mx[pa] < 4) | (mx[pb] < 4))
    cells = []
    hues = {'pre': col.oklab709(pre)}
    hues.update({k: col.oklab709(o) for k, o in out.items()})
    for k, lab in hues.items():
        hh = np.degrees(np.arctan2(lab[:, 2], lab[:, 1]))
        cells.append(f'{k} {100 * np.mean(np.abs(col.dh(hh[pa[sel]], hh[pb[sel]])) > 10):.2f}')
    print(f'hue steps over 10 deg, neighbours with a pixel under 4x white (n={sel.sum()}): ' + ' | '.join(cells))
    del pos
    # order: 2000 random above-white colours on a ramp from just over white to 21x
    pick = rng.choice(pre.shape[0], size=min(2000, pre.shape[0]), replace=False)
    base = pre[pick] / pre[pick].max(1, keepdims=True)
    e = 1.00001 + np.arange(2001) * 0.01
    for k in ('hue', 'hue-lum', 'r2-2-lum'):
        f = FORMS[k]
        falls = 0
        for c in base:
            o = f(c[None] * e[:, None])
            for ch in range(3):
                if c[ch] > 0:
                    falls += int(np.sum(np.diff(o[:, ch]) < -1e-9 * np.abs(o[1:, ch])))
        print(f'order on a ramp, {k}: falls {falls} over {len(base)} colours x 2000 steps')
