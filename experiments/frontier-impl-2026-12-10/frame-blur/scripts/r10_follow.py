"""Lane frame-blur, round 10: `strehl follow` once into a cache that is kept, and the library file a desktop would keep.

  python r10_follow.py <strehl.exe> <capture> <cache dir> <library file>

The checker runs with every STREHL_* / RAYON_* of the caller removed, STREHL_CACHE_DIR=<cache dir> and
STREHL_FOLLOW_SMEAR=on. Then the record line it wrote is copied into <library file> under the capture folder's
name, as the desktop's `capture_checks::keep` writes it.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

exe, capture, cache, library = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
cache.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env['STREHL_CACHE_DIR'] = str(cache)
env['STREHL_FOLLOW_SMEAR'] = 'on'
p = subprocess.run([exe, 'follow', str(capture), '--interval-ms', '50'], env=env, capture_output=True, text=True,
                   creationflags=0x00004000)
print(p.stdout.strip().splitlines()[-1] if p.stdout else '', 'exit', p.returncode)
m = re.search(r'^journal\s+:\s+(.+?) \(', p.stdout, re.M)
record = None
for line in open(m.group(1), encoding='utf-8'):
    v = json.loads(line)
    if 'stack_smear' in v:
        record = v['stack_smear']
library.write_text(json.dumps({capture.name: record}), encoding='utf-8')
print('kept', capture.name, record['judged'], record['flagged'], record['words'])
