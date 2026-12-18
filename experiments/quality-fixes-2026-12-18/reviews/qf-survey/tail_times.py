import json, sys
from pathlib import Path
run = Path(sys.argv[1])
ev = [json.loads(l) for l in (run / 'events.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
caps = [e['unix_ms'] for e in ev if e['event'] in ('capture_buffered', 'capture_complete')]
print('events', len(ev), 'captures', len(caps))
kinds = {}
for e in ev:
    kinds[e['event']] = kinds.get(e['event'], 0) + 1
print(sorted(kinds.items(), key=lambda x: -x[1])[:25])
last = max(caps)
for e in ev[-8:]:
    print(e['event'], round((e['unix_ms'] - last) / 1000, 1), json.dumps(e.get('data'))[:160])
rec = run / 'transfer-receipts.jsonl'
if rec.exists():
    rs = [json.loads(l) for l in rec.read_text(encoding='utf-8').splitlines() if l.strip()]
    ts = [r.get('unix_ms') or r.get('received_unix_ms') for r in rs]
    print('receipts', len(rs), 'keys', list(rs[-1].keys())[:12])
    ts = [t for t in ts if t]
    if ts:
        print('last receipt after last capture s', round((max(ts) - last) / 1000, 1))
gaps = sorted((b - a) / 1000 for a, b in zip(sorted(caps), sorted(caps)[1:]))
print('capture gap median', gaps[len(gaps)//2], 'max', gaps[-1], 'p95', gaps[int(len(gaps)*0.95)])
