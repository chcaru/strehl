"""Review of lane relief, point 8 (indicative only, not a timing cell): with the view at 100 %, how long after a
look edit the view's detail is published again, Relief off and on; and the control round trip (a snapshot, which
the desktop's update loop answers) while the field builds, as a coarse sign of a blocked UI thread.

  python -I interact.py <tag> <work> <relief: 0 or 1.0>
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

tag, work, relief = sys.argv[1], Path(sys.argv[2]).resolve(), float(sys.argv[3])
work.mkdir(parents=True)
run = desk.make_run(tag, work / 'run')
if relief > 0:
    (run / 'result.strehl-relief.json').write_text(json.dumps({'format': 1, 'relief': relief}), encoding='utf-8')
s = desk.Session(desk.EXE['new'], work / 'desk', tag, run)
out = {'relief': s.snapshot().get('relief'), 'edits': []}
code, reply = s.call({'operation': 'set_view', 'center': [0.6, 0.45], 'zoom': 8.0})
out['set_view'] = [code, json.dumps(reply)[:200]]


def published():
    t = time.perf_counter()
    snap = s.snapshot()
    rt = time.perf_counter() - t
    return snap.get('display', {}).get('published'), snap.get('display', {}), rt


deadline = time.monotonic() + 120
while published()[0] is None and time.monotonic() < deadline:
    time.sleep(0.2)
out['first_published'] = published()[0]
for i in range(5):
    p0 = published()[0]
    recipe = s.snapshot()['development']
    recipe['global']['exposure'] = round(recipe['global']['exposure'] + 0.02, 3)
    t0 = time.perf_counter()
    s.call({'operation': 'set_develop', 'recipe': recipe})
    t_call = time.perf_counter() - t0
    rts = []
    while True:
        p, disp, rt = published()
        rts.append(round(rt, 3))
        if p is not None and p != p0 and p.get('revision') != (p0 or {}).get('revision'):
            break
        if time.perf_counter() - t0 > 60:
            p = 'timeout'
            break
    out['edits'].append({'call_s': round(t_call, 3), 'published_after_s': round(time.perf_counter() - t0, 2),
                         'snapshot_round_trips_s': rts, 'jobs': disp.get('jobs'), 'cancelled': disp.get('cancelled'),
                         'failed_tiles': disp.get('failed_tiles')})
    print(json.dumps(out['edits'][-1]), flush=True)
    time.sleep(1.0)
import psutil  # noqa: E402
mi = psutil.Process(s.pid).memory_info()
out['desktop_peak_working_set_gb'] = round(mi.peak_wset / 2**30, 2)
out['desktop_peak_private_gb'] = round(mi.peak_pagefile / 2**30, 2)
out['desktop_private_now_gb'] = round(mi.private / 2**30, 2)
out['close'] = s.close()
(work / 'report.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
print(json.dumps(out)[:2000])
