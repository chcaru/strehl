"""Where does the lens stand after a camera power cycle, and what exposure does the body wake with?

  python power-cycle.py POSITION [POSITION ...]

For each position: move the lens there, read the state, switch the camera's supply off
through the host (it confirms standby first), on again, reconnect, read the state. The light
is left as it is. Appends to C:/strehl-scratch/opps-2026-11-28/rig/series.jsonl.
"""
import json
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def brief(s):
    ex = s.get('exposure') or {}
    return {'position': s.get('position'), 'shots': s.get('shots_per_plane'), 'iso': ex.get('iso'),
            'shutter': ex.get('shutter'), 'f': ex.get('f_number')}


for target in map(int, sys.argv[1:]):
    settled()
    bench.cmd('focus', target=target)
    bench.wait(lambda a: not a['busy'] and a.get('position') == target, 90)
    before = brief(settled())
    bench.cmd('power', device='camera', on=False)
    time.sleep(2)
    bench.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 150)
    time.sleep(5)
    bench.cmd('power', device='camera', on=True)
    time.sleep(3)
    bench.wait(lambda a: not a['busy'], 150)
    s = bench.state()
    if not s['connected']:
        bench.cmd('connect')
        bench.wait(lambda a: a['connected'] and not a['busy'], 150)
    after = brief(settled())
    rec = {'label': 'power-cycle', 'before': before, 'after': after, 'unix': time.time()}
    with open('C:/strehl-scratch/opps-2026-11-28/rig/series.jsonl', 'a') as f:
        f.write(json.dumps(rec) + '\n')
    print(json.dumps(rec), flush=True)
