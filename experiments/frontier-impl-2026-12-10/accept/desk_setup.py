"""Set up the desktop exercise's scratch: a demo capture host and the desktop's Capture settings pointing at it.

    python -I desk_setup.py <scratch dir>

Writes <dir>/host/headless.json (bind 127.0.0.1:<free port>, a fresh 48-hex-digit pairing key, scratch journal and
transfer folders, an empty holds.json beside it with the `timer` watchdog so the host starts no helper process),
<dir>/settings/capture.json (controller http://127.0.0.1:<port>, the same key, LAN 10.0.0.0/24, a receiver_config in
scratch) and <dir>/receiver/receiver.json (bind 127.0.0.1:<another free port>, its own key, folder in scratch).
Prints the ports. Credentials stay in scratch and are never printed.
"""
import json
import pathlib
import secrets
import socket
import sys


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


d = pathlib.Path(sys.argv[1])
for sub in ('host', 'settings', 'receiver', 'receiver/runs', 'host/journals', 'host/ram', 'host/state'):
    (d / sub).mkdir(parents=True, exist_ok=True)
hp, rp = free_port(), free_port()
key = secrets.token_hex(24)
host = dict(bind='127.0.0.1:%d' % hp, pairing_key=key, bridge='',
            journal_directory=str(d / 'host' / 'journals'),
            transfer=dict(receiver='http://127.0.0.1:%d' % rp, key=secrets.token_hex(24), lan='10.0.0.0/24',
                          ram_directory=str(d / 'host' / 'ram'), state_directory=str(d / 'host' / 'state')),
            holds=str(d / 'host' / 'holds.json'))
(d / 'host' / 'headless.json').write_text(json.dumps(host, indent=1))
(d / 'host' / 'holds.json').write_text(json.dumps({'watchdog': 'timer', 'holds': []}, indent=1))
rec = dict(bind='127.0.0.1:%d' % rp, lan='10.0.0.0/24', key=host['transfer']['key'],
           folder=str(d / 'receiver' / 'runs'), compress_raw=True)
(d / 'receiver' / 'receiver.json').write_text(json.dumps(rec, indent=1))
cap = dict(controller='http://127.0.0.1:%d' % hp, pairing_key=key, lan='10.0.0.0/24',
           receiver_config=str(d / 'receiver' / 'receiver.json'))
(d / 'settings' / 'capture.json').write_text(json.dumps(cap, indent=1))
print(json.dumps({'host_port': hp, 'receiver_port': rp}))
