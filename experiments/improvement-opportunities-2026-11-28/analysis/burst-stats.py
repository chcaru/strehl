"""Summarise a stillness burst from the product's own group checker.

  strehl-cli pixel-shift <run folder> --all-groups --json <label>.json
  python burst-stats.py <label>.json [<label2>.json ...]

Per burst: groups whose members slipped a whole photosite; groups that fail the gate the
capture retakes on and the render demotes on (`gate.retake`: after residual compensation,
local disagreement above 0.51 px, or a slip); and the members' measured sub-photosite
residuals against member 1 (`residual_px`, after the whole-photosite offsets). The
report's `verdict` field is the stricter judgement without compensation; today's render of
the full stack demoted on the gate's wording, so the gate is what counts here.
"""
import json
import sys

import numpy as np

for path in sys.argv[1:]:
    d = json.load(open(path))
    g = d['groups']
    slipped = [x for x in g if 'parities' in x['verdict']]
    passed = [x for x in g if x['verdict'].startswith('pass')]
    retake = [x for x in g if x['gate'].get('retake')]
    res = []
    for x in g:
        r = np.array(x.get('residual_px') or [], dtype=float)
        if r.size and 'parities' not in x['verdict']:
            res.append(r[1:] if len(r) == 4 else r)
    res = np.array(res)  # groups x 3 members x (dx, dy)
    mag = np.hypot(res[..., 0], res[..., 1]) if res.size else np.array([])
    local = [x['gate'].get('local_px') for x in g if x['gate'].get('local_px') is not None]
    out = {'burst': path, 'groups': len(g), 'slipped_whole_photosite': len(slipped),
           'fail_the_gate': len(retake), 'pass_the_gate': len(g) - len(retake),
           'pass_without_compensation': len(passed),
           'member_residual_px': {'rms_x': float(np.sqrt(np.mean(res[..., 0] ** 2))) if res.size else None,
                                  'rms_y': float(np.sqrt(np.mean(res[..., 1] ** 2))) if res.size else None,
                                  'median': float(np.median(mag)) if mag.size else None,
                                  'p90': float(np.percentile(mag, 90)) if mag.size else None,
                                  'max': float(mag.max()) if mag.size else None},
           'gate_local_px': {'median': float(np.median(local)) if local else None, 'max': float(max(local)) if local else None,
                             'tolerance': g[0]['gate'].get('local_tolerance_px')},
           'witness_gain_dn_per_e': (d.get('witness_ptc') or {}).get('gain') if isinstance(d.get('witness_ptc'), dict) else d.get('witness_ptc')}
    print(json.dumps(out, indent=1))
