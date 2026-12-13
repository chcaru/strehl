"""Lane rig-night3, Part 3: the beetle stacks at f/8, ISO 100, four-shot, no highlight ladder, no subject outline
(B5's and B7's recipe), 32 planes at step 9 centred on CENTRE, alternating 1 s and 3.2 s. Started from the host API
with keep_power_on (the owner's Heating hold runs through my open desktop). Each stack is kept in caps\\night3.

    python n3_part3.py CENTRE [SHUTTERS...]     SHUTTERS default: 1 3.2 1 3.2
"""
import json
import pathlib
import sys
import time

import n3
import nl
import subprocess
from nl import rigx

CODES = {'1': (10 << 16) | 10, '3.2': (32 << 16) | 10}
centre = int(sys.argv[1])
shutters = sys.argv[2:] or ['1', '3.2', '1', '3.2']
start, end = centre - 140, centre + 139
nl.night.night_start()


def plan():
    rigx.settled(); rigx.cmd('settings', step=9, settle_ms=500, approach=128, capture_timeout_s=120); rigx.idle()
    rigx.cmd('highlight', highlight=None); rigx.idle()
    rigx.cmd('subject', subject=None); rigx.idle()
    for t, st in ((start, True), (end, False)):
        rigx.settled(); rigx.cmd('focus', target=t)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == t, 300)
        rigx.cmd('mark', start=st); rigx.idle()
    rigx.set_shots(4)
    s = rigx.idle()
    p = s['plan']
    print(time.strftime('%H:%M:%S'), 'plan', p['start'], p['end'], p['step'], 'highlight', p.get('highlight'), 'subject', bool(p.get('subject')),
          'f', (s.get('exposure') or {}).get('f_number'), flush=True)


plan()
for i, sh in enumerate(shutters, 1):
    nl.beat('part3 %d' % i)
    rigx.set_exposure(100, CODES[sh])
    s = rigx.idle()
    ex = s['exposure']
    print(time.strftime('%H:%M:%S'), 'stack', i, 'iso', ex.get('iso'), 'shutter', ex.get('shutter'), 'f', ex.get('f_number'), flush=True)
    rigx.cmd('start', keep_power_on=True)
    last = None
    seen = False
    while True:
        nl.beat('part3 %d run' % i)
        s = rigx.state()
        seen = seen or s['busy']
        holds = [(a.get('name'), a.get('state')) for a in ((s.get('holds') or {}).get('active') or [])]
        key = (s['phase'], tuple(holds), json.dumps((s.get('retakes') or {}).get('off')))
        if key != last:
            print(n3.line(s).encode('ascii', 'replace').decode(), 'holds', holds, flush=True)
            last = key
        if seen and not s['busy'] and s['phase'] != 'capturing':
            break
        time.sleep(4)
    run = (s.get('retakes') or {}).get('run')
    r = nl.tread('part3 %d end' % i)
    print(time.strftime('%H:%M:%S'), 'END', i, sh, s['message'][:250].encode('ascii', 'replace').decode(), 'run', run,
          'thermostat', r['mode'], r['target_c'], r['state'], flush=True)
    folder = pathlib.Path('D:/StrehlCaptures') / run
    m = json.loads((folder / 'manifest.json').read_text())
    fp = m.get('focus_positions') or []
    mid = (fp[0] + fp[-1]) / 2 if fp else None
    print('  focus', fp[:1], '..', fp[-1:], 'n', len(fp), 'middle', mid, 'from 56360', None if mid is None else mid - 56360, flush=True)
    a = subprocess.run([sys.executable, 's2.py', 'adopt', str(folder), 'N3-P3-%d-%ss' % (i, sh),
                        'Part 3 stack %d: beetle, f/8 ISO 100 %s s, 32 planes step 9 around %d' % (i, sh, centre)],
                       capture_output=True, text=True)
    print('  kept', (a.stdout.strip().splitlines() or [''])[-1], a.stderr[-300:] if a.returncode else '', flush=True)
