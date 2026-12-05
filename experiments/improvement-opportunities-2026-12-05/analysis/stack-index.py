"""Index a capture folder's journal: one row per RAW (name, plane, tier, member, focus, shutter, time, group).

  python stack-index.py <capture folder> <out.json>
"""
import json
import pathlib
import sys

src = pathlib.Path(sys.argv[1])
rows = []
for line in open(src / 'events.jsonl', encoding='utf-8'):
    e = json.loads(line)
    if e['event'] != 'capture_buffered':
        continue
    d = e['data']
    for f in d['response']['files']:
        rows.append({'name': f['name'], 'plane': f['plane'], 'tier': f.get('tier'), 'member': f['member_index'],
                     'members': f['members'], 'group': f['group_id'], 'shutter': d['exposure']['shutter'],
                     'iso': d['exposure']['iso'], 'ordinal': d['ordinal'], 'target': d.get('target'),
                     'unix_ms': e['unix_ms']})
focus = {}
for line in open(src / 'events.jsonl', encoding='utf-8'):
    e = json.loads(line)
    if e['event'] == 'capture_buffered':
        for f in e['data']['response']['camera_reply']['files']:
            focus[f['group_id'], f['member_index']] = (f['focus'], f.get('seconds'))
for r in rows:
    r['focus'], r['fetch_seconds'] = focus.get((r['group'], r['member']), (None, None))
pathlib.Path(sys.argv[2]).write_text(json.dumps(rows))
tiers = {}
for r in rows:
    tiers[r['tier']] = tiers.get(r['tier'], 0) + 1
print(len(rows), 'RAWs', tiers, 'planes', len({r['plane'] for r in rows}))
