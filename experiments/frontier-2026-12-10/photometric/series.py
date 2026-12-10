"""The brightness series of a capture's base groups, from flux.py's block means.

  python series.py <flux npz> <out json> [--tier base] [--label NAME]

Per base group k (time order; one per plane, the last taken): the level of member 1 (the member the
pixel-shift assembly normalises a group to) against the stack, by three estimators:
  E_med   chained: median over blocks of the block-mean ratio between consecutive planes
  E_sum   chained: ratio of the summed block means between consecutive planes (flux ratio)
  E_fix   direct: the summed block means over a FIXED set of blocks (lit and unclipped in every group and
          in a 1-block margin around any clipped block) against that sum's stack median
Blocks are 128 x 128 photosites; greens (G1 + G2) unless a channel is named. Valid blocks for a pair:
unclipped in both planes (any member; --clip-share allows a small clipped share for captures whose base
clips widely) and above 30 DN in both.

Precision (control): the same series estimated on two disjoint halves of the blocks (a checkerboard) must
agree; the rms of their difference / sqrt(2) is the estimator's precision on this subject. Plant: group
k's blocks scaled by 1.03 must read 1.0300 at k and 1.0000 elsewhere (exact for these linear estimators;
run as a code check).

Reported: g_k, its slow trend (running median over 15 planes) and the wander w_k = g_k / trend - 1; rms,
largest neighbour step, lag-1 autocorrelation; the same for R/G and B/G (colour wander) and their
regression on w_k; members 2-4 against member 1 inside groups; wander against time.
"""
import argparse
import json

import numpy as np

CH = ('R', 'G1', 'G2', 'B')


def running_median(x, n=15):
    h = n // 2
    return np.array([np.median(x[max(0, i - h):i + h + 1]) for i in range(len(x))])


def base_groups(J, tier):
    rows = [(i, j) for i, j in enumerate(J) if j['tier'] == tier]
    rows.sort(key=lambda r: r[1]['at'])
    last = {}
    for i, j in rows:
        last[j['plane']] = i           # a retake supersedes
    idx = sorted(last.values(), key=lambda i: J[i]['at'])
    return idx


def level(blocks, m, chans):
    """blocks (G, M, 4, by, bx) -> (G, by, bx) mean of the named channels for member m (or all members)."""
    c = [CH.index(x) for x in chans]
    b = blocks[:, :, c].mean(2)
    return b[:, m] if m is not None else b.mean(1)


def chained(L, valid, how, sel=None):
    """Consecutive ratios -> cumulative series normalised to its median."""
    G = L.shape[0]
    r = np.ones(G)
    for k in range(1, G):
        ok = valid[k] & valid[k - 1]
        if sel is not None:
            ok = ok & sel
        a, b = L[k - 1][ok], L[k][ok]
        r[k] = np.median(b / a) if how == 'med' else b.sum() / a.sum()
    g = np.cumprod(r)
    return g / np.median(g)


def fixed(L, valid_all, sel=None):
    ok = valid_all if sel is None else (valid_all & sel)
    s = L[:, ok].sum(1)
    return s / np.median(s)


def stats(w):
    d = np.diff(w)
    ac = float(np.corrcoef(w[:-1], w[1:])[0, 1]) if len(w) > 3 else float('nan')
    return {'rms': float(np.sqrt(np.mean(w ** 2))), 'p2p': float(w.max() - w.min()),
            'max_step': float(np.abs(d).max()) if len(d) else 0.0, 'step_rms': float(np.sqrt(np.mean(d ** 2))) if len(d) else 0.0,
            'lag1': ac}


def analyse(path, tier='base', label=None, verbose=True, clip_share=0.0):
    z = np.load(path)
    J = json.loads(str(z['journal']))
    blocks, clip = z['blocks'], z['clip']
    idx = base_groups(J, tier)
    B = blocks[idx].astype(np.float64)
    C = clip[idx].astype(np.float32).max(1) > clip_share   # a member's clipped share of the block over the limit
    G = len(idx)
    M = B.shape[1]
    Lg = level(B, 0, ('G1', 'G2'))
    lit = Lg > 30
    valid = lit & ~C
    # fixed region: valid in every group, and no clipped neighbour in any group
    from scipy import ndimage
    never = ~ndimage.binary_dilation(C.any(0), iterations=1)
    valid_all = valid.all(0) & never
    by, bx = Lg.shape[1:]
    yy, xx = np.mgrid[0:by, 0:bx]
    chk = ((yy + xx) % 2 == 0)
    out = {'label': label or path, 'groups': G, 'members': M, 'tier': tier, 'blocks_fixed': int(valid_all.sum()),
           'blocks_valid_median': int(np.median(valid.sum((1, 2)))), 'shutter': J[idx[0]]['shutter'], 'iso': J[idx[0]]['iso'],
           'planes': [J[i]['plane'] for i in idx], 'at': [J[i]['at'] for i in idx], 'files': [J[i]['files'][0] for i in idx],
           'target': [J[i]['target'] for i in idx]}
    est = {}
    for name, f in (('med', lambda s: chained(Lg, valid, 'med', s)), ('sum', lambda s: chained(Lg, valid, 'sum', s)),
                    ('fix', lambda s: fixed(Lg, valid_all, s))):
        g = f(None)
        ga, gb = f(chk), f(~chk)
        tr = running_median(g)
        w = g / tr - 1
        wa, wb = ga / running_median(ga) - 1, gb / running_median(gb) - 1
        prec = float(np.sqrt(np.mean((wa - wb) ** 2) / 2))
        prec_raw = float(np.sqrt(np.mean((np.diff(np.log(ga)) - np.diff(np.log(gb))) ** 2) / 2))
        est[name] = {'g': g.tolist(), 'trend': tr.tolist(), 'wander': w.tolist(), 'split_half_precision': prec,
                     'split_half_step_precision': prec_raw, **stats(w),
                     'trend_end_to_end': float(tr[-1] / tr[0] - 1), 'g_p2p': float(g.max() / g.min() - 1)}
    out['estimators'] = est
    # plant: scale one group by 1.03, read back with 'fix' and 'med'
    k = G // 2
    L2 = Lg.copy()
    L2[k] *= 1.03
    out['plant_readback'] = {'fix': float(fixed(L2, valid_all)[k] / fixed(Lg, valid_all)[k]),
                             'med': float(chained(L2, valid, 'med')[k] / chained(Lg, valid, 'med')[k])}
    # colour: R/G and B/G with the fixed estimator (fixed blocks from green's validity)
    wg = np.array(est['fix']['wander'])
    col = {}
    for c in ('R', 'B'):
        Lc = level(B, 0, (c,))
        s = fixed(Lc, valid_all) / fixed(Lg, valid_all)
        tr = running_median(s)
        wc = s / tr - 1
        slope = float(np.polyfit(wg, wc, 1)[0]) if G > 4 and np.isfinite(wc).all() and np.isfinite(wg).all() else float('nan')
        col[c] = {'ratio_to_green': s.tolist(), 'wander': wc.tolist(), **stats(wc), 'slope_on_green_wander': slope,
                  'corr_with_green_wander': float(np.corrcoef(wg, wc)[0, 1]) if G > 4 else float('nan')}
    # colour control: G1 against G2 must not wander
    s = fixed(level(B, 0, ('G1',)), valid_all) / fixed(level(B, 0, ('G2',)), valid_all)
    col['G1_over_G2_control'] = stats(s / running_median(s) - 1)
    out['colour'] = col
    # members inside groups (fixed blocks), relative to member 1
    if M > 1:
        Lm = np.stack([level(B, m, ('G1', 'G2'))[:, valid_all].sum(1) for m in range(M)], 1)    # G, M
        rel = Lm / Lm[:, :1]
        out['members_over_member1'] = {'rms_members_2_to_4': float(np.sqrt(np.mean((rel[:, 1:] - 1) ** 2))),
                                       'max_abs': float(np.abs(rel[:, 1:] - 1).max()),
                                       'group_mean_over_member1_rms': float(np.sqrt(np.mean((rel.mean(1) - 1) ** 2))),
                                       'rel': rel.tolist()}
        # the full exposure-by-exposure series (member order is time order)
        seq = (Lm / np.median(Lm)).ravel()
        tr = np.repeat(running_median(np.median(Lm, 1) / np.median(Lm)), M)
        ws = seq / tr - 1
        out['exposure_series'] = {'wander': ws.tolist(), **stats(ws)}
    if verbose:
        e = est['fix']
        print('%s: %d base groups, %s s ISO %s, fixed blocks %d' % (out['label'], G, out['shutter'], out['iso'], out['blocks_fixed']))
        for n in ('med', 'sum', 'fix'):
            e = est[n]
            print('  %-3s wander rms %.4f  p2p %.4f  max neighbour step %.4f  step rms %.4f  lag1 %+.2f | trend end-to-end %+.4f | split-half precision %.5f (steps %.5f)'
                  % (n, e['rms'], e['p2p'], e['max_step'], e['step_rms'], e['lag1'], e['trend_end_to_end'], e['split_half_precision'],
                     e['split_half_step_precision']))
        print('  plant 1.03 read back: fix %.4f med %.4f' % (out['plant_readback']['fix'], out['plant_readback']['med']))
        for c in ('R', 'B'):
            print('  %s/G wander rms %.5f  slope on green wander %+.3f  corr %+.2f' % (c, col[c]['rms'], col[c]['slope_on_green_wander'],
                                                                                      col[c]['corr_with_green_wander']))
        print('  G1/G2 control wander rms %.5f' % col['G1_over_G2_control']['rms'])
        if M > 1:
            mm = out['members_over_member1']
            print('  members 2-4 over member 1: rms %.4f max %.4f; group mean over member 1 rms %.4f; exposure-by-exposure wander rms %.4f lag1 %+.2f'
                  % (mm['rms_members_2_to_4'], mm['max_abs'], mm['group_mean_over_member1_rms'], out['exposure_series']['rms'],
                     out['exposure_series']['lag1']))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('npz')
    ap.add_argument('out')
    ap.add_argument('--tier', default='base')
    ap.add_argument('--label')
    ap.add_argument('--clip-share', type=float, default=0.0, help='a block is dropped when more than this share of it is clipped')
    a = ap.parse_args()
    res = analyse(a.npz, a.tier, a.label, clip_share=a.clip_share)
    json.dump(res, open(a.out, 'w'))
