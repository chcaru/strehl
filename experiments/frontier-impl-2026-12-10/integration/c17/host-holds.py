"""Candidate 17 install: read the camera host's hold rows, read only (one GET of /api/state, as the rig's
bench.state() does, with the paired desktop's key from the owner's capture.json; the key is never printed).

  python -I host-holds.py

Prints the host's phase, busy and connected flags, each hold's name, state and standing, and the alerts.
Sends no command.
"""
import json
import os
import pathlib
import urllib.request

CONFIG = json.loads((pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl' / 'capture.json')
                    .read_text(encoding='utf-8-sig'))
URL = 'http://10.0.0.178:8787/api/state'
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
req = urllib.request.Request(URL, headers={'Authorization': 'Bearer ' + CONFIG['pairing_key']})
with opener.open(req, timeout=6) as r:
    s = json.load(r)
h = s.get('holds') or {}
active = [{'name': a.get('name'), 'state': a.get('state'), 'standing': a.get('standing'),
           'ended': a.get('ended')} for a in (h.get('active') or [])]
entries = [{k: e.get(k) for k in ('name', 'enabled', 'state', 'held', 'standing') if k in e}
           for e in (h.get('entries') or [])]
print(json.dumps({'phase': s.get('phase'), 'busy': s.get('busy'), 'connected': s.get('connected'),
                  'active': active, 'entries': entries, 'alerts': h.get('alerts') or []}))
