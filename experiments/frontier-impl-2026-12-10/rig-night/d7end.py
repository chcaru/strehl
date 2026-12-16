"""Lane rig, day 7: the end of a session, after the stand is released and the test desktop closed.

    python d7end.py

1. The camera's exposure put back as found at the first connect (ISO 100, 1 s = 655370, f/8 = 800, four shots), read.
2. The owner's settings sent (day2.settings, camera connected) and read back.
3. Lamp off through the host, camera off through the host (standby, then its plug); then both plugs read directly
   and cut directly if either still reads on.
4. Thermostat read from the thermostat; holds and alerts read from the host; the host's settings read.
One JSON line a step.
"""
import json
import time

import day2
import nl
from nl import rigx


def p(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def exposure(s):
    ex = s.get('exposure') or {}
    return {'iso': ex.get('iso'), 'shutter': ex.get('shutter'), 'f': ex.get('f_number'), 'shots': s.get('shots_per_plane')}


nl.beat('d7end')
s = rigx.idle()
p(step='exposure-now', connected=s['connected'], **exposure(s))
if s['connected']:
    rigx.set_aperture(800)
    rigx.set_exposure(100, 655370)
    rigx.set_shots(4)
    p(step='exposure-put-back', **exposure(rigx.idle()))
    nl.beat('d7end settings')
    p(step='owner-settings', read=day2.settings())
nl.beat('d7end power')
try:
    rigx.set_light(False)
except Exception as e:  # noqa: BLE001 - the plug is cut directly below
    p(step='lamp-host-failed', error=repr(e)[:200])
try:
    s = rigx.state()
    if s['connected'] or (s['power']['camera'] or {}).get('on'):
        rigx.cmd('power', device='camera', on=False)
        rigx.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 180)
except Exception as e:  # noqa: BLE001 - the plug is cut directly below
    p(step='camera-host-failed', error=repr(e)[:200])
cam = day2.plug('camera')
if cam['output']:
    cam = day2.plug('camera', 'off')
light = day2.plug('light')
if light['output']:
    light = day2.plug('light', 'off')
p(step='plugs', camera=[cam['output'], cam['watts']], light=[light['output'], light['watts']],
  read=time.strftime('%H:%M:%S', time.localtime(light['unix_ms'] / 1000)))
th = nl.tread('d7end')
p(step='thermostat', mode=th['mode'], target_c=th['target_c'], state=th['state'], indoor_c=th['indoor_c'], read=th['local'])
h = rigx.state().get('holds') or {}
p(step='holds', active=[(a.get('name'), a.get('state'), a.get('standing')) for a in h.get('active') or []],
  alerts=h.get('alerts') or [])
p(step='host', read=day2.read())   # day 7: `**day2.read()` clashed on its own `step` key and printed nothing
