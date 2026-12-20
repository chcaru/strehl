"""qf-veilseam: the shape of a run record and its stack node in a scratch copy of the owner's catalogue."""
import json
import sys

d = json.load(open(sys.argv[1], encoding='utf-8'))
print('top keys', list(d.keys()), 'format', d.get('format'), 'layout', d.get('layout'))
name = sys.argv[2]
for r in d['runs']:
    if name in r['directory']:
        print(json.dumps({k: (v if len(json.dumps(v)) < 300 else json.dumps(v)[:300] + '...') for k, v in r.items()},
                         indent=1))
for n in d['nodes']:
    if any(name in rv for rv in (n.get('revisions') or [])):
        print(json.dumps({k: (v if len(json.dumps(v)) < 300 else json.dumps(v)[:300] + '...') for k, v in n.items()},
                         indent=1))
