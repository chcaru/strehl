"""Lane restore-gear, round 2, item 3: is the cutoff (and the blend transfer) a property of the gear or of the stack?

  python family.py > results/round2/family.txt

Every probe of the stacks that share a gear: each stack's own measurement (the engine's functions on all its usable
tiles, `restore-gear-probe own`), beside its evidence (usable tiles, confident mass). The null is item 1's: the
spread of the same estimator over random subsets of a rich stack's tiles at the same tile count
(`thin-summary-item1.json`, product stack: f/8, this family's own gear and focus). Then per tile on the rich stacks:
the tile's own blend ratio sqrt(S_out / S_ref) in 0.10-0.20 cycles/px against its confident cells' focus spread
(10th to 90th percentile, frames) and share.
"""
import json
import pathlib
import subprocess

import numpy as np

TOOL = 'C:/strehl-scratch/impl/restore-gear/bin/v1/restore-gear-probe.exe'
PR = pathlib.Path('C:/strehl-scratch/impl/restore-gear/probes')
RES = pathlib.Path(__file__).resolve().parents[1] / 'results' / 'round2'

# (name, step in focus units, planes, exposure s) of the f/8 family near focus 56 360 and the close family near 59 800.
F1 = [('prod', 20, 52, 2.0), ('b1', 9, 32, 1.0), ('b5', 9, 32, 1.0), ('b6', 9, 32, 1.0), ('b3', 14, 21, 3.2),
      ('b4', 14, 21, 3.2), ('b2', 20, 15, 3.2), ('b7', 20, 15, 3.2), ('g', 20, 20, 1.0)]
F2 = [('held', 20, 20, 1.0), ('furn', 20, 20, 1.0), ('dn1', 4, 38, 1.0), ('dn2', 4, 38, 1.0), ('dn3', 4, 38, 1.0),
      ('dn4', 4, 37, 1.0)]


def own(name):
    p = PR / (name + '.json')
    if not p.exists():
        return None
    out = subprocess.run([TOOL, 'own', str(p)], capture_output=True, text=True, check=True).stdout.splitlines()
    r = json.loads(out[0])
    v = json.loads(p.read_text())
    r['source_json'] = v['source']
    r['planned'], r['hot'] = v['planned'], v['hot']
    return r


def null_sd(n, key='cutoff_g'):
    """Item 1's relative spread at n tiles on the product stack (independent-draw corrected), scaled as 1/sqrt(n)
    from the nearest measured size; None where n is under 1."""
    s = json.loads((RES / 'thin-summary-item1.json').read_text())['prod-A']['sizes']
    e = s['8'][key]['rel_sd_iid']
    return e * np.sqrt(8.0 / max(n, 1))


def tile_ratio(name):
    v = json.loads((PR / (name + '.json')).read_text())
    rows = []
    for t in v['tiles']:
        so = np.array(t['own'][1]['signal'])
        sr = np.array(t['reference'][1]['signal'])
        b = slice(10, 20)
        ok = (so[b] > 0) & (sr[b] > 0)
        r = float(np.sqrt(so[b][ok].mean() / sr[b][ok].mean())) if ok.any() else float('nan')
        f = t['focus_p10_p50_p90']
        rows.append((r, f[2] - f[0], t['share']))
    return np.array(rows)


def spearman(a, b):
    ra = np.argsort(np.argsort(a))
    rb = np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def main():
    for fam_name, fam in (('F1 f/8 near 56 360', F1), ('F2 f/8 near 59 800', F2)):
        print('==', fam_name)
        print('%-7s %-3s %5s %5s %6s %-6s %7s %7s %7s %6s %6s %5s %6s %8s' % (
            'stack', 'arm', 'tiles', 'hot', 'mass', 'source', 'joint', 'G own', 'null sd', 'blend', 'b0.3',
            'sigma', 'rise', 'gain0.3'))
        cuts = []
        for name, step, planes, expo in fam:
            for arm in ('A', 'C'):
                r = own('%s-%s' % (name, arm))
                if r is None:
                    continue
                n = r['tiles']
                sd = null_sd(n) * r['joint_g'] if n else float('nan')
                print('%-7s %-3s %5d %5d %6.2f %-6s %7.3f %7.3f %7.3f %6.3f %6.3f %5s %6s %8s' % (
                    name, arm, n, r['hot'], r['mass'], r['source'], r['joint_g'], r['own_fit'][1], sd,
                    r['blend_g'][0], r['blend_g'][1], '%.2f' % r['sigma'] if r['sigma'] else '-',
                    '%.2f' % r['rise'] if r['rise'] else '-',
                    '%.3f' % r['gain_g'][1] if r['gain_g'] else '-'))
                if arm == 'A' and n >= 1 and r['source'] == 'joint':
                    cuts.append((name, n, r['mass'], r['joint_g'], sd, r['blend_g'][0], step, planes, expo,
                                 r['source_json']))
        if cuts:
            c = np.array([x[3] for x in cuts])
            sd = np.array([x[4] for x in cuts])
            w = 1 / sd ** 2
            mean = float((w * c).sum() / w.sum())
            chi = float((((c - mean) / sd) ** 2).sum())
            print('today arm, joint fits: weighted mean %.3f; chi-square %.1f on %d degrees of freedom; '
                  'well-measured (>= 8 tiles): %s' % (mean, chi, len(c) - 1,
                                                      ', '.join('%s %.3f (%d)' % (x[0], x[3], x[1])
                                                                for x in cuts if x[1] >= 8)))
            for x in cuts:
                print('   %-5s focus %s f/%s step %s planes %s exposure %s: cutoff %.3f, (c - mean)/sd %.1f, blend %.3f' % (
                    x[0], x[9]['focus'], x[9]['f_number'], x[6], x[7], x[8], x[3], (x[3] - mean) / x[4], x[5]))
    print('== per tile: blend ratio in 0.10-0.20 cycles/px against focus spread and share (today arm)')
    for name in ('prod-A', 'bf-A', 'ld-A', 'sc-A', 'g-A', 'dn2-A'):
        if not (PR / (name + '.json')).exists():
            continue
        t = tile_ratio(name)
        ok = np.isfinite(t).all(1)
        t = t[ok]
        print('%-7s n %3d ratio median %.3f [10-90 %% %.3f-%.3f]; spread median %.1f frames; '
              'Spearman ratio~spread %.2f, ratio~share %.2f' % (
                  name, len(t), np.median(t[:, 0]), np.percentile(t[:, 0], 10), np.percentile(t[:, 0], 90),
                  np.median(t[:, 1]), spearman(t[:, 0], t[:, 1]), spearman(t[:, 0], t[:, 2])))


if __name__ == '__main__':
    main()
