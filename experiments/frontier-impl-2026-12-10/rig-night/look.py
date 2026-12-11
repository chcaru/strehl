"""Read-only looks: `python look.py state` (host state, brief and plan, no secrets), `heater` (thermostat
read), `caps` (captures.json round-trips byte-identically?), `load` (PC CPU load)."""
import hashlib
import json
import sys

import nl

op = sys.argv[1]
if op == 'state':
    s = nl.rigx.state()
    print(json.dumps(nl.rigx.brief(s), indent=1))
    print('keys', sorted(s.keys()))
    for k in ('plan', 'power', 'retakes', 'storage', 'sequence', 'hold', 'holds', 'roi', 'subject', 'failure',
              'editable', 'phase', 'stored_max_bytes'):
        if k in s:
            v = s[k]
            print(k, json.dumps(v)[:1500])
elif op == 'heater':
    print(nl.tread('look'))
elif op == 'caps':
    raw = nl.CAPS.read_bytes()
    j = json.loads(raw)
    back = json.dumps(j, indent=1).encode()
    print('rows', len(j['captures']), 'sha', hashlib.sha256(raw).hexdigest()[:16], 'roundtrip identical', back == raw)
elif op == 'load':
    print(nl.day.load())
