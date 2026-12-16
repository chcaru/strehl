"""Lane relief (round 1's final.py, used again in round 2): how long after a look edit the Develop view's detail is final, Relief off and on. A headless desktop
(scratch LOCALAPPDATA, catalog, output, dead-end capture settings) on a run copy; set_view zooms in, then each
step sets exposure through the agent and polls the snapshot's display stats every 50 ms until the view is
settled with nothing pending at the new revision.

usage: python -I final.py EXE RUN_DIR WORK steps
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rdesk  # noqa: E402

exe, run, work, steps = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
s = rdesk.Session(exe, work, 'harl', run)
out = {'exe': rdesk.sha(exe), 'steps': []}
try:
    code, reply = s.call({'operation': 'set_view', 'center': [0.72, 0.47], 'zoom': 4})
    out['set_view'] = code
    time.sleep(8)
    snap = s.snapshot()
    out['relief'] = snap.get('relief')
    out['display_before'] = snap.get('display')
    for i in range(steps):
        adj = dict(snap['development']['global'])
        adj['exposure'] = round(0.1 * (i + 1), 2)
        t0 = time.perf_counter()
        code, reply = s.call({'operation': 'set_adjustments', 'adjustments': adj})
        t_call = time.perf_counter() - t0
        seen = []
        while time.perf_counter() - t0 < 30:
            d = s.snapshot().get('display') or {}
            seen.append((round(time.perf_counter() - t0, 3), d.get('pending'), d.get('settled'),
                         (d.get('published') or {}).get('revision'), d.get('last_development_ms')))
            if d.get('settled') and not d.get('pending') and len(seen) > 2:
                break
            time.sleep(0.05)
        out['steps'].append({'exposure': adj['exposure'], 'call_s': round(t_call, 3),
                             'final_after_s': seen[-1][0], 'last': seen[-1], 'polls': len(seen),
                             'first': seen[:3]})
        print(json.dumps(out['steps'][-1]), flush=True)
finally:
    out['close'] = s.close()
(work / 'final.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
print(out['close'])
