"""Lane rig, night 9: the watchdog of the long hold (the root's go of 02:05). Every 10 s: D: free space and the last
indoor temperature in thermostat.jsonl. Under 12 GB free on D:, or under 19.0 C indoor: the capture is stopped
(`stop` to the host, once) and, for the temperature, any hold still held is released through the test desktop.
The indoor reading is printed every 15 min. Ends when the file STOP-WATCH exists in the scratch folder.

    python d9watch.py
"""
import json
import shutil
import time

import desk
import nl
from nl import rigx

STOP = nl.SCR / 'STOP-WATCH'


def out(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def indoor():
    rows = [json.loads(x) for x in nl.THERMO.read_text().splitlines() if x.strip()]
    rows = [r for r in rows if r.get('indoor_c') is not None]
    return (rows[-1]['indoor_c'], rows[-1]['local'], rows[-1].get('state'), rows[-1].get('target_c')) if rows else None


last_temp = 0.0
stopped = False
out(step='watch-start', d_free_gb=round(shutil.disk_usage('D:/').free / 1e9, 1), indoor=indoor())
while not STOP.exists():
    free = shutil.disk_usage('D:/').free / 1e9
    t = indoor()
    if time.time() - last_temp >= 900:
        out(step='indoor', indoor=t, d_free_gb=round(free, 1))
        last_temp = time.time()
    reason = None
    if free < 12.0:
        reason = 'D: free %.1f GB under 12' % free
    elif t and t[0] < 19.0:
        reason = 'indoor %.1f C under 19.0' % t[0]
    if reason and not stopped:
        s = rigx.state()
        out(step='stopping', reason=reason, phase=s['phase'], completed=s.get('completed'), total=s.get('total'))
        if s['phase'] in ('capturing', 'paused'):
            rigx.cmd('stop')
        stopped = True
        if 'indoor' in reason:
            time.sleep(20)
            rc, r, err = desk.op('capture_hold', button={'action': 'release_standing'})
            out(step='release-standing', exit=rc, reply=str(r)[:160])
    time.sleep(10)
out(step='watch-end')
