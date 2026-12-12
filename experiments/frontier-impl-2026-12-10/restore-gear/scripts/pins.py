"""Lane restore-gear, round 2, items 3 and 5: leave-one-out gear values.

  python pins.py > results/round2/pins.txt     (also writes results/round2/pins.json)

For each stack of the f/8 family near focus 56 360 (today's arm, every usable tile, the engine's functions through
`restore-gear-probe own`), the gear's value made WITHOUT that stack: the inverse-variance weighted mean of the other
stacks' green cutoff (joint fit) and blend transfer at 0.2 cycles/px per channel. Each stack's variance is item 1's
null at its tile count (the product stack's thinning, 8 tiles, scaled as 1/n): cutoff relative SD 0.033, blend 0.089
at 8 tiles. Then how far that value lands from the held-out stack's own fit, in units of the held-out fit's own null
SD. The close family near 59 800 the same way.
"""
import json
import pathlib
import subprocess

import numpy as np

TOOL = 'C:/strehl-scratch/impl/restore-gear/bin/v1/restore-gear-probe.exe'
PR = pathlib.Path('C:/strehl-scratch/impl/restore-gear/probes')
RES = pathlib.Path(__file__).resolve().parents[1] / 'results' / 'round2'
F1 = ['prod', 'b1', 'b5', 'b6', 'b3', 'b4', 'b2', 'b7', 'g']
F2 = ['held', 'furn', 'dn1', 'dn2', 'dn3', 'dn4']
s8 = json.loads((RES / 'thin-summary-item1.json').read_text())['prod-A']['sizes']['8']
REL_CUT = s8['cutoff_g']['rel_sd_iid']
REL_BLEND = s8['blend_g02']['rel_sd_iid']


def own(name):
    p = PR / (name + '-A.json')
    if not p.exists():
        return None
    r = json.loads(subprocess.run([TOOL, 'own', str(p)], capture_output=True, text=True, check=True)
                   .stdout.splitlines()[0])
    return r if r['tiles'] >= 1 and r['source'] == 'joint' else None


def wmean(vals, sds):
    w = 1 / np.asarray(sds) ** 2
    return float((w * np.asarray(vals)).sum() / w.sum()), float(np.sqrt(1 / w.sum()))


def main():
    out = {}
    for fam_name, fam in (('F1', F1), ('F2', F2)):
        rows = {n: own(n) for n in fam}
        rows = {n: r for n, r in rows.items() if r is not None}
        print('==', fam_name, 'stacks with a joint fit:', ', '.join('%s (%d tiles)' % (n, r['tiles']) for n, r in rows.items()))
        print('%-6s %5s %7s %7s | %-24s %-30s %8s' % ('held', 'tiles', 'own G', 'blendG', 'gear G cutoff (sd)',
                                                        'gear blend R/G/B at 0.2', 'z cutoff'))
        for n, r in rows.items():
            others = [m for m in rows if m != n]
            if not others:
                continue
            cut, cut_sd = wmean([rows[m]['joint_g'] for m in others],
                                [REL_CUT * rows[m]['joint_g'] * np.sqrt(8 / rows[m]['tiles']) for m in others])
            blend = []
            for key in ('blend_r02', None, 'blend_b02'):
                vals = [rows[m][key] if key else rows[m]['blend_g'][0] for m in others]
                blend.append(wmean(vals, [REL_BLEND * v * np.sqrt(8 / rows[m]['tiles'])
                                          for v, m in zip(vals, others)])[0])
            own_sd = REL_CUT * r['joint_g'] * np.sqrt(8 / r['tiles'])
            z = (cut - r['joint_g']) / np.hypot(own_sd, cut_sd)
            out['%s:%s' % (fam_name, n)] = dict(tiles=r['tiles'], own_cutoff=r['joint_g'], own_blend_g=r['blend_g'][0],
                                                gear_cutoff=cut, gear_cutoff_sd=cut_sd, gear_blend=blend,
                                                z=z, rel_diff=(cut - r['joint_g']) / r['joint_g'], others=others)
            print('%-6s %5d %7.3f %7.3f | %.3f (%.3f) %+6.1f %% | %.3f/%.3f/%.3f %21s %+8.1f' % (
                n, r['tiles'], r['joint_g'], r['blend_g'][0], cut, cut_sd, 100 * (cut - r['joint_g']) / r['joint_g'],
                blend[0], blend[1], blend[2], '', z))
    (RES / 'pins.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
