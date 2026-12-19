"""qf-review-pinned: are the green flames in any RAW frame? And the true colour of the pinned core.

    python -I rawflame.py <off master> <white master> <ladder master> <out.txt>

1. Offsets: every frame gets the offset rawtruth reg found if its log-luma corrcoef there is >= 0.9, else the
   offset of the nearest frame (by number) that has one (highlight frames sit beside their base group).
2. Colour transform: the master's BT.709 linear colour is fitted as M @ camera white-balanced RGB (least squares,
   no offset) on quads of the sharpest base frame that are unpinned, between 0.02 and 0.8 of the pin, and smooth
   (luma within 10 % of its 3 x 3 quad mean in the master). Control: the fit's residual on held-out quads of
   another sharp frame.
3. Flame quads (master off: G >= 0.4, G >= 1.6 max(R, B), within 40 px of the fused plateau, white's G at most 0.7
   of off's): for every frame in the window of the 40 frames sharpest at the stripe (gradient energy of G over
   the plateau's 40 px surround, base frames; highlight frames take their base group's), the quad's colour in
   BT.709 (M) with its level in master units (ratio x value / pin, base pin = 1); per quad the most green frame
   (largest G / max(R, B) with G >= 0.1 of white and nothing pinned). Reported: how many flame quads have any frame
   reaching the master's own G / max(R, B) there, and the distribution of the best frame's ratio.
4. Core truth: the violet place's quads in the ladder's 1/125 s frames (nothing pinned) and the 12-05 1/15 s
   frames (G pinned; R and B not), as log2 R/G and B/G in BT.709 (M) and camera white balance.
"""
import csv
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-pinned/scripts')
import rawtruth as rt  # noqa: E402

offp, whitep, ladp, outp = sys.argv[1:5]
out = open(outp, 'w')


def say(s):
    out.write(s + '\n')
    print(s, flush=True)


def win(p):
    m = tifffile.memmap(p, mode='r')
    return np.asarray(m[rt.MY0:rt.MY1, rt.MX0:rt.MX1], np.float32)


def quadmask(m):
    h, w = m.shape[0] // 2, m.shape[1] // 2
    return m[:2 * h, :2 * w].reshape(h, 2, w, 2).any(axis=(1, 3))


off, wht, lad = win(offp), win(whitep), win(ladp)
R, G, B = off[..., 0], off[..., 1], off[..., 2]
Y = 0.2126 * R + 0.7152 * G + 0.0722 * B
core = G >= 5.0
near40 = ndi.binary_dilation(core, iterations=40)
UNBIASED = len(sys.argv) > 5 and sys.argv[5] == 'unbiased'
flame = (G >= 0.4) & (G >= 1.6 * np.maximum(R, B)) & near40
if not UNBIASED:
    flame &= wht[..., 1] <= 0.7 * G
say('# flame place %s: %d px' % ('by the off master alone (unbiased)' if UNBIASED else 'off and white', flame.sum()))
violet = (Y >= 2) & (G < 0.85 * np.minimum(R, B))
fq, vq, sq = quadmask(flame), quadmask(violet), quadmask(near40 & ~ndi.binary_dilation(core, iterations=4))
offq = rt.master_quads(offp)  # (h, w, 3)
ldx, ldy, _ = rt.phase(rt.logl(np.moveaxis(off, 2, 0), 4.0), rt.logl(np.moveaxis(lad, 2, 0), 4.0))
qshift = {'ggs': (0, 0), 'lad': (int(round(ldx / 2)), int(round(ldy / 2)))}


def offsets(tag, master):
    reg = {int(r['frame']): r for r in csv.DictReader(open(rt.ROOT / tag / 'reg.tsv'), delimiter='\t')}
    rs = rt.rows(tag)
    ml = rt.logl(np.moveaxis(rt.master_quads(master), 2, 0), 4.0)
    good = {}
    for n, r in reg.items():
        q, _ = rt.quads(tag, rs[n])
        dx, dy = int(r['dx']), int(r['dy'])
        hq, wq = q.shape[1], q.shape[2]
        if dy < 0 or dx < 0 or dy + hq > ml.shape[0] or dx + wq > ml.shape[1]:
            continue
        fl = rt.logl(np.minimum(q, rt.CPIN), rt.CPIN)
        if np.corrcoef(ml[dy:dy + hq, dx:dx + wq].ravel(), fl.ravel())[0, 1] >= 0.9:
            good[n] = (dx, dy)
    keys = np.array(sorted(good))
    res = {}
    for n in reg:
        k = keys[np.argmin(np.abs(keys - n))]
        res[n] = good[k]
    return reg, rs, res, len(good)


# 2. colour transform from the sharpest 12-05 base frame
reg, rs, offs, ngood = offsets('ggs', offp)
say('# 12-05: %d frames registered directly (corrcoef >= 0.9), the rest take the nearest one\'s offset' % ngood)


def sharp_at_stripe(tag, reg, rs, offs, sx, sy):
    my, mx = np.nonzero(sq)
    e = {}
    for n, r in reg.items():
        if r['tier'] != 'base':
            continue
        q, _ = rt.quads(tag, rs[n])
        dx, dy = offs[n]
        fx, fy = mx + sx - dx, my + sy - dy
        ok = (fx >= 1) & (fy >= 1) & (fx < q.shape[2] - 1) & (fy < q.shape[1] - 1)
        g = np.minimum(q[1], rt.CPIN)
        gx = g[fy[ok], fx[ok] + 1] - g[fy[ok], fx[ok] - 1]
        gy = g[fy[ok] + 1, fx[ok]] - g[fy[ok] - 1, fx[ok]]
        e[n] = float(np.mean(gx * gx + gy * gy))
    return e


def fit_m(tag, n, offs):
    q, pin = rt.quads(tag, rs[n])
    dx, dy = offs[n]
    hq, wq = q.shape[1], q.shape[2]
    mq = offq[dy:dy + hq, dx:dx + wq]
    my = 0.2126 * mq[..., 0] + 0.7152 * mq[..., 1] + 0.0722 * mq[..., 2]
    smooth = np.abs(my - ndi.uniform_filter(my, 3)) <= 0.1 * np.maximum(my, 1e-6)
    lev = q[1] / rt.CPIN
    ok = smooth & ~pin.any(axis=0) & (lev > 0.02) & (lev < 0.8) & ~ndi.binary_dilation(pin.any(axis=0), iterations=2)
    X = q[:, ok].T
    Yv = mq[ok]
    return X, Yv


e = sharp_at_stripe('ggs', reg, rs, offs, 0, 0)
order = sorted(e, key=lambda n: -e[n])
X1, Y1 = fit_m('ggs', order[0], offs)
M, *_ = np.linalg.lstsq(X1, Y1, rcond=None)
M = M.T
X2, Y2 = fit_m('ggs', order[4], offs)
pred = X2 @ M.T
rel = np.median(np.abs(pred - Y2) / np.maximum(Y2, 1e-3), axis=0)
say('# colour fit on frame %d (%d quads): M (BT.709 from camera WB RGB, per unit of master / DN)\n# %s' % (
    order[0], len(X1), np.array2string(M, precision=7).replace('\n', '\n# ')))
say('# held-out frame %d (%d quads): median relative error per channel %s; '
    'log2 R/G, B/G of the sums: master %.3f %.3f, predicted %.3f %.3f' % (
        order[4], len(X2), np.round(rel, 3).tolist(), np.log2(Y2[:, 0].sum() / Y2[:, 1].sum()),
        np.log2(Y2[:, 2].sum() / Y2[:, 1].sum()), np.log2(pred[:, 0].sum() / pred[:, 1].sum()),
        np.log2(pred[:, 2].sum() / pred[:, 1].sum())))
Mn = M / M.sum(axis=1, keepdims=True).mean()   # shape only, for colour ratios
say('# sharpest base frames at the stripe: %s' % order[:8])


def run(tag, master):
    global reg, rs, offs
    if tag == 'lad':
        reg, rs, offs, ng = offsets('lad', master)
        say('# ladder: %d frames registered directly' % ng)
    sx, sy = qshift[tag]
    e = sharp_at_stripe(tag, reg, rs, offs, sx, sy)
    top = set(sorted(e, key=lambda n: -e[n])[:40])
    base_of = {}
    for n, r in reg.items():
        base_of[n] = int(r['m1']) if r['m1'] not in ('None', '') else None
    win_frames = [n for n in reg if (n in top) or (reg[n]['tier'] == 'highlight' and base_of[n] in
                                                   {int(reg[t]['m1']) for t in top})]
    say('# %s: window of %d frames (%d base sharpest at the stripe, planes about frames %d..%d)' % (
        tag, len(win_frames), len(top), min(top), max(top)))
    my, mx = np.nonzero(fq)
    best = np.zeros(len(mx))
    bestlev = np.zeros(len(mx))
    hsum = np.zeros((3, len(mx)))
    hcnt = np.zeros(len(mx))
    rows = []
    vy, vx = np.nonzero(vq)
    vacc = {}
    for n in sorted(win_frames):
        r = reg[n]
        q, pin = rt.quads(tag, rs[n])
        dx, dy = offs[n]
        ratio = 1.0 if r['tier'] == 'base' else float(r['ratio'])
        if np.isnan(ratio):
            continue
        rgb = np.einsum('ij,jyx->iyx', M, q) * ratio  # master units
        anyp = pin.any(axis=0)
        for k, (yy, xx) in (('flame', (my, mx)),):
            fx, fy = xx + sx - dx, yy + sy - dy
            ok = (fx >= 0) & (fy >= 0) & (fx < q.shape[2]) & (fy < q.shape[1])
            c = np.zeros((3, len(xx)))
            c[:, ok] = rgb[:, fy[ok], fx[ok]]
            pp = np.ones(len(xx), bool)
            pp[ok] = anyp[fy[ok], fx[ok]]
            gr = c[1] / np.maximum(np.maximum(c[0], c[2]), 1e-6)
            valid = ok & ~pp & (c[1] >= 0.1)
            upd = valid & (gr > best)
            best[upd] = gr[upd]
            bestlev[upd] = c[1][upd]
            if r['tier'] == 'highlight':
                hsum[:, valid] += c[:, valid]
                hcnt[valid] += 1
            rows.append((n, r['tier'], ratio, int(valid.sum()), int((ok & pp).sum()),
                         float(np.median(gr[valid])) if valid.any() else np.nan,
                         float(np.median(c[1][valid])) if valid.any() else np.nan))
        fx, fy = vx + sx - dx, vy + sy - dy
        ok = (fx >= 0) & (fy >= 0) & (fx < q.shape[2]) & (fy < q.shape[1])
        gp = (pin[1] | pin[2])[fy[ok], fx[ok]]
        rbp = (pin[0] | pin[3])[fy[ok], fx[ok]]
        cam = q[:, fy[ok], fx[ok]]
        rg = 'base' if r['tier'] == 'base' else ('1/15' if ratio < 15 else '1/125')
        for label, sel in (('nothing pinned', ~gp & ~rbp), ('G pinned, R and B not', gp & ~rbp)):
            a = vacc.setdefault((rg, label), np.zeros(7))
            s = cam[:, sel]
            a[0] += sel.sum()
            a[1:4] += s.sum(axis=1)
            a[4:7] += (M @ s).sum(axis=1)
    say('# %s flame quads: %d; per frame: frame tier ratio valid_quads pinned_quads median G/max(R,B) median G' % (
        tag, len(mx)))
    for row in rows:
        say('F\t%s\t%d\t%s\t%.1f\t%d\t%d\t%.3f\t%.3f' % (tag, row[0], row[1], row[2], row[3], row[4], row[5],
                                                         row[6]))
    mg = offq[my, mx]
    mratio = mg[:, 1] / np.maximum(np.maximum(mg[:, 0], mg[:, 2]), 1e-6)
    seen = best > 0
    say('# %s flame quads with any valid frame: %d of %d; master off G/max(R,B) there median %.2f; '
        'best frame G/max(R,B) median %.2f p90 %.2f p99 %.2f; quads where some frame reaches the master\'s ratio: '
        '%d (%.1f %%)' % (tag, seen.sum(), len(mx), np.median(mratio[seen]), np.median(best[seen]),
                         np.percentile(best[seen], 90), np.percentile(best[seen], 99),
                         int((best[seen] >= mratio[seen]).sum()), 100.0 * (best[seen] >= mratio[seen]).mean()))
    hv = hcnt > 0
    raw = hsum[:, hv] / hcnt[hv]
    wq = rt.master_quads(whitep)[my, mx][hv].T
    oq = offq[my, mx][hv].T

    def chroma(c):
        return np.stack([np.log2(np.maximum(c[0], 1e-6) / np.maximum(c[1], 1e-6)),
                         np.log2(np.maximum(c[2], 1e-6) / np.maximum(c[1], 1e-6))])
    cr, co, cw = chroma(raw), chroma(oq), chroma(wq)
    do = np.hypot(*(co - cr))
    dw = np.hypot(*(cw - cr))
    say('# %s flame quads, the window\'s highlight frames averaged per quad (%d quads): G median raw %.3f off %.3f '
        'white %.3f; log2 R/G, B/G median raw %+.2f %+.2f off %+.2f %+.2f white %+.2f %+.2f; chroma distance to raw '
        'median off %.3f white %.3f, white nearer in %.1f %%; |log2 G / raw G| median off %.3f white %.3f, white '
        'nearer in %.1f %%' % (
            tag, hv.sum(), np.median(raw[1]), np.median(oq[1]), np.median(wq[1]), *np.median(cr, axis=1),
            *np.median(co, axis=1), *np.median(cw, axis=1), np.median(do), np.median(dw), 100.0 * (dw < do).mean(),
            np.median(np.abs(np.log2(oq[1] / raw[1]))), np.median(np.abs(np.log2(wq[1] / raw[1]))),
            100.0 * (np.abs(np.log2(wq[1] / raw[1])) < np.abs(np.log2(oq[1] / raw[1]))).mean()))
    say('# %s violet place, quads summed over the window: rung, which quads, n, camera WB log2 R/G B/G, '
        'BT.709 log2 R/G B/G' % tag)
    for (rg, label), a in sorted(vacc.items()):
        if a[0] == 0:
            continue
        say('V\t%s\t%s\t%s\t%d\t%+.3f\t%+.3f\t%+.3f\t%+.3f' % (tag, rg, label, a[0], np.log2(a[1] / a[2]),
                                                             np.log2(a[3] / a[2]), np.log2(a[4] / a[5]),
                                                             np.log2(a[6] / a[5])))


run('ggs', offp)
run('lad', ladp)
for arm, a in (('off', off), ('white', wht)):
    s = a[violet]
    say('# master %s at the violet place: BT.709 log2 R/G %+.3f B/G %+.3f' % (
        arm, np.log2(s[:, 0].sum() / s[:, 1].sum()), np.log2(s[:, 2].sum() / s[:, 1].sum())))
out.close()
