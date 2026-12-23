"""The last dark set: managed power off, the lamp off (by the host, else at its plug), then the eight groups."""
import json

import jav
from deadman import off

jav.guarded()
jav.busy_plugs(True)
s = jav.still()
if (s.get('power') or {}).get('manage_stack'):
    jav.cmd('power_plan', enabled=False)
    jav.wait(lambda a: not (a.get('power') or {}).get('manage_stack'), 30, 'managed power off')
try:
    if jav.power(jav.state(), 'light'):
        jav.cmd('power', device='light', on=False)
        jav.wait(lambda a: not a['busy'] and not jav.power(a, 'light'), 30, 'lamp off')
except RuntimeError as e:
    jav.say('the host did not switch the lamp off:', e, '| cut at its plug:', off('light'))
jav.busy_plugs(False)
jav.say('before the last dark set', json.dumps(jav.brief(jav.still())), '| lamp plug', json.dumps(jav.dm.plug('light')))
jav.dark('dark2')
