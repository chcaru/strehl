"""Lane restore-bright: the pair's measures (pair/scripts/masters.py, same tiles, same rings), with the 3.2 s arm
rendered under STREHL_RESTORE_REPLAN=on (tags B7-rb, B2-rb).

  python measure_rb.py <out.json>

Order: the operator plants and the render null first (as the pair ran them), then the pair as shipped (reproduction),
then the pair with the switch on. Tiles: pair/results/tiles.json, copied unchanged.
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
    cls['in_span_lit'] = cls['in_span'] & cls['lit_texture']
    res = dict(meta=sel['meta'], rings=ms.RINGS)
    print('rings', ms.RINGS, '; classes', {k: int(v.sum()) for k, v in cls.items()})
    print('== controls first')
    ms.plants(res, cls)
    print('null_B6_vs_B5_with_B1: B=(B6, B1) over A=(B5, B1)')
    ms.arm_compare('null_B6_vs_B5_with_B1', ('B5', 'B1'), ('B6', 'B1'), cls, res)
    print('null_session_gap: B=(B1, B6) over A=(B5, B6)')
    ms.arm_compare('null_session_gap', ('B5', 'B6'), ('B1', 'B6'), cls, res)
    print('== the pair as shipped (reproduction)')
    print('pair_default_cross_session_A_B1B6')
    ms.arm_compare('pair_default_cross_session_A_B1B6', ('B1', 'B6'), ('B2', 'B7'), cls, res)
    if len(sys.argv) > 2 and sys.argv[2] == 'controls':
        print('capture level, against (B5, B6):')
        ms.capture_level(res, cls, ['B5', 'B6', 'B1', 'B7', 'B2'])
        pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')
        return
    print('== the pair, 3.2 s arm with STREHL_RESTORE_REPLAN=on')
    print('pair_rb_cross_session_A_B1B6')
    ms.arm_compare('pair_rb_cross_session_A_B1B6', ('B1', 'B6'), ('B2-rb', 'B7-rb'), cls, res)
    print('pair_rb_cross_session_A_B1B5')
    ms.arm_compare('pair_rb_cross_session_A_B1B5', ('B1', 'B5'), ('B2-rb', 'B7-rb'), cls, res)
    print('the 3.2 s arm, on against as shipped: B=(B2-rb, B7-rb) over A=(B2, B7)')
    ms.arm_compare('rb_over_shipped_32', ('B2', 'B7'), ('B2-rb', 'B7-rb'), cls, res)
    print('capture level, against (B5, B6):')
    ms.capture_level(res, cls, ['B5', 'B6', 'B1', 'B7', 'B2', 'B7-rb', 'B2-rb'])
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
