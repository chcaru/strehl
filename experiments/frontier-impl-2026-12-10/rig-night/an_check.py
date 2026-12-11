"""Control for the plain measure before tonight's frames: today's series C (3.2 s, kept read only in
C:/strehl-scratch/impl/rig/caps), long arm, phase 1 (furnace running) against phase 0 (held, idle). The c8b
review read 0.89 +- 0.02 (3.2 s) and 0.88 +- 0.03 (0.4 s) there; phase 3's last three against phase 0 read
about 1.00. Also a planted blur: phase 0's own frames blurred by a 3-tap [1/4, 1/2, 1/4] kernel along x on the
CFA (a known loss) must read well under 1, and an unblurred re-read must read 1.000.

    python an_check.py [workers]
"""
import concurrent.futures as cf
import json
import sys

import numpy as np

import an

caps = json.loads(an.CAPS.read_text())['captures']
c = [r for r in caps if r.get('tag') == 'C-hold']


def main(workers):
    res = {}
    for arm in ('long', 'short'):
        rs = sorted([r for r in c if r['arm'] == arm], key=lambda r: r['began_unix'])
        with cf.ProcessPoolExecutor(workers) as ex:
            G = list(ex.map(an.group_powers, [r['folder'] for r in rs]))
        P = np.array([g['p'] for g in G])
        L = np.array([g['level'] for g in G])
        Cl = np.array([g['clip'] for g in G]).any(axis=0)
        ph = np.array([r['phase_index'] for r in rs])
        ref = np.where(ph == 0)[0]
        ok = (~Cl) & (L.min(axis=0) > 200)
        rb = P[ref, 1, :].mean(axis=0)
        tiles = ok & (rb >= np.percentile(rb[ok], 50))
        per = P[:, :, tiles].sum(axis=2)
        per = per / per[ref].mean(axis=0)
        out = {}
        for p in range(4):
            idx = np.where(ph == p)[0]
            out[p] = (float(per[idx, 1].mean()), float(per[idx, 1].std(ddof=1) / np.sqrt(len(idx))))
        last3 = np.where(ph == 3)[0][-3:]
        out['3-last3'] = (float(per[last3, 1].mean()), float(per[last3, 1].std(ddof=1) / np.sqrt(3)))
        res[arm] = {'tiles': int(tiles.sum()), 'b2_by_phase': out, 'per_group_b2': [round(float(x), 3) for x in per[:, 1]]}
        print(arm, json.dumps(res[arm]), flush=True)
        if arm == 'long':
            import os
            os.environ['AN_PLANT_BLUR'] = '0.025'
            with cf.ProcessPoolExecutor(workers) as ex:
                Gp = list(ex.map(an.group_powers, [rs[i]['folder'] for i in ref]))
            del os.environ['AN_PLANT_BLUR']
            Pp = np.array([g['p'] for g in Gp])[:, :, tiles].sum(axis=2)
            Pr = np.array([G[i]['p'] for i in ref])[:, :, tiles].sum(axis=2)
            res['plant_long_phase0'] = {'b1': float((Pp[:, 0] / Pr[:, 0]).mean()), 'b2': float((Pp[:, 1] / Pr[:, 1]).mean())}
            print('plant', res['plant_long_phase0'], flush=True)
    print(json.dumps(res))


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
