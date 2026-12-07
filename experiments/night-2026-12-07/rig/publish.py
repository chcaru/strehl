"""Merge one result into the shared machine-readable record the drift and capture lanes read.

  python publish.py <key> <json file> [note]

C:/strehl-scratch/night/shared/rig-results.json is one object; <key> is replaced with the file's content
(and an `updated` stamp). Written atomically (temp file, then replace).
"""
import json
import os
import pathlib
import sys
import time

SHARED = pathlib.Path('C:/strehl-scratch/night/shared')
SHARED.mkdir(parents=True, exist_ok=True)
path = SHARED / 'rig-results.json'
key, src = sys.argv[1], pathlib.Path(sys.argv[2])
note = sys.argv[3] if len(sys.argv) > 3 else None
doc = json.loads(path.read_text()) if path.exists() else {
    'about': 'Rig lane, night of 2026-12-07: machine-readable results. Record: experiments/night-2026-12-07/rig.md.',
    'sections': {}}
val = json.loads(src.read_text())
if note:
    val = {'note': note, 'data': val}
doc['sections'][key] = val
doc['updated'] = time.strftime('%Y-%m-%d %H:%M:%S')
tmp = path.with_suffix('.tmp')
tmp.write_text(json.dumps(doc, indent=1))
os.replace(tmp, path)
print('published', key, 'to', path)
