"""Read-only: where the seconds of a capture go, and how far apart its groups are (journals, names, sizes)."""
import json
import pathlib
import statistics as st
import sys

for d in sys.argv[1:]:
    d = pathlib.Path(d)
    raw = (d / 'events.jsonl').read_bytes()
    ev = [json.loads(x) for x in raw.splitlines() if x.strip()]
    kinds = {}
    for e in ev:
        kinds[e['event']] = kinds.get(e['event'], 0) + 1
    print('==', d.name, len(raw), 'bytes', len(ev), 'events')
    print('  ', kinds)
    intents = [e for e in ev if e['event'] == 'capture_intent']
    done = [e for e in ev if e['event'] in ('capture_buffered', 'capture_complete')]
    if not intents or not done:
        continue
    gaps = [(b['unix_ms'] - a['unix_ms']) / 1000 for a, b in zip(intents, intents[1:])]
    by = {}
    for a, b in zip(intents, intents[1:]):
        k = (a['data'].get('tier'), (a['data'].get('exposure') or {}).get('shutter'))
        by.setdefault(k, []).append((b['unix_ms'] - a['unix_ms']) / 1000)
    for k, v in by.items():
        sh = k[1]
        s = (sh >> 16) / (sh & 0xffff) if sh else 0
        print('   intent to next intent after', k[0], '%.4g s' % s, 'n', len(v), 'median %.2f min %.2f max %.2f' % (st.median(v), min(v), max(v)))
    dur = {}
    for a, b in zip(intents, done):
        k = (a['data'].get('tier'), (a['data'].get('exposure') or {}).get('shutter'))
        dur.setdefault(k, []).append((b['unix_ms'] - a['unix_ms']) / 1000)
    for k, v in dur.items():
        print('   intent to record', k[0], 'median %.2f min %.2f max %.2f' % (st.median(v), min(v), max(v)))
    print('   groups', len(intents), 'under 5 s apart', sum(g < 5 for g in gaps), 'largest gap %.1f' % max(gaps))
    print('   minutes first intent to last record %.1f' % ((done[-1]['unix_ms'] - intents[0]['unix_ms']) / 60000))
    print('   journal bytes a group %.0f' % (len(raw) / len(done)))
