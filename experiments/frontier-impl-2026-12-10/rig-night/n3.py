"""Lane rig-night3: small helpers for Part 2 (schedules, watching the host, the plugs).

    python n3.py schedule DELAY_S WATCH_S [camera_off]   schedule the stack DELAY_S from now (managed power,
                                                         camera kept on unless camera_off), watch job + plugs
    python n3.py watch WATCH_S                           watch the job, phase, holds and plugs every 5 s
"""
import json
import os
import sys
import time

import day2
import nl
from nl import rigx


def line(s):
    job = (s.get('schedule') or {}).get('job') or {}
    act = [(a.get('name'), a.get('state')) for a in ((s.get('holds') or {}).get('active') or [])]
    p = s.get('power') or {}
    return '%s job=%s/%s phase=%s busy=%s cam=%s light=%s holds=%s msg=%s' % (
        time.strftime('%H:%M:%S'), job.get('stage'), (job.get('message') or '')[:150], s['phase'], s['busy'],
        (p.get('camera') or {}).get('on'), (p.get('light') or {}).get('on'), act,
        (s.get('message') or '')[:150].encode('ascii', 'replace').decode())


def watch(seconds, until_stage=None):
    folders = set(os.listdir('D:/StrehlCaptures'))
    end = time.time() + seconds
    while time.time() < end:
        nl.beat('n3 watch')
        s = rigx.state()
        plugs = [day2.plug(r)['output'] for r in ('camera', 'light')]
        new = sorted(set(os.listdir('D:/StrehlCaptures')) - folders)
        print(line(s).encode('ascii', 'replace').decode(), 'plugs', plugs, 'new', new, flush=True)
        job = (s.get('schedule') or {}).get('job') or {}
        if until_stage and job.get('stage') in until_stage:
            return s
        time.sleep(5)
    return rigx.state()


def item4(close_at_plane, log_hold):
    """Start from my desktop, close it at plane CLOSE_AT_PLANE, follow the stack to its end."""
    import re
    import desk
    thermo = nl.ThermoLog(20)
    rc, r, err = desk.op('start_capture', subject='night3 rig test')
    print(time.strftime('%H:%M:%S'), 'start_capture', rc, json.dumps(r)[:300] if not isinstance(r, str) else r[-300:], flush=True)
    closed = None
    hold_lines = 0
    while True:
        nl.beat('n3 item4')
        s = rigx.state()
        m = re.search(r'Plane (\d+) of (\d+)', s.get('message') or '')
        r_off = (s.get('retakes') or {}).get('off')
        holds = [(a.get('name'), a.get('state'), a.get('desktop_lost')) for a in ((s.get('holds') or {}).get('active') or [])]
        print(line(s).encode('ascii', 'replace').decode(), 'off', r_off, 'holds', holds, flush=True)
        try:
            lines = open(log_hold, encoding='utf-8', errors='replace').read().splitlines()
            for ln in lines[hold_lines:]:
                print('  HOLDLOG', ln[:200], flush=True)
            hold_lines = len(lines)
        except OSError:
            pass
        if closed is None and m and int(m.group(1)) >= close_at_plane:
            rc2, j, out, err2 = desk.run(['shutdown'])
            closed = time.time()
            print(time.strftime('%H:%M:%S'), 'DESKTOP CLOSED', rc2, out[-200:], flush=True)
        if closed and not s['busy'] and s['phase'] != 'capturing':
            break
        time.sleep(4)
    print(time.strftime('%H:%M:%S'), 'END', json.dumps({k: s.get(k) for k in ('phase', 'message', 'retakes')})[:1500], flush=True)
    thermo.stop = True
    return s


if __name__ == '__main__':
    a = sys.argv[1:]
    nl.beat('n3 ' + a[0])
    if a[0] == 'schedule':
        at = int(time.time()) + int(a[1])
        power = {'wake_camera': True, 'light_on': True, 'light_off': True, 'camera_off': len(a) > 3 and a[3] == 'camera_off'}
        r = rigx.cmd('schedule_stack', start_at=at, power=power, warmup_seconds=None)
        print('scheduled for', time.strftime('%H:%M:%S', time.localtime(at)), 'power', power, flush=True)
        watch(int(a[2]), until_stage=('failed', 'complete', 'stopped', 'missed', 'interrupted'))
    elif a[0] == 'item4':
        item4(int(a[1]), a[2])
    elif a[0] == 'watch':
        watch(int(a[1]), until_stage=('failed', 'complete', 'stopped', 'missed', 'interrupted'))
