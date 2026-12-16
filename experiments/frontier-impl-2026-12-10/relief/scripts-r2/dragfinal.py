"""Lane relief: from a check-smoothness trace of the drag script, the drag's end, the texture uploads after it
(new pictures reaching the screen), the time from the drag's end to the last upload (the picture final), the
longest frame interval (whether the UI thread blocked) and the exposure the drag left.

  python dragfinal.py RUN_DIR...
"""
import json
import sys
from pathlib import Path

for d in map(Path, sys.argv[1:]):
    t = json.loads((d / 'trace.json').read_text())
    r = json.loads((d / 'result.json').read_text())
    ph = {p['name']: p for p in t['phases']}
    start = t['started_ms']
    drag_end = start + ph['drag']['end_ms']
    recs = t['records']
    ups = [x['begin_ms'] for x in recs if x.get('textures') and x['begin_ms'] >= drag_end]
    begins = sorted(x['begin_ms'] for x in recs if x['begin_ms'] >= start + ph['drag']['start_ms'])
    gaps = [b - a for a, b in zip(begins, begins[1:])]
    out = {'run': d.name, 'uploads_after_drag': len(ups),
           'final_after_drag_end_ms': round(max(ups) - drag_end, 1) if ups else 0.0,
           'longest_frame_gap_from_drag_start_ms': round(max(gaps), 1) if gaps else None,
           'phases': {p['name']: {'frame_time': p['frame_time'], 'latency': p['latency'], 'interval': p.get('interval')}
                      for p in r['summary']['phases']}}
    print(json.dumps(out))
