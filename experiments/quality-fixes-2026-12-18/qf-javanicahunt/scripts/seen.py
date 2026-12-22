"""Which sheets were opened, and when: read from the lane's own session log, not from memory.

    python seen.py <session log .jsonl> <out csv>
A sheet counts as opened only if the read came back with an image. One row a sheet and opening: time (UTC), sheet, size in pixels.
"""
import base64
import csv
import io
import json
import re
import sys

from PIL import Image

asked, rows = {}, []
for s in open(sys.argv[1], encoding='utf-8'):
    try:
        e = json.loads(s)
    except ValueError:
        continue
    c = (e.get('message') or {}).get('content')
    if not isinstance(c, list):
        continue
    for b in c:
        if b.get('type') == 'tool_use' and b.get('name') == 'Read':
            asked[b['id']] = b['input'].get('file_path', '')
        if b.get('type') == 'tool_result' and b.get('tool_use_id') in asked and isinstance(b.get('content'), list):
            for q in b['content']:
                if q.get('type') == 'image':
                    try:
                        size = Image.open(io.BytesIO(base64.b64decode(q['source']['data']))).size
                    except Exception:
                        size = ('?', '?')
                    e.get('timestamp') and rows.append((e['timestamp'], re.split(r'[\\/]', asked[b['tool_use_id']])[-1], *size))
with open(sys.argv[2], 'w', newline='\n') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(('time_utc', 'image', 'width', 'height'))
    w.writerows(dict.fromkeys(rows))
r = list(dict.fromkeys(rows))
for k in ('s_', 'g_', 'gp', 'w_', 'z', 'plant'):
    v = [q for q in r if q[1].startswith(k)]
    if v:
        print(k, 'openings', len(v), 'different', len({q[1] for q in v}), 'sizes', sorted({q[2:] for q in v}, key=str), v[0][0], 'to', v[-1][0])
v = {q[1] for q in r if q[1].startswith('s_')}
print('sheets of the 96 never opened:', [n for n in ('s_r%02d_c%02d.png' % (i, j) for i in range(0, 16, 2) for j in range(0, 24, 2)) if n not in v])
print('all images', len(r))
