"""Lane rig-night3: block in the foreground until rig work ends or a time limit passes; feed the dead-man's heartbeat.

    python wait.py search|calibrate SECONDS   until tools.calibration.pass.stage leaves its running stages
    python wait.py host SECONDS               until the host is not busy and not capturing (a stack)
    python wait.py proc PID SECONDS           until the process PID has exited (a detached driver), host line printed

Prints one summary line at the end (and nothing per poll). SECONDS should stay under 570.
"""
import json
import subprocess
import sys
import time

import desk
import nl
from nl import rigx

RUNNING = ('search', 'sweep', 'survey', 'measure', 'probe', 'light', 'lamp', 'stillness', 'aperture', 'calibrat', 'start')


def host_line():
    s = rigx.state()
    holds = [(a.get('name'), a.get('state')) for a in ((s.get('holds') or {}).get('active') or [])]
    return s, '%s phase=%s busy=%s pos=%s holds=%s msg=%s' % (
        time.strftime('%H:%M:%S'), s['phase'], s['busy'], s.get('position'), holds,
        (s.get('message') or '')[:200].encode('ascii', 'replace').decode())


def alive(pid):
    r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True)
    return str(pid) in r.stdout


mode = sys.argv[1]
if mode == 'proc':
    pid, limit = int(sys.argv[2]), float(sys.argv[3])
else:
    pid, limit = None, float(sys.argv[2])
t0 = time.time()
done = False
while time.time() - t0 < limit:
    nl.beat('wait ' + mode)
    if mode in ('search', 'calibrate'):
        c = desk.capture(desk.snapshot())
        stage = desk.get(c, 'tools.calibration.pass.stage')
        err = desk.get(c, 'tools.calibration.pass.error')
        if err or not isinstance(stage, str) or stage in ('failed', 'done', 'complete', 'completed', 'finished', 'ready', 'idle', 'cancelled', 'stopped'):
            done = True
            break
    elif mode == 'host':
        s = rigx.state()
        if not s['busy'] and s['phase'] != 'capturing':
            done = True
            break
    elif mode == 'proc':
        if not alive(pid):
            done = True
            break
    time.sleep(6)
s, line = host_line()
extra = ''
if mode in ('search', 'calibrate'):
    c = desk.capture(desk.snapshot())
    extra = ' stage=%s error=%s' % (json.dumps(desk.get(c, 'tools.calibration.pass.stage')),
                                     json.dumps(desk.get(c, 'tools.calibration.pass.error'))[:300])
print('%s after %.0f s: %s%s' % ('DONE' if done else 'STILL RUNNING', time.time() - t0, line, extra), flush=True)
