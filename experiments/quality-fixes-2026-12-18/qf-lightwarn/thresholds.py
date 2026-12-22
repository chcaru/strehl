"""qf-lightwarn, stage zero: the light measure on member 1 of each base plane, from qf-lampsteps' block sums.

    python -I thresholds.py OUT.txt LABEL=DATA.npz [LABEL=DATA.npz ...]

Reads measure.py's npz (qf-lampsteps: per frame, per 128 x 128 photosite block, per CFA site, the sum over black;
per block the count of photosites at or over 0.95 of the range). Read only. Per capture, base tier, member 1 of
each group in capture order (one group a plane; a plane taken again keeps its last group):

  step_k   ln(m1[k+1] / m1[k]): the median over qualifying blocks and sites of the per-block log ratio. A block and
           site qualify with no near-clip photosite in the block in either frame and a mean of at least 300 DN over
           black in both (the review's estimator, scripts/deadband.py, unchanged). Per site: the same median over
           that site's blocks.
  level    the chain of steps (links of one plane).
  window   the largest |level[j] - level[i]| with 0 < j - i <= W planes: a change over W planes, whatever its
           steps. W = 16.
  closure  the same window from links of 4 planes (level4[j] - level4[i] for j - i a multiple of 4, up to 16):
           a slow bias of the one-plane links through focus would make the two disagree.
  range    max - min of the level over the whole stack.
  site     the largest per-site step, and the largest difference between a site's step and the joint step.

Fooled by: flux moving across block edges with focus and breathing (the median, and the closure check);
a light change confined to near-clip blocks (dropped); blocks under 300 DN (a dark ground) give no reading.
"""
import json
import sys

import numpy as np

SAMPLES = 64 * 64
MIN = 300.0 * SAMPLES
W = 16


def member1(path):
    z = np.load(path)
    meta = json.loads(str(z['meta']))
    rows = meta['rows']
    groups = {}
    for i, r in enumerate(rows):
        if r['tier'] == 'base':
            groups.setdefault(r['group'], []).append(i)
    # One group a plane: the last taken (a retake replaces the plane's group).
    by_plane = {}
    for k, idx in groups.items():
        t = min(rows[i]['unix_ms'] or 0 for i in idx)
        p = rows[idx[0]]['plane']
        if p not in by_plane or t >= by_plane[p][0]:
            by_plane[p] = (t, k, idx)
    order = sorted(by_plane.values(), key=lambda v: v[0])
    idx = [sorted(v[2], key=lambda i: rows[i]['member'] or 0)[0] for v in order]
    planes = [rows[i]['plane'] for i in idx]
    return z['sums'][idx].astype(np.float64), z['clip'][idx], planes


def step(s, c, a, b, site=None):
    ok = (c[a] == 0) & (c[b] == 0)
    ok = ok[..., None] & (s[a] >= MIN) & (s[b] >= MIN)
    if site is not None:
        o = ok[..., site]
        return float(np.median(np.log(s[b][..., site][o] / s[a][..., site][o]))) if o.sum() >= 8 else np.nan
    return float(np.median(np.log(s[b][ok] / s[a][ok]))) if ok.sum() >= 8 else np.nan


def window(level, w, stride=1):
    best, at = 0.0, None
    k = len(level)
    for i in range(k):
        for j in range(i + stride, min(k, i + w + 1), stride):
            d = level[j] - level[i]
            if np.isfinite(d) and abs(d) > abs(best):
                best, at = d, (i, j)
    return best, at


def link_level(s, c, n):
    """Level of each plane from links of n planes, for offsets 0..n-1 separately (each offset its own chain,
    starting at 0): only differences within one offset class are meaningful."""
    k = len(s)
    lv = np.full(k, np.nan)
    for o in range(min(n, k)):
        lv[o] = 0.0
        for i in range(o + n, k, n):
            lv[i] = lv[i - n] + step(s, c, i - n, i)
    return lv


def report(label, s, c, planes):
    k = len(s)
    st = np.array([step(s, c, i, i + 1) for i in range(k - 1)])
    sites = np.array([[step(s, c, i, i + 1, q) for q in range(4)] for i in range(k - 1)])
    lv = np.concatenate([[0.0], np.cumsum(np.nan_to_num(st))])
    win, at = window(lv, W)
    lv4 = link_level(s, c, 4)
    win4, at4 = window(lv4, W, 4)
    pct = lambda x: 100 * np.expm1(x)
    i = int(np.nanargmax(np.abs(st)))
    si = np.unravel_index(int(np.nanargmax(np.abs(sites))), sites.shape)
    dev = np.nanmax(np.abs(sites - st[:, None]))
    out = {
        'label': label, 'planes': k,
        'max_step_pct': pct(abs(st[i])), 'max_step_planes': (planes[i], planes[i + 1]),
        'p99_step_pct': pct(np.nanpercentile(np.abs(st), 99)),
        'max_site_step_pct': pct(abs(sites[si])), 'max_site_step_site': 'R G1 G2 B'.split()[si[1]],
        'max_site_minus_joint_pct': 100 * dev,
        'window16_pct': pct(abs(win)), 'window16_planes': at and (planes[at[0]], planes[at[1]]),
        'window16_links4_pct': pct(abs(win4)),
        'range_pct': 100 * (np.exp(lv.max() - lv.min()) - 1),
        'nan_steps': int(np.isnan(st).sum()),
    }
    return out


def main():
    out_path = sys.argv[1]
    lines = []
    for arg in sys.argv[2:]:
        label, path = arg.split('=', 1)
        s, c, planes = member1(path)
        r = report(label, s, c, planes)
        line = ('%-14s planes %3d | step max %5.2f %% (planes %s) p99 %5.2f %% | site step max %5.2f %% (%s), '
                'site - joint max %5.2f %% | 16-plane change %5.2f %% (planes %s), from links of 4 %5.2f %% | '
                'range %5.2f %% | unread steps %d') % (
            r['label'], r['planes'], r['max_step_pct'], r['max_step_planes'], r['p99_step_pct'],
            r['max_site_step_pct'], r['max_site_step_site'], r['max_site_minus_joint_pct'], r['window16_pct'],
            r['window16_planes'], r['window16_links4_pct'], r['range_pct'], r['nan_steps'])
        print(line, flush=True)
        lines.append(line)
    open(out_path, 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
