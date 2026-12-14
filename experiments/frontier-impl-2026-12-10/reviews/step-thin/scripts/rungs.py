"""Which planes of a capture carry highlight groups, and the base focus targets (read only)."""
import json
import pathlib
import sys

cap = pathlib.Path(sys.argv[1])
ev = [json.loads(l) for l in open(cap / 'events.jsonl', encoding='utf-8')]
rung, base = {}, {}
for e in ev:
    if e['event'] not in ('capture_buffered', 'capture_complete'):
        continue
    files = e['data']['response']['files']
    p = files[0]['plane']
    t = files[0].get('tier', e['data'].get('tier', 'base'))
    if t == 'base':
        base.setdefault(p, e['data']['target'])
    else:
        rung.setdefault(p, set()).add(t)
m = json.loads((cap / 'manifest.json').read_text(encoding='utf-8'))
print('planes', len(base), 'rung planes', len(rung), 'first rung planes', sorted(rung)[:8], 'tiers', sorted({x for v in rung.values() for x in v}))
print('plan', {k: m['plan'].get(k) for k in ('start', 'end', 'step', 'highlight')})
tg = [base[p] for p in sorted(base)]
print('targets', tg[:3], '...', tg[-3:])
