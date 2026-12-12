"""Lane restore-bright, round 2: the pair's measures (pair/scripts/masters.py, same tiles, same rings) under the mass
gate (STREHL_RESTORE_REPLAN=on, MIN_MASS 12.0).

  python measure_rb2.py <out.json>

B7-rb and B2-rb are byte-identical to the shipped B7 and B2 (both refused), so A as shipped against B with the switch
is the pair lane's as-shipped reading; it is re-measured here as a check. The new reading: both arms under the rule
(A = B1-rb, B6-rb; B = B2-rb, B7-rb; capture level against B5-rb, B6-rb). Controls first, as the pair lane ran them.
"""
import json
import pathlib
import sys

import numpy as np

import masters as ms


def main(out):
    sel = json.loads((ms.TIL / 'tiles.json').read_text())
    tiles = sel['tiles']
    cls = {k: np.array([t[k] for t in tiles]) for k in ('dark', 'smooth', 'lit_texture', 'in_span')}
    res = dict(meta=sel['meta'], rings=ms.RINGS)
    print('rings', ms.RINGS, '; classes', {k: int(v.sum()) for k, v in cls.items()})
    print('== controls first')
    ms.plants(res, cls)
    print('null_B6_vs_B5_with_B1')
    ms.arm_compare('null_B6_vs_B5_with_B1', ('B5', 'B1'), ('B6', 'B1'), cls, res)
    print('null under the rule: B6-rb vs B5-rb with B1-rb')
    ms.arm_compare('null_rb', ('B5-rb', 'B1-rb'), ('B6-rb', 'B1-rb'), cls, res)
    print('== A as shipped, B with the switch (B = shipped bytes)')
    ms.arm_compare('A_shipped_B_rb', ('B1', 'B6'), ('B2-rb', 'B7-rb'), cls, res)
    print('== both arms under the rule')
    ms.arm_compare('both_rb', ('B1-rb', 'B6-rb'), ('B2-rb', 'B7-rb'), cls, res)
    print('capture level, shipped reference (B5, B6):')
    ms.capture_level(res, cls, ['B7-rb', 'B2-rb'])
    print('capture level, reference under the rule (B5-rb, B6-rb):')
    ms.capture_level(res, cls, ['B1-rb', 'B7-rb', 'B2-rb'], ref=('B5-rb', 'B6-rb'))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
