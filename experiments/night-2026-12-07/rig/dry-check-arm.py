"""Dry check of warm-analyse.py end to end on a mock arm built from the f/5.6 butterfly stack (no rig).

  python dry-check-arm.py <stack folder> <mock dir>     then run warm-analyse.py on <mock dir>/series.jsonl

Probes: three folders of two frames each (a 0.5 s frame standing in for the thermometer, then the base
frame): probe 0's base is member 1 of the plane at 22643, probe 1's is member 3 (the four-shot step,
about one photosite: expected walk about (-1.05, +0.91) px, scale about 0), probe 2's member 1 again
(expected 0). Sweeps: planes 22595..22755 from member 1, member 3 and member 1 (expected best-focus
change about +0.17 and 0 units, dry-check-focus.py (a)).
"""
import json
import pathlib
import shutil
import sys

import measure as M

stack, mock = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
mock.mkdir(parents=True, exist_ok=True)
fr = M.frames_of(stack)
base = fr[0][4]
by = {}
for focus, name, gid, member, shutter, ms in fr:
    if shutter == base:
        by.setdefault(focus, {}).setdefault(member, name)


def make(folder, items):
    folder.mkdir(exist_ok=True)
    files, cam = [], []
    for i, (focus, name) in enumerate(items):
        new = 'frame-%06d.ARW' % (i + 1)
        if not (folder / (new + '.straw')).exists():
            shutil.copy2(stack / (name + '.straw'), folder / (new + '.straw'))
        files.append({'name': new, 'group_id': 'g%d' % i, 'member_index': 1})
        cam.append({'focus': focus, 'group_id': 'g%d' % i, 'member_index': 1})
    ev = {'event': 'capture_buffered', 'unix_ms': 0, 'data': {'exposure': {'shutter': 327690},
          'response': {'camera_reply': {'files': cam}, 'files': files}}}
    (folder / 'events.jsonl').write_text(json.dumps(ev) + '\n')
    (folder / 'manifest.json').write_text(json.dumps({'capture_kind': 'survey', 'started_unix_ms': 0}))
    return str(folder)


rows = [{'event': 'arm-start', 'label': 'mock', 'mode': 'idle', 't_on_unix': 1000.0}]
P = 22643
for k, mem in enumerate((1, 3, 1)):
    f = make(mock / ('probe-%d' % k), [(P, by[P][1]), (P, by[P][mem])])
    rows.append({'event': 'probe', 'label': 'mock', 'k': k, 'minutes_on': 1 + 3 * k, 'positions': [P, P], 'folder': f})
planes = sorted(by)[40:61]
for j, mem in enumerate((1, 3, 1)):
    f = make(mock / ('sweep-%d' % j), [(q, by[q][mem]) for q in planes])
    rows.append({'event': 'sweep', 'label': 'mock', 'k': j, 'minutes_on': 1.5 + 18 * j, 'folder': f})
rows.append({'event': 'arm-end', 'label': 'mock', 'unix': 1000.0 + 40 * 60})
with open(mock / 'series.jsonl', 'w') as fh:
    for r in rows:
        fh.write(json.dumps(r) + '\n')
print('mock written', mock)
