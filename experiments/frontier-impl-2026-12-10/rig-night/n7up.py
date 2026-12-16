"""Lane rig, night 7: the camera powered and connected through the host (managed power left as found), its exposure
as found read and saved, ISO 100 set and read back, then the lamp lit (a cold-lamp start). One JSON line a step.

    python n7up.py
"""
import json
import time

import nl
from nl import rigx


def p(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


nl.night.night_start()
nl.beat('n7up')
s = rigx.state()
t0 = time.time()
if not s['connected']:
    if not (s['power']['camera'] or {}).get('on'):
        rigx.cmd('power', device='camera', on=True)
    else:
        rigx.cmd('connect')
    nl.event('camera-power-on-command')
s = rigx.wait(lambda a: a.get('connected') and not a['busy'] and (a.get('exposure') or {}).get('f_number'), 180)
ex = s['exposure']
found = {'iso': ex.get('iso'), 'shutter': ex.get('shutter'), 'f_number': ex.get('f_number'), 'shots': s.get('shots_per_plane')}
if not nl.night.CONNECTED.exists():
    nl.night.CONNECTED.write_text(json.dumps(s, indent=1))
cam = s['power']['camera'] or {}
p(step='connected', command=time.strftime('%H:%M:%S', time.localtime(t0)), on_for_s=cam.get('on_for_s'),
  exposure_as_found=found, position=s.get('position'), manage=s['power']['manage_stack'], usb=s.get('usb_speed_mbps'),
  msg=(s.get('message') or '')[:160])
nl.beat('n7up iso')
s = rigx.set_exposure(100, ex.get('shutter'))
ex = s['exposure']
p(step='iso', iso=ex.get('iso'), shutter=ex.get('shutter'), f_number=ex.get('f_number'))
t1 = time.time()
rigx.set_light(True)
s = rigx.state()
nl.event('lamp', on=True, command_unix_ms=int(t1 * 1000))
p(step='lamp-on', command=time.strftime('%H:%M:%S', time.localtime(t1)), light=(s['power']['light'] or {}).get('on'),
  watts=(s['power']['light'] or {}).get('watts'))
