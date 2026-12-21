"""qf-lampsteps, question 1: light steps inside four-shot groups and between planes, from measure.py's sums.

    python analyse.py DATA.npz OUT_PREFIX [--min-dn 300] [--min-dn-hl 100]

Tiers: `base`, and each highlight rung by its shutter (`highlight@65551`), each its own series. Blocks
must reach MIN_DN over black per site in base groups, MIN_DN_HL in highlight groups (a black-level error
e shrinks a read step by S / (S + e) but cannot make one).

Estimators (stated before reading any owner capture):
- INSIDE A GROUP. A block and CFA site qualify when no member has a photosite near the clip in the block
  and the site's mean is at least MIN_DN over black in every member. For each qualifying block and
  site, each member's sum is divided by the mean of the four. A member's gain is the median of those ratios over blocks
  and sites (also per site, and as a ratio of sums). The four gains are normalised to mean 1. The
  group's range is max - min.
- BETWEEN PLANES (same tier, consecutive planes). Each group's block sums are averaged over its
  members. Blocks qualify as above in both groups. The step is the median over blocks and sites of
  the ratio next / this. Defocus spreads light but keeps a large block's sum nearly unchanged, so a
  focus change moves single blocks up and down; a change of the light moves all of them together.
  The spread of the per-block ratios (inter-quartile range of their logs) is reported beside each
  step: a step with a small spread is the light. The abrupt part is the step's log less the running
  median of the logs over 9 neighbours.
- BASE AGAINST HIGHLIGHT companion in the same plane: the ratio of their member-mean sums over blocks
  unclipped in the base group, divided by its own median over the stack (the shutter ratio cancels).

How it can be fooled: a block with a near-clip photosite in any frame is dropped, but a highlight just
under the 0.95 line is kept and can be non-linear; the one-photosite shift changes a block's sum by
the light entering and leaving one edge (the 2-photosite shift control bounds it); focus breathing
moves content across block edges (between planes only); a moving glint changes a few blocks (the
median rejects a minority); a step common to every member of a group is invisible inside the group.
"""
import argparse
import json

import numpy as np

SAMPLES = 64 * 64  # per site per block
PLANT_STEP = 1.02


def load(path):
    z = np.load(path)
    meta = json.loads(str(z['meta']))
    return meta, {k: z[k] for k in z.files if k != 'meta'}


def groups_of(rows):
    g = {}
    for i, r in enumerate(rows):
        g.setdefault(r['group'], []).append(i)
    out = []
    for gid, idx in g.items():
        idx = sorted(idx, key=lambda i: rows[i]['member'] or 0)
        r0 = rows[idx[0]]
        tier = 'base' if r0['tier'] == 'base' else '%s@%s' % (r0['tier'], r0['shutter'])
        out.append({'group': gid, 'idx': idx, 'plane': r0['plane'], 'tier': tier,
                    'shutter': r0['shutter'], 'unix_ms': min(rows[i]['unix_ms'] or 0 for i in idx)})
    return sorted(out, key=lambda x: (x['unix_ms'], x['group']))


def qualify(sums, clip, idx, min_dn):
    """Per block and CFA site: no near-clip photosite in the block in any frame of idx, and the site's
    mean at least min_dn over black in every frame of idx."""
    ok = np.all(clip[idx] == 0, axis=0)[..., None]
    return ok & np.all(sums[idx] >= min_dn * SAMPLES, axis=0)


def inside_group(sums, clip, idx, min_dn):
    ok = qualify(sums, clip, idx, min_dn)
    n = int(ok.sum())
    if n < 8 or len(idx) < 2:
        return None
    s = sums[idx][:, ok].astype(np.float64)  # members x (block, site) pairs
    r = s / s.mean(axis=0, keepdims=True)
    g = np.median(r, axis=1)
    g_sum = s.sum(axis=1) / s.sum(axis=1).mean()
    g = g / g.mean()
    rs = sums[idx].astype(np.float64) / sums[idx].astype(np.float64).mean(axis=0, keepdims=True)
    g_site = np.array([[np.median(rs[k][..., c][ok[..., c]]) if ok[..., c].sum() >= 4 else np.nan
                        for c in range(4)] for k in range(len(idx))])
    g_site = g_site / np.nanmean(g_site, axis=0, keepdims=True)
    return {'blocks': n, 'gain': g.tolist(), 'gain_site': g_site.tolist(),
            'gain_ratio_of_sums': g_sum.tolist(), 'range': float(g.max() - g.min()),
            'range_ratio_of_sums': float(g_sum.max() - g_sum.min()),
            'site_range_max': float(np.nanmax(np.nanmax(g_site, axis=0) - np.nanmin(g_site, axis=0)))
            if np.isfinite(g_site).any() else None}


def shift_control(sums, sx2, sy2, clip, i, min_dn):
    ok = qualify(sums, clip, [i], min_dn)
    if ok.sum() < 8:
        return None
    a = sums[i][ok].astype(np.float64)
    return {'x2': float(np.median(sx2[i][ok] / a)), 'y2': float(np.median(sy2[i][ok] / a)),
            'x2_ratio_of_sums': float(sx2[i][ok].sum() / a.sum()), 'blocks': int(ok.sum())}


def pair(sums, clip, ia, ib, min_dn):
    ma = sums[ia].mean(axis=0)
    mb = sums[ib].mean(axis=0)
    ok = np.all(clip[ia + ib] == 0, axis=0)[..., None]
    ok = ok & (ma >= min_dn * SAMPLES) & (mb >= min_dn * SAMPLES)
    if ok.sum() < 8:
        return None
    lr = np.log(mb[ok].astype(np.float64) / ma[ok])
    q1, q3 = np.percentile(lr, [25, 75])
    return {'step': float(np.exp(np.median(lr))), 'iqr_log': float(q3 - q1), 'blocks': int(ok.sum())}


def base_vs_highlight(sums, clip, ib, ih, min_dn):
    mb = sums[ib].mean(axis=0)
    mh = sums[ih].mean(axis=0)
    ok = np.all(clip[ib] == 0, axis=0)[..., None] & (mh >= min_dn * SAMPLES)
    if ok.sum() < 8:
        return None
    return {'ratio': float(np.median(mb[ok] / mh[ok])), 'blocks': int(ok.sum())}


def dist(v):
    v = np.abs(np.asarray([x for x in v if x is not None], dtype=np.float64))
    if not len(v):
        return None
    return {'n': int(len(v)), 'median': float(np.median(v)), 'p90': float(np.percentile(v, 90)),
            'max': float(v.max()), 'over_1pct': int((v > 0.01).sum()), 'over_2pct': int((v > 0.02).sum()),
            'over_5pct': int((v > 0.05).sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data')
    ap.add_argument('out')
    ap.add_argument('--min-dn', type=float, default=300.0)
    ap.add_argument('--min-dn-hl', type=float, default=100.0)
    a = ap.parse_args()
    meta, z = load(a.data)
    rows, sums, clip = meta['rows'], z['sums'], z['clip']
    gs = groups_of(rows)
    res = {'capture': meta['capture'], 'min_dn': a.min_dn, 'frames': len(rows), 'groups': []}
    for g in gs:
        e = {k: g[k] for k in ('group', 'plane', 'tier', 'shutter', 'unix_ms')}
        e['members'] = [rows[i]['member'] for i in g['idx']]
        e['files'] = [rows[i]['name'] for i in g['idx']]
        thr = a.min_dn if g['tier'] == 'base' else a.min_dn_hl
        e['inside'] = inside_group(sums, clip, g['idx'], thr)
        e['shift'] = [shift_control(sums, z['sx2'], z['sy2'], clip, i, thr) for i in g['idx']]
        res['groups'].append(e)
    # planted control
    if 'p_sums' in z:
        pl = []
        for i in range(len(rows)):
            ok = qualify(sums, clip, [i], a.min_dn) & (z['p_clip'][i] == 0)[..., None]
            if ok.sum() >= 8:
                pl.append(float(np.median(z['p_sums'][i][ok] / sums[i][ok])))
        res['plant'] = {'gain': meta['plant'], 'measured': pl}
    # between planes, per tier
    res['series'] = {}
    for tier in sorted({g['tier'] for g in gs}):
        tg = [g for g in gs if g['tier'] == tier and len(g['idx']) >= 1]
        steps = []
        for ga, gb in zip(tg, tg[1:]):
            p = pair(sums, clip, ga['idx'], gb['idx'], a.min_dn if tier == 'base' else a.min_dn_hl)
            steps.append({'from': ga['group'], 'to': gb['group'], 'plane_from': ga['plane'],
                          'plane_to': gb['plane'], 'dt_s': (gb['unix_ms'] - ga['unix_ms']) / 1000, **(p or {})})
        ls = np.array([np.log(s['step']) if 'step' in s else np.nan for s in steps])
        trend = np.array([np.nanmedian(ls[max(0, i - 4):i + 5]) if np.isfinite(ls[max(0, i - 4):i + 5]).any()
                          else np.nan for i in range(len(ls))])
        for s, t, l in zip(steps, trend, ls):
            s['abrupt'] = float(np.expm1(l - t)) if np.isfinite(l) and np.isfinite(t) else None
        level = np.exp(np.nancumsum(np.nan_to_num(ls)))
        res['series'][tier] = {'steps': steps, 'level': [1.0] + level.tolist()}
        # Planted step in the real series (control): every group from the middle one on carries a gain of
        # PLANT_STEP, as a lasting change of the lamp would; the step read there should be the planted gain
        # times the step read without it.
        if len(tg) >= 4:
            mid = len(tg) // 2
            ia, ib = tg[mid - 1]['idx'], tg[mid]['idx']
            planted = sums.copy()
            planted[ib] = planted[ib] * PLANT_STEP
            thr = a.min_dn if tier == 'base' else a.min_dn_hl
            p0, p1 = pair(sums, clip, ia, ib, thr), pair(planted, clip, ia, ib, thr)
            if p0 and p1:
                res['series'][tier]['plant_step'] = {'gain': PLANT_STEP, 'at_step': mid - 1,
                                                     'read_without': p0['step'], 'read_with': p1['step'],
                                                     'recovered': p1['step'] / p0['step']}
    # base against highlight companion, same plane
    bh = []
    byplane = {}
    for g in gs:
        byplane.setdefault(g['plane'], {}).setdefault(g['tier'], []).append(g)
    for pl, t in sorted(byplane.items()):
        for k in t:
            if k != 'base' and 'base' in t:
                r = base_vs_highlight(sums, clip, t['base'][-1]['idx'], t[k][-1]['idx'], a.min_dn_hl)
                if r:
                    bh.append({'plane': pl, 'rung': k, **r})
    for k in {x['rung'] for x in bh}:
        med = np.median([x['ratio'] for x in bh if x['rung'] == k])
        for x in bh:
            if x['rung'] == k:
                x['rel'] = x['ratio'] / med
    res['base_vs_highlight'] = bh
    # summary
    summ = {}
    for tier in res['series']:
        ins = [g['inside'] for g in res['groups'] if g['tier'] == tier and g['inside'] and len(g['members']) == 4]
        st = res['series'][tier]['steps']
        summ[tier] = {
            'groups': sum(1 for g in res['groups'] if g['tier'] == tier),
            'groups_measured': len(ins),
            'inside_range': dist([x['range'] for x in ins]),
            'between_step': dist([s['step'] - 1 for s in st if 'step' in s]),
            'between_abrupt': dist([s['abrupt'] for s in st if s.get('abrupt') is not None]),
            'between_iqr_log_median': float(np.median([s['iqr_log'] for s in st if 'iqr_log' in s]))
            if any('iqr_log' in s for s in st) else None,
            'level_range': float(np.ptp(res['series'][tier]['level'])),
            'plant_step': res['series'][tier].get('plant_step'),
        }
    sh = [x for g in res['groups'] for x in g['shift'] if x]
    summ['shift_control'] = {'x2': dist([x['x2'] - 1 for x in sh]), 'y2': dist([x['y2'] - 1 for x in sh])}
    if bh:
        summ['base_vs_highlight_rel'] = {k: dist([x['rel'] - 1 for x in bh if x['rung'] == k])
                                         for k in sorted({x['rung'] for x in bh})}
    if 'plant' in res:
        summ['plant'] = dist([x / res['plant']['gain'] - 1 for x in res['plant']['measured']])
    res['summary'] = summ
    with open(a.out + '.json', 'w') as f:
        json.dump(res, f, indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
