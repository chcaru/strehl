"""qf-review-lampsteps, questions c and d: the proposal's estimator on member 1, its dead band, and its chain.

    python -I deadband.py <label> <data.npz> [<label> <data.npz> ...]

Reads the lane's block sums (measure.py's npz: per frame, per 128 x 128 block, per CFA site, the sum over black;
a near-clip flag per block). Read only. For each capture, the base tier, member 1 of each plane in capture order:

  step_k    median over qualifying blocks and sites of log(m1[k+1] / m1[k]) (a block and site qualify with no
            near-clip flag in either frame and at least 300 DN mean over black in both): the proposal's estimator
            (section 4a: member 1, median of per-block log ratios, consecutive planes).
  chain_n   the level from links of n planes (k -> k+n), n = 1, 2, 4, 8, 16: fewer links, more focus change per
            link. If links carried no bias the chains would agree; their spread is the systematic error that a
            whole-chain correction would apply.
  site      the same chain (n = 1) per CFA site: what one gain per plane leaves as colour.

The proposal's dead band (section 4a): gains stay exactly 1 unless some |step_k| >= 3 %. Planted on each
capture's own member-1 sums (whole frames, all sites alike, so the true added step is known exactly):
  D   a drift of 0.5 % per plane over 20 planes from the middle (about 10.5 % in all), no single step over 0.5 %;
  S29 one lasting step of 2.9 % from the middle;  S31 the same at 3.1 %.
For each: the largest |step| read, whether the band admits the capture, and the range of the gains the proposal
would then apply (the whole chain at the first plane's gauge; and, where chain_1 and the direct comparison with the
last plane disagree by more than 2 %, only the abrupt part, as section 4a's closure rule says).
Fooled by: flux moving across block edges with focus and breathing (the reason for the median; chain_n tests it);
a light change confined to near-clip blocks (dropped).
"""
import json
import sys

import numpy as np

SAMPLES = 64 * 64
MIN = 300.0 * SAMPLES


def member1(path):
    z = np.load(path)
    meta = json.loads(str(z['meta']))
    rows = meta['rows']
    g = {}
    for i, r in enumerate(rows):
        if r['tier'] == 'base':
            g.setdefault(r['group'], []).append(i)
    order = sorted(g, key=lambda k: min(rows[i]['unix_ms'] or 0 for i in g[k]))
    idx = []
    for k in order:
        m = sorted(g[k], key=lambda i: rows[i]['member'] or 0)
        idx.append(m[0])
    planes = [rows[i]['plane'] for i in idx]
    return z['sums'][idx].astype(np.float64), z['clip'][idx], planes


def step(s, c, a, b, site=None):
    ok = (c[a] == 0) & (c[b] == 0)
    ok = ok[..., None] & (s[a] >= MIN) & (s[b] >= MIN)
    if site is not None:
        o = ok[..., site]
        return float(np.median(np.log(s[b][..., site][o] / s[a][..., site][o]))) if o.sum() >= 8 else np.nan
    return float(np.median(np.log(s[b][ok] / s[a][ok]))) if ok.sum() >= 8 else np.nan


def chain(s, c, n):
    """Level (log) of every plane from links of n planes; planes between link ends by their own n-chain from
    the nearest earlier offset (offsets 0..n-1 each start from a 1-step chain)."""
    k = len(s)
    one = np.concatenate([[0.0], np.cumsum([step(s, c, i, i + 1) for i in range(k - 1)])])
    if n == 1:
        return one
    lv = np.full(k, np.nan)
    for o in range(min(n, k)):
        lv[o] = one[o]
        for i in range(o + n, k, n):
            lv[i] = lv[i - n] + step(s, c, i - n, i)
    return lv


def report(label, s, c, planes, out):
    k = len(s)
    st = np.array([step(s, c, i, i + 1) for i in range(k - 1)])
    lv = np.concatenate([[0.0], np.cumsum(st)])
    direct = np.array([step(s, c, i, k - 1) for i in range(k)])
    direct = -(direct - direct[0])  # level of plane i relative to plane 0, from one comparison with the last
    cvd = float(np.nanmax(np.abs(np.exp(direct - lv) - 1)))
    run = np.array([np.median(st[max(0, i - 4):i + 5]) for i in range(len(st))])
    abrupt = st - run
    chains = {n: chain(s, c, n) for n in (1, 2, 4, 8, 16)}
    dev = {n: float(np.nanmax(np.abs(np.exp(chains[n] - chains[1]) - 1))) for n in chains}
    site = np.zeros((k, 4))
    for cc in range(4):
        site[1:, cc] = np.cumsum([step(s, c, i, i + 1, cc) for i in range(k - 1)])
    rel = site - lv[:, None]
    sspread = float(np.nanmax(np.exp(rel.max(1) - rel.min(1)) - 1))
    admit = bool(np.nanmax(np.abs(np.expm1(st))) >= 0.03)
    line = ('%-22s planes %3d | max|step| %.2f %% (at plane %d) | abrupt max %.2f %% | level range %.2f %% | '
            'chain vs direct %.2f %% | chain_n vs chain_1 max: %s | site spread %.2f %% | band admits: %s' % (
                label, k, 100 * np.nanmax(np.abs(np.expm1(st))), planes[int(np.nanargmax(np.abs(st))) + 1],
                100 * np.nanmax(np.abs(np.expm1(abrupt))), 100 * (np.exp(lv.max() - lv.min()) - 1), 100 * cvd,
                ' '.join('n%d %.2f %%' % (n, 100 * dev[n]) for n in (2, 4, 8, 16)), 100 * sspread, admit))
    print(line)
    out.append(line)
    return st, lv, cvd, abrupt


def plant(s, kind):
    k = len(s)
    m = k // 2
    f = np.ones(k)
    if kind == 'D':
        for i in range(m, k):
            f[i] = 1.005 ** min(i - m + 1, 20)
    else:
        f[m:] = 1.029 if kind == 'S29' else 1.031
    return s * f[:, None, None, None], f


def main():
    out = []
    a = sys.argv[1:]
    for label, path in zip(a[0::2], a[1::2]):
        s, c, planes = member1(path)
        st, lv, cvd, abrupt = report(label, s, c, planes, out)
        for kind in ('D', 'S29', 'S31'):
            sp, f = plant(s, kind)
            st2 = np.array([step(sp, c, i, i + 1) for i in range(len(sp) - 1)])
            lv2 = np.concatenate([[0.0], np.cumsum(st2)])
            admit = bool(np.nanmax(np.abs(np.expm1(st2))) >= 0.03)
            if admit:
                whole = 100 * (np.exp(lv2.max() - lv2.min()) - 1)
                run = np.array([np.median(st2[max(0, i - 4):i + 5]) for i in range(len(st2))])
                ab = np.where(np.abs(np.expm1(st2)) >= 0.03, st2, 0.0)
                abl = np.concatenate([[0.0], np.cumsum(ab)])
                part = 100 * (np.exp(abl.max() - abl.min()) - 1)
                verdict = ('admitted: whole-chain gains span %.2f %%; abrupt-only (steps >= 3 %%) span %.2f %%; '
                           'closure rule picks %s' % (whole, part, 'abrupt-only' if cvd > 0.02 else 'whole chain'))
            else:
                verdict = 'not admitted: gains 1, the planted change stays in the picture'
            line = '    plant %-3s true range %.2f %%, max|step| read %.2f %%: %s' % (
                kind, 100 * (f.max() / f.min() - 1), 100 * np.nanmax(np.abs(np.expm1(st2))), verdict)
            print(line)
            out.append(line)
    open('C:/strehl-scratch/impl/qf-review-lampsteps/tables/deadband.txt', 'w').write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
