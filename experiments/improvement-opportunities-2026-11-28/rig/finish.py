"""Leave the rig as it was found (before.json), then switch it off.

  python finish.py

Order matters: the camera wakes with the exposure and shot mode of its LAST CAPTURE, so the
found exposure is set, one four-shot test group is taken at it (its run is printed for
deletion), managed power is switched back on while the camera is connected, then the light
and the camera go off through the host.
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/opps-2026-11-28/rig')
before = json.loads((OUT / 'before.json').read_text())


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


s = settled()
ex = before['exposure']
if ((s.get('exposure') or {}).get('iso'), (s.get('exposure') or {}).get('shutter')) != (ex['iso'], ex['shutter']):
    bench.cmd('exposure', iso=ex['iso'], shutter=ex['shutter'])
    s = settled()
if s['shots_per_plane'] != before['shots_per_plane']:
    bench.cmd('pixel_shift', shots=before['shots_per_plane'])
    s = settled()
if bool(s.get('error_correction')) != bool(before.get('error_correction')):
    bench.cmd('error_correction', enabled=bool(before.get('error_correction')), max_retakes=(s.get('retakes') or {}).get('max', 2))
    s = settled()
expected = s['sequence_id'] + 1
bench.cmd('capture_positions', positions=[s['position']], keep_power_on=True, kind='test')
s = bench.wait(lambda a: a['sequence_id'] == expected and a['phase'] in ('complete', 'fault', 'stopped') and not a['busy'], 300)
assert s['phase'] == 'complete', s['message']
bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 300)
s = bench.state()
path = s['storage']['receipt']['path']
folder = path.replace(chr(92) * 2 + '?' + chr(92), '').rsplit(chr(92), 1)[0]
print('final group run', folder)
with (OUT / 'series.jsonl').open('a') as f:
    f.write(json.dumps({'label': 'final-group', 'folder': folder, 'unix': time.time()}) + '\n')
settled()
if before['power'].get('manage_stack') and not bench.state()['power'].get('manage_stack'):
    bench.cmd('power_plan', enabled=True)
    bench.wait(lambda a: not a['busy'] and a['power']['manage_stack'], 60)
s = bench.state()
if (s['power']['light'] or {}).get('on'):
    bench.cmd('power', device='light', on=False)
    bench.wait(lambda a: not a['busy'] and not (a['power']['light'] or {}).get('on'), 60)
s = bench.state()
ex2 = s.get('exposure') or {}
print('before off:', {'position': s.get('position'), 'shots': s['shots_per_plane'], 'iso': ex2.get('iso'), 'shutter': ex2.get('shutter'),
                      'f': ex2.get('f_number'), 'ec': s.get('error_correction'), 'manage': s['power'].get('manage_stack')})
if (s['power']['camera'] or {}).get('on'):
    bench.cmd('power', device='camera', on=False)
    time.sleep(2)
    bench.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 150)
s = bench.state()
print('off:', {'connected': s['connected'], 'camera': (s['power']['camera'] or {}).get('on'), 'light': (s['power']['light'] or {}).get('on'),
               'manage': s['power'].get('manage_stack'), 'message': s['message']})
p = dict(s['plan'])
p['subject'] = '...' if p.get('subject') else None
print('plan left on the host:', json.dumps(p))
