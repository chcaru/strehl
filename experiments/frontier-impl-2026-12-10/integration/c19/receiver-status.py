"""Candidate 19 install: the owner's receiver, read only: one GET of /api/status with its own key (from
receiver.json; never printed), and whether it listens. Prints ok, the run counts it reports and any field naming a
run in progress. No command is sent.   python -I receiver-status.py"""
import json
import os
import pathlib
import urllib.request

R = pathlib.Path(os.environ['LOCALAPPDATA']) / 'StrehlCaptureReceiver'
cfg = json.loads((R / 'receiver.json').read_text(encoding='utf-8-sig'))
port = str(cfg['bind']).split(':')[-1]
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
req = urllib.request.Request(f'http://127.0.0.1:{port}/api/status', headers={'Authorization': 'Bearer ' + cfg['key']})
try:
    with opener.open(req, timeout=5) as r:
        code, s = r.status, json.load(r)
except Exception as e:  # noqa: BLE001
    print(json.dumps({'port': port, 'error': type(e).__name__}))
    raise SystemExit(1)
safe = {k: v for k, v in s.items() if 'key' not in k.lower() and 'token' not in k.lower()}
out = {'port': port, 'http': code}
for k, v in safe.items():
    if isinstance(v, (list, dict)):
        out[k] = f'{type(v).__name__}[{len(v)}]'
        if isinstance(v, list) and v and any(w in k.lower() for w in ('active', 'progress', 'current', 'receiving')):
            out[k + '_items'] = [{kk: vv for kk, vv in (x.items() if isinstance(x, dict) else [])
                                  if kk in ('run', 'name', 'state', 'folder')} for x in v][:5]
    else:
        out[k] = v
print(json.dumps(out)[:1500])
