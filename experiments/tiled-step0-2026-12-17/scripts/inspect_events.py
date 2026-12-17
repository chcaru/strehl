"""Summarise a capture's events and manifest (read only).

    python -I inspect_events.py <capture dir>

Prints the manifest's plan and exposure fields, the count of capture_buffered events by tier, planes, retakes,
the first buffered event's keys and one file record, and the focus range.
"""
import collections
import json
import pathlib
import sys

folder = pathlib.Path(sys.argv[1])
m = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
print('manifest keys:', sorted(m.keys()))
for k in ('capture_kind', 'pixel_shift_shots', 'planned_planes', 'planned_raws', 'exposure', 'iso', 'shutter',
          'aperture', 'camera', 'error_correction'):
    if k in m:
        print(' ', k, json.dumps(m[k])[:400])
print('  plan', json.dumps(m.get('plan'))[:800])
fp = m.get('focus_positions')
if fp:
    print('  focus_positions', len(fp), fp[0], fp[-1], 'step', fp[1] - fp[0] if len(fp) > 1 else None)
events = [json.loads(line) for line in open(folder / 'events.jsonl', encoding='utf-8')]
kinds = collections.Counter(e['event'] for e in events)
print('events:', dict(kinds))
buf = [e for e in events if e['event'] == 'capture_buffered']
tiers = collections.Counter(e['data'].get('tier', 'base') for e in buf)
print('buffered by tier:', dict(tiers))
planes = collections.Counter(e['data']['ordinal'] for e in buf if e['data'].get('tier', 'base') == 'base')
print('base planes:', len(planes), 'with >1 base group:', sum(1 for v in planes.values() if v > 1))
d = buf[0]['data']
print('first buffered data keys:', sorted(d.keys()))
print('  response keys:', sorted(d['response'].keys()))
f = d['response']['files'][0]
print('  file record:', json.dumps(f)[:600])
shutters = collections.Counter((e['data'].get('tier', 'base'), json.dumps(e['data'].get('shutter', e['data'].get('exposure')))) for e in buf)
print('tier/shutter:', dict(shutters))
print('first unix_ms', events[0]['unix_ms'], 'last', events[-1]['unix_ms'], 'minutes', (events[-1]['unix_ms'] - events[0]['unix_ms']) / 60000)
names = sorted(p.name for p in folder.glob('*.straw'))
print('straw files', len(names), 'bytes', sum((folder / n).stat().st_size for n in names))
