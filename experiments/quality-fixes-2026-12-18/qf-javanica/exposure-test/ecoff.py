import sys; sys.path.insert(0,'.')
import jav,json
s=jav.state()
if jav.plan_of(s)['error_correction']: jav.cmd('error_correction',enabled=False); s=jav.still()
w=jav.wanted(s); assert w[1]['error_correction'] is False and w[1]['highlight'] is None and w[1]['start']==59915 and w[1]['end']==60320 and w[1]['step']==45, w
(jav.BASE/'want.json').write_text(json.dumps(w)); jav.say('want',json.dumps(w))
