"""Stillness burst: N four-shot groups at one focus position, no retakes, through the product
path, labelled with the house's condition (for comparing "owner walking" with "house quiet").

  python burst.py LABEL POSITION GROUPS

Error correction is switched off for the burst and back on after, so every group is a first
try. The run's folder is appended to C:/strehl-scratch/opps-2026-11-28/rig/series.jsonl.
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/opps-2026-11-28/rig')
label, position, groups = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])


def settled(timeout=120):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


s = settled()
assert s['shots_per_plane'] == 4, 'four-shot expected'
was_ec = bool(s.get('error_correction'))
if was_ec:
    bench.cmd('error_correction', enabled=False, max_retakes=(s.get('retakes') or {}).get('max', 2))
    s = settled()
expected = s['sequence_id'] + 1
began = time.time()
bench.cmd('capture_positions', positions=[position] * groups, keep_power_on=True)
s = bench.wait(lambda a: a['sequence_id'] == expected and a['phase'] in ('complete', 'fault', 'stopped')
               and not a['busy'], groups * 30 + 240)
assert s['phase'] == 'complete', s['message']
bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 600)
s = bench.state()
path = s['storage']['receipt']['path']
folder = path.replace(chr(92) * 2 + '?' + chr(92), '').rsplit(chr(92), 1)[0]
ex = s.get('exposure') or {}
rec = {'label': 'burst-' + label, 'folder': folder, 'groups': groups, 'position': position, 'began_unix': began,
       'wall_seconds': time.time() - began, 'iso': ex.get('iso'), 'shutter': ex.get('shutter')}
with (OUT / 'series.jsonl').open('a') as f:
    f.write(json.dumps(rec) + '\n')
print(json.dumps(rec))
if was_ec:
    settled()
    bench.cmd('error_correction', enabled=True, max_retakes=(bench.state().get('retakes') or {}).get('max', 2))
    settled()
