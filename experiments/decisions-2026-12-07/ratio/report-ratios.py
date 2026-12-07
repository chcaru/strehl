"""Per-plane ratios from a highlight report (STREHL_HIGHLIGHT_REPORT), last line per plane.

  python report_ratios.py <highlight-report.jsonl>

Prints the logged ratio's range, the ladder scale, ratio / scale (the base over the companion's own
exposure), the cumulative base-to-shortest-rung ratio and the predicted scale
k_top * (16383 - black) / (65535 - black) at black 512 (fuse_ladder's `need`).
Works on reports written before (`ratio` = stored) and after (`ratio_stored`) the fix.
"""
import json
import sys

import numpy as np

rows = {}
for line in open(sys.argv[1], encoding='utf-8'):
    d = json.loads(line)
    if 'ratio' in d:
        rows[d['plane']] = d
stored = np.array([d.get('ratio_stored', d['ratio']) for d in rows.values()])
scale = np.array([(d['ladder'] or {}).get('scale', 1.0) for d in rows.values()])
rung = [np.prod((d['ladder'] or {}).get('ratios') or [1.0]) for d in rows.values()]
own = stored / scale
pred = np.array(rung) * (16383 - 512) / (65535 - 512)
print(f'planes {len(rows)}')
print(f'stored ratio (the log line before the fix) {stored.min():.3f}-{stored.max():.3f}')
print(f'ladder scale {scale.min():.4f}-{scale.max():.4f}; predicted from the rungs {pred.min():.4f}-{pred.max():.4f}; '
      f'largest |scale - predicted| {np.abs(np.maximum(pred, 1) - scale).max():.2e}')
print(f'stored / scale (base over the companion) {own.min():.3f}-{own.max():.3f}, median {np.median(own):.3f}')
print(f'rung ratios {min(rung):.3f}-{max(rung):.3f}')
short = own * np.array(rung)
print(f'base to the shortest rung {short.min():.3f}-{short.max():.3f}, median {np.median(short):.3f}')
if any('ratio_stored' in d for d in rows.values()):
    logged = np.array([d['ratio'] for d in rows.values()])
    print(f'report ratio (after the fix) {logged.min():.3f}-{logged.max():.3f}; '
          f'largest |ratio - stored/scale| {np.abs(logged - own).max():.2e}')
