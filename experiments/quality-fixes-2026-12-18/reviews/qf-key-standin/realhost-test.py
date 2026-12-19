"""The script's PC-side reads against the real host binary built from this worktree, in demo
mode on 127.0.0.1 with a scratch settings file and a made-up key (review qf-review-key).
python realhost_test.py SCRIPT EXE"""
import importlib.util
import json
import os
import secrets
import subprocess
import sys
import time

SC = r'C:\strehl-scratch\impl\qf-review-key\realhost'
os.makedirs(SC + r'\state', exist_ok=True)
os.makedirs(SC + r'\ram', exist_ok=True)
key = secrets.token_hex(24)
cfg = {'bind': '127.0.0.1:18788', 'pairing_key': key, 'bridge': SC + r'\none',
       'journal_directory': SC + r'\journal',
       'transfer': {'receiver': 'http://127.0.0.1:1', 'key': secrets.token_hex(24),
                    'lan': '10.0.0.0/24', 'ram_directory': SC + r'\ram',
                    'state_directory': SC + r'\state'}}
with open(SC + r'\headless.json', 'w') as f:
    json.dump(cfg, f)
log = open(SC + r'\host.log', 'w')
host = subprocess.Popen([sys.argv[2], '--config', SC + r'\headless.json', '--demo'],
                        stdout=log, stderr=subprocess.STDOUT)
print('host pid', host.pid)
try:
    os.environ['LOCALAPPDATA'] = SC
    spec = importlib.util.spec_from_file_location('renew', sys.argv[1])
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.SECRETS.append(key)
    for _ in range(50):
        code, s = m.http_state('http://127.0.0.1:18788', key)
        if code == 200:
            break
        time.sleep(0.2)
    print('right key: HTTP', code, '; camera_revision is int:', isinstance(s.get('camera_revision'), int),
          '; busy reasons:', m.busy_reasons(s), '; power:', s.get('power'))
    print('wrong key: HTTP', m.http_state('http://127.0.0.1:18788', secrets.token_hex(24))[0])
    print('verify(right, wrong) ->', m.verify('http://127.0.0.1:18788', key, secrets.token_hex(24)))
finally:
    host.terminate()
    host.wait()
    log.close()
    text = open(SC + r'\host.log', encoding='utf-8', errors='replace').read()
    print('host exit', host.returncode, '; host log lines', len(text.splitlines()),
          '; key in host log:', key in text)
