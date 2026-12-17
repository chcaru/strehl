"""One line per capture folder: kind, shots, planes, focus range, step, base shutter, RAW count (read only).

    python -I list_caps.py <folder> [<folder> ...]
"""
import collections
import json
import pathlib
import sys

for arg in sys.argv[1:]:
    f = pathlib.Path(arg)
    try:
        m = json.loads((f / 'manifest.json').read_text(encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        print(f.name, 'no manifest', e)
        continue
    fp = m.get('focus_positions') or []
    sh = collections.Counter()
    try:
        for line in open(f / 'events.jsonl', encoding='utf-8'):
            e = json.loads(line)
            if e['event'] == 'capture_buffered':
                d = e['data']
                sh[(d.get('tier', 'base'), (d.get('exposure') or {}).get('shutter'))] += 1
    except FileNotFoundError:
        pass
    plan = m.get('plan') or {}
    print(f.name, m.get('capture_kind'), 'shots', m.get('pixel_shift_shots'), 'planes', len(fp),
          'focus', (fp[0], fp[-1]) if fp else None, 'step', plan.get('step'), 'groups', dict(sh),
          'raws', len(list(f.glob('*.straw'))))
