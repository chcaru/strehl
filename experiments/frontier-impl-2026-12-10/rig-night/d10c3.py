"""Lane rig, day 10, block C3: the plan's size figures for three plans, read from the running test desktop (strip,
footer, `stored_raws`) and from an offscreen screenshot of a capture window (the Depth table's DISK column), each plan
set on the host first (d8arm.plan). No hold is taken; no capture runs.

    python d10c3.py ROUND ARM...
"""
import json
import os
import subprocess
import sys
import time

import d8arm
import desk
import nl

nl.night.night_start()
hb = nl.Heart()
rnd = sys.argv[1]
shotdir = 'C:/strehl-scratch/impl/rig-day10/shot'
for arm in sys.argv[2:]:
    nl.beat('c3 ' + arm)
    d8arm.plan(arm)
    time.sleep(6)
    c = desk.capture(desk.snapshot())
    pv = c.get('plan_view') or {}
    print(json.dumps({'round': rnd, 'arm': arm, 'at': time.strftime('%H:%M:%S'),
                      'strip': (pv.get('preflight') or {}).get('summary'), 'footer': (pv.get('footer') or {}).get('disk'),
                      'stored_raws': [(r.get('folder', '').split('\\')[-1], r.get('raws'), r.get('stored')) for r in c.get('stored_raws') or []]}),
          flush=True)
    png = '%s/c3-%s-%s.png' % (shotdir, rnd, arm)
    env = dict(os.environ, LOCALAPPDATA='C:\\strehl-scratch\\impl\\rig-day10\\shotlocal')
    r = subprocess.run([sys.executable, '../../../scripts/strehl-control.py', '--exe', os.environ['DESK_EXE'], 'screenshot',
                        '--capture', '--capture-settings', 'C:/strehl-scratch/impl/rig-day10/s/settings/capture.json',
                        '--png', png], capture_output=True, text=True, env=env)
    print(json.dumps({'shot': png, 'exit': r.returncode}), flush=True)
