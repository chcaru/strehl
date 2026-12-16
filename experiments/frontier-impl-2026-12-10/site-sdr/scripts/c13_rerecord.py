"""Lane site-sdr round 2: change the scratch candidate 13 history under a cached build. Batch 1's two
files are recorded again against a new, later version, as a later export batch with identical bytes
would record them. The build must notice without --force.

  python c13_rerecord.py <scratch projects.json>
"""
import json
import secrets
import sys
from pathlib import Path

p = Path(sys.argv[1])
d = json.loads(p.read_text(encoding='utf-8'))
first = d['photo_versions'][0]
vid = secrets.token_hex(16)
d['photo_versions'].append(dict(first, id=vid, created=first['created'] + 3600))
for e in [e for e in d['photo_exports'] if e['version'] == first['id']]:
    d['photo_exports'].append(dict(e, id=secrets.token_hex(16), version=vid, created=e['created'] + 3600))
p.write_text(json.dumps(d), encoding='utf-8')
print('recorded batch 1 again as version', vid[:8])
