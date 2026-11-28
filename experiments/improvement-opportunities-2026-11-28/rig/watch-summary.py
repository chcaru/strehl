"""Shorten the calibration watch log (desk/watch.jsonl) to one line per stage change."""
import json

last = None
for line in open('C:/strehl-scratch/opps-2026-11-28/desk/watch.jsonl', encoding='utf-8'):
    v = json.loads(line)
    key = (v['stage'], v['calib'])
    if key == last:
        continue
    last = key
    s = v.get('sweep') or {}
    short = {k: (s[k] if not isinstance(s[k], (list, dict)) else '[%d]' % len(s[k])) for k in s}
    print(v['t'], v['stage'], v['calib'], 'light', round(v['light_on'] or 0), 'busiest', v.get('busiest'),
          'test_top', v.get('test_top'), 'shutters', v.get('shutters'), 'err', v.get('error'), '| sweep', short)
