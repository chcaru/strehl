"""qf-lampsteps, the evenly lit arm: one light gain per group, from the block sums measure.py stored.

    python -I gains.py <data.npz> <out gains.json> [--unity]

Per tier (base, and each highlight rung by its shutter), groups in capture order. Three estimates of each group's
light level against the tier's first group:
  chain   the product of the plane-to-plane steps of analyse.py (median over blocks of the log ratio of the
          member-mean sums, blocks with no near-clip photosite in either group and at least MIN_DN per site);
  sums    the same chain with the step read as a ratio of the summed qualifying blocks, not a median;
  direct  each group against the tier's last group in one step (no chain; blind to accumulation, but the scene
          has moved through focus over the distance between them).
The gain applied is per CFA site: the chain run on each site's sums alone (the light's colour moves with its
level), g = min over the tier's groups of the site's level / the group's level, so every gain is at most 1 (no
frame is scaled up and no highlight clipped by it). The group's members share its gain; a step inside a group is left to the engine, which
measures and divides it out today. --unity writes every gain as exactly 1 (the identity arm).

Fooled by: a change of the lit area's flux that is not light (the subject moving through focus moves flux across
block edges; breathing moves the subject across blocks). The three estimates disagree where that matters.
"""
import json
import sys

import numpy as np

SAMPLES = 64 * 64  # photosites per site in a 128 x 128 block
MIN_DN = {'base': 300.0}
MIN_DN_HL = 100.0


def main():
    z = np.load(sys.argv[1])
    meta = json.loads(str(z['meta']))
    rows, sums, clip = meta['rows'], z['sums'].astype(np.float64), z['clip']
    groups = {}
    for i, r in enumerate(rows):
        groups.setdefault(r['group'], []).append(i)
    gl = []
    for gid, idx in groups.items():
        r0 = rows[idx[0]]
        tier = 'base' if r0['tier'] == 'base' else '%s@%s' % (r0['tier'], r0['shutter'])
        gl.append({'group': gid, 'idx': idx, 'plane': r0['plane'], 'tier': tier,
                   't': min(rows[i]['unix_ms'] or 0 for i in idx)})
    gl.sort(key=lambda g: (g['t'], g['group']))
    out = {'source': sys.argv[1], 'unity': '--unity' in sys.argv, 'tiers': {}, 'frames': {}}
    for tier in sorted({g['tier'] for g in gl}):
        tg = [g for g in gl if g['tier'] == tier]
        thr = MIN_DN.get(tier, MIN_DN_HL) * SAMPLES

        def ok_of(a, b):
            ma, mb = sums[a['idx']].mean(0), sums[b['idx']].mean(0)
            ok = np.all(clip[a['idx'] + b['idx']] == 0, axis=0)[..., None] & (ma >= thr) & (mb >= thr)
            return ma, mb, ok

        med, rat, n = [0.0], [0.0], []
        for a, b in zip(tg, tg[1:]):
            ma, mb, ok = ok_of(a, b)
            n.append(int(ok.sum()))
            med.append(med[-1] + float(np.median(np.log(mb[ok] / ma[ok]))))
            rat.append(rat[-1] + float(np.log(mb[ok].sum() / ma[ok].sum())))
        last = tg[-1]
        direct = []
        for a in tg:
            ma, mb, ok = ok_of(a, last)
            direct.append(float(np.median(np.log(ma[ok] / mb[ok]))) if ok.sum() >= 8 else float('nan'))
        lv = np.exp(np.array(med))
        ls = np.exp(np.array(rat))
        ld = np.exp(np.array(direct))
        ld = ld / ld[0]
        # Per CFA site (site = 2 * (y % 2) + x % 2 of the active area): the same chain on each site's sums
        # alone, the light's colour changing with its level. A step with under 8 qualifying blocks for a site
        # takes the joint step.
        site = np.zeros((len(tg), 4))
        fallback = 0
        for k, (a, b) in enumerate(zip(tg, tg[1:]), start=1):
            ma, mb, ok = ok_of(a, b)
            for c in range(4):
                o = ok[..., c]
                if o.sum() >= 8:
                    site[k, c] = site[k - 1, c] + float(np.median(np.log(mb[..., c][o] / ma[..., c][o])))
                else:
                    site[k, c] = site[k - 1, c] + (med[k] - med[k - 1])
                    fallback += 1
        lsite = np.exp(site)
        g = lsite.min(axis=0, keepdims=True) / lsite  # groups x sites, every gain at most 1
        if out['unity']:
            g = np.ones_like(g)
        out['tiers'][tier] = {
            'planes': [x['plane'] for x in tg], 'groups': [x['group'] for x in tg],
            'level_chain': lv.tolist(), 'level_sums': ls.tolist(), 'level_direct': ld.tolist(),
            'blocks_per_step_min': min(n) if n else None, 'level_site': lsite.tolist(), 'gain': g.tolist(),
            'site_fallback_steps': fallback,
            'chain_vs_sums_max_pct': float(100 * np.max(np.abs(ls / lv - 1))),
            'chain_vs_direct_max_pct': float(100 * np.nanmax(np.abs(ld / lv - 1))),
            'site_spread_max_pct': float(100 * np.max(lsite.max(1) / lsite.min(1) - 1)),
        }
        for x, gg in zip(tg, g):
            for i in x['idx']:
                out['frames'][rows[i]['name']] = {'gain': [float(v) for v in gg], 'plane': x['plane'],
                                                  'tier': tier}
        print('%-20s groups %3d  level range chain %.4f..%.4f  chain vs sums max %.2f %%  chain vs direct max '
              '%.2f %%  site spread max %.2f %% (fallback steps %d)  gain %.4f..%.4f'
              % (tier, len(tg), lv.min(), lv.max(), out['tiers'][tier]['chain_vs_sums_max_pct'],
                 out['tiers'][tier]['chain_vs_direct_max_pct'], out['tiers'][tier]['site_spread_max_pct'],
                 fallback, g.min(), g.max()))
    json.dump(out, open(sys.argv[2], 'w'), indent=1)


if __name__ == '__main__':
    main()
