"""Tonight's idle arm against the 2026-12-07 idle and capturing arms: the walk laws and when each falls
under the warm-up rule's 0.2 px/min.

  python idle-compare.py <tonight warm-analyse json> <2026-12-07 rig-results.json> <out.json>

For a law ty = a + b exp(-t / tau) the walk rate is |b| / tau exp(-t / tau); it falls under r at
t = tau ln(|b| / (r tau)) (0 if already under at t = 0). Also the time to 95 % of the walk.
The rate on the walk across and the vector rate are given where both laws exist.
"""
import json
import math
import sys

import numpy as np

R = 0.2


def under(law, r=R):
    b, tau = abs(law['b']), law['tau_min']
    if b / tau <= r:
        return 0.0
    return tau * math.log(b / (r * tau))


def vec_under(ly, lx, r=R, tmax=60.0):
    t = np.linspace(0, tmax, 6001)
    vy = abs(ly['b']) / ly['tau_min'] * np.exp(-t / ly['tau_min'])
    vx = abs(lx['b']) / lx['tau_min'] * np.exp(-t / lx['tau_min']) if lx else 0 * t
    v = np.hypot(vy, vx)
    i = np.nonzero(v <= r)[0]
    return float(t[i[0]]) if len(i) else None


def main():
    tonight = json.load(open(sys.argv[1]))
    old = json.load(open(sys.argv[2]))['sections']['walk_laws']['data']
    rows = {}
    laws_t = tonight.get('laws') or {}
    arms = {'idle 2026-12-07 (butterfly, life size)': old['idle'], 'capturing 2026-12-07': old['capturing'],
            'idle 2026-12-09 (PLA + razor, closest focus)': {'walk_down_px': (laws_t.get('ty') or {}).get('exp'),
                                                            'walk_across_px': (laws_t.get('tx') or {}).get('exp'),
                                                            'scale_ppm': (laws_t.get('scale_ppm') or {}).get('exp')}}
    for name, a in arms.items():
        ly, lx = a.get('walk_down_px'), a.get('walk_across_px')
        if not ly or 'b' not in ly:
            rows[name] = {'missing': True}
            continue
        rows[name] = {'walk_down_law': {k: ly[k] for k in ('a', 'b', 'tau_min') if k in ly},
                      'down_under_0.2_px_min': round(under(ly), 2),
                      'down_95pct_min': round(ly['tau_min'] * math.log(20), 2),
                      'vector_under_0.2_px_min': vec_under(ly, lx if lx and 'b' in lx else None)}
    json.dump(rows, open(sys.argv[3], 'w'), indent=1)
    print(json.dumps(rows, indent=1))


if __name__ == '__main__':
    main()
