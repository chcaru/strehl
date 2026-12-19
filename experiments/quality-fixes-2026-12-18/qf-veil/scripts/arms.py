"""Lane qf-veil: design arms emulated on the engine's region dump (luma only, no ensemble blend, no hull).

    python -I arms.py <dump prefix> <region> <out.json> [ey0 ey1 ex0 ex1]

Every arm rebuilds the fold in the rectangle from the dumped per-frame coefficients and weights, with the weights of
some levels changed; the eye's edge profile (fixed edges from the rebuilt fold, when the edge window is given) and
the band-pass contrast of the whole rectangle are reported against the unchanged rebuild.

Arms:
  today            the dumped weights
  compose L/B/F/C  the engine prototype's rule: levels >= L composed from bins of B frames, each bin weighted by
                   the share of the coefficient's footprint (+-2^(L-F) fine px) whose fine level F elected it
                   (depth = weighted mean label), counting fine coefficients whose largest pooled evidence over
                   frames is >= C noise units (C = 0: every one), cover 0.5.
"""
import json
import sys

import numpy as np

import dumplib as DL

prefix, region, outp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
edge = list(map(int, sys.argv[4:8])) if len(sys.argv) >= 8 else None
d = DL.Dump(prefix, region)
fr = np.array(d.frames, np.float64)
W = {k: d.stack(k, 'w').astype(np.float64) for k in d.levels}


def compose_arm(L, B, F, C, cover=0.5):
    wf = W[F]
    den = wf.sum(0)
    depth = np.where(den > 0, (wf * fr[:, None, None]).sum(0) / np.where(den > 0, den, 1), np.nan)
    if C > 0:
        ev = d.stack(F, 'ev').max(0)
        conf = (ev >= C).astype(np.float64)
    else:
        conf = np.ones_like(den)
    conf[~np.isfinite(depth)] = 0
    nb = int(fr.max()) // B + 1
    bins = (fr // B).astype(int)
    cf = d.meta[F]['cut']
    out_w = dict(W)
    for k in d.levels:
        if k < L:
            continue
        ck = d.meta[k]['cut']
        s = 1 << (k - F)
        Lk = d.stack(k, 'l').astype(np.float64)
        h, wdt = Lk.shape[1:]
        # per bin fold values at this level
        sel_b = np.full((nb, h, wdt), np.nan)
        for b in range(nb):
            m = bins == b
            if not m.any():
                continue
            wb = W[k][m]
            db = wb.sum(0)
            sel_b[b] = np.where(db > 0, (wb * Lk[m]).sum(0) / np.where(db > 0, db, 1), np.nan)
        u = np.clip((depth - (B - 1) / 2) / B, 0, nb - 1)
        b0 = np.floor(u).astype(int)
        fra = u - b0
        new = np.full((h, wdt), np.nan)
        for yy in range(h):
            for xx in range(wdt):
                gy, gx = ck[1] + yy, ck[0] + xx
                y0, y1 = gy * s - s - cf[1], gy * s + s + 1 - cf[1]
                x0, x1 = gx * s - s - cf[0], gx * s + s + 1 - cf[0]
                if y0 < 0 or x0 < 0 or y1 > depth.shape[0] or x1 > depth.shape[1]:
                    continue
                cc = conf[y0:y1, x0:x1]
                if cc.sum() < cover * cc.size:
                    continue
                hist = np.zeros(nb)
                bb, ff = b0[y0:y1, x0:x1], fra[y0:y1, x0:x1]
                ok = cc > 0
                np.add.at(hist, bb[ok], (cc * (1 - ff))[ok])
                np.add.at(hist, np.minimum(bb[ok] + 1, nb - 1), (cc * ff)[ok])
                vals = sel_b[:, yy, xx]
                g = np.isfinite(vals) & (hist > 0)
                if g.any():
                    new[yy, xx] = (hist[g] * vals[g]).sum() / hist[g].sum()
        out_w[k] = new
    return out_w


def front_arm(L, B, F, Z=4.0):
    """The engine's arm `front`: levels >= L composed from the NEAREST bin of B frames whose fine-level (F) pooled
    evidence, max over the bin's frames and mean over the coefficient's footprint centre (+-2^(L-F)/2), is >= Z times
    the pooled noise expectation (2^(F+1) - 1) and an interior local maximum through focus; that bin alone."""
    nb = int(fr.max()) // B + 1
    bins = (fr // B).astype(int)
    ev = d.stack(F, 'ev').astype(np.float64)
    fev = np.zeros((nb,) + ev.shape[1:])
    for b in range(nb):
        m = bins == b
        if m.any():
            fev[b] = ev[m].max(0)
    floor = Z * (2 ** (F + 1) - 1)
    cf = d.meta[F]['cut']
    out_w = dict(W)
    for k in d.levels:
        if k < L:
            continue
        ck = d.meta[k]['cut']
        s = 1 << (k - F)
        hw = max(s // 2, 1)
        Lk = d.stack(k, 'l').astype(np.float64)
        h, wdt = Lk.shape[1:]
        sel_b = np.full((nb, h, wdt), np.nan)
        for b in range(nb):
            m = bins == b
            if not m.any():
                continue
            wb = W[k][m]
            db = wb.sum(0)
            sel_b[b] = np.where(db > 0, (wb * Lk[m]).sum(0) / np.where(db > 0, db, 1), np.nan)
        new = np.full((h, wdt), np.nan)
        picks = np.full((h, wdt), -1)
        for yy in range(h):
            for xx in range(wdt):
                gy, gx = ck[1] + yy, ck[0] + xx
                y0, y1 = gy * s - hw - cf[1], gy * s + hw + 1 - cf[1]
                x0, x1 = gx * s - hw - cf[0], gx * s + hw + 1 - cf[0]
                if y0 < 0 or x0 < 0 or y1 > fev.shape[1] or x1 > fev.shape[2]:
                    continue
                z = fev[:, y0:y1, x0:x1].mean((1, 2))
                for b in range(nb - 2, 0, -1):
                    if z[b] >= floor and z[b] > z[b - 1] and z[b] >= z[b + 1]:
                        if np.isfinite(sel_b[b, yy, xx]):
                            new[yy, xx] = sel_b[b, yy, xx]
                            picks[yy, xx] = b
                        break
        out_w[k] = new
        PICKS[k] = picks
    return out_w


PICKS = {}


def rebuild(spec):
    """spec: dict k -> weights array (frames,h,w) or a composed level value array (h,w)."""
    fused = DL.fuse_levels(d, {k: v for k, v in spec.items() if v.ndim == 3})
    for k, v in spec.items():
        if v.ndim == 2:
            fused[k] = np.where(np.isfinite(v), v, fused[k])
    return DL.collapse(d, fused)


today = rebuild({})
res = {'prefix': prefix, 'region': region}
arms = {'today': today}
for L, B, F, C in ((2, 4, 0, 0),):
    arms['compose %d/%d/%d/%d' % (L, B, F, C)] = rebuild(compose_arm(L, B, F, C))
for L, B, F in ((2, 4, 1), (2, 2, 1), (1, 2, 0), (3, 4, 1)):
    arms['front %d/%d/%d' % (L, B, F)] = rebuild(front_arm(L, B, F))
np.savez_compressed(outp[:-5] + '.npz', **{k.replace(' ', '_').replace('/', '-'): v for k, v in arms.items()})
if edge:
    ey0, ey1, ex0, ex1 = edge
    from veil_profile import profile_rows
    c0 = d.meta[0]['cut']
    rows = [today[y - c0[1], ex0 - c0[0] - 80:ex1 - c0[0] + 15] for y in range(ey0, ey1)]
    _, edges = profile_rows(rows, ex0, ex1, 0.5)
    DS = (-40, -32, -24, -16, -12, -8, -4, -2, 0, 4)

    def fixed(a):
        pr = []
        for y, e in zip(range(ey0, ey1), edges.astype(int)):
            row = a[y - c0[1]]
            base = row[e - c0[0] - 75:e - c0[0] - 50].mean()
            if base > 0:
                pr.append([row[e - c0[0] + dd] / base - 1 for dd in DS])
        return {int(2 * dd): round(float(v), 3) for dd, v in zip(DS, np.median(np.array(pr), 0))}

    res['profile'] = {k: fixed(v) for k, v in arms.items()}
    for k, v in res['profile'].items():
        print(k, v)
json.dump(res, open(outp, 'w'), indent=1)
