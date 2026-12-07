# python fit-placement.py <out.json> <witness-*.json ...>
"""Fit the global similarity left between the engine's warp sidecar and the master (warpmap.py `glob`)
from witness.py's measured offsets at several crops (run without a correction): per axis,
offset = c + s (crop centre - master centre). Prints the per-crop residual; a crop whose offset
check failed (|check| > 2 px) is left out."""
import json, sys
import numpy as np
rows = []
for p in sys.argv[2:]:
    r = json.load(open(p))
    x, y, S, _ = r['crop_xywh']
    ok = max(abs(v) for v in r['offset_check_after_move_px']) <= 2
    rows.append((r['name'], y + S / 2, x + S / 2, *r['offset_px'], ok))
CY, CX = 3168, 4752
good = [r for r in rows if r[5]]
A = lambda v, c: np.c_[np.ones(len(v)), np.array(v) - c]
sy, *_ = np.linalg.lstsq(A([r[1] for r in good], CY), [r[3] for r in good], rcond=None)
sx, *_ = np.linalg.lstsq(A([r[2] for r in good], CX), [r[4] for r in good], rcond=None)
for r in rows:
    py = sy[0] + sy[1] * (r[1] - CY)
    px = sx[0] + sx[1] * (r[2] - CX)
    print(r[0], 'used' if r[5] else 'LEFT OUT', 'offset', r[3:5], 'residual', round(r[3] - py, 2), round(r[4] - px, 2))
glob = [float(sy[0]), float(sy[1]), float(sx[0]), float(sx[1])]
print('glob cy0,sy,cx0,sx', ','.join(f'{v:.6g}' for v in glob))
json.dump({'glob': glob, 'crops': rows}, open(sys.argv[1], 'w'), indent=1)
