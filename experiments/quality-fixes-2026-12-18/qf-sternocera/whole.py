"""Every frame restored from its archive and compared with the size and SHA-256 the host wrote down for it."""
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile

A = 'C:/strehl-scratch/impl/qf-sternocera/bin/strehl-raw-archive.exe'
for d in map(pathlib.Path, sys.argv[1:]):
    good, bad = 0, []
    for line in open(d / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line) if line.strip() else {}
        if e.get('event') != 'capture_buffered':
            continue
        for f in e['data']['response']['files']:
            with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/impl/qf-sternocera') as t:
                subprocess.run([A, 'restore', str(d / (f['name'] + '.straw')), '--output-dir', t], check=True, capture_output=True)
                b = next(pathlib.Path(t).iterdir()).read_bytes()
            ok = len(b) == f['bytes'] and hashlib.sha256(b).hexdigest() == f.get('sha256')
            good += ok
            if not ok:
                bad.append([f['name'], len(b), f['bytes'], 'no hash written' if not f.get('sha256') else 'hash or size'])
    print(d.name, json.loads((d / 'result.json').read_text()).get('outcome'), 'whole', good, 'not', bad)
