"""Print the files of a capture's base group at a plane, in member order.

  python group-files.py RUN_DIR PLANE [GROUP_ID]

From the capture journal (`events.jsonl`, capture_buffered / capture_complete), the
last base-tier group recorded at PLANE (or the named group), as the paths the stack
reads (`NAME.straw` when archived).
"""
import json
import pathlib
import sys

run, plane = pathlib.Path(sys.argv[1]), int(sys.argv[2])
want = sys.argv[3] if len(sys.argv) > 3 else None
groups = {}
order = []
for line in (run / 'events.jsonl').read_text(encoding='utf-8').splitlines():
    try:
        e = json.loads(line)
    except json.JSONDecodeError:
        continue
    if e.get('event') not in ('capture_buffered', 'capture_complete'):
        continue
    d = e.get('data', {})
    tier = d.get('tier') or 'base'
    for f in (d.get('response') or {}).get('files') or []:
        if f.get('plane') != plane or (f.get('tier') or tier) != 'base':
            continue
        gid = f.get('group_id', '')
        if gid not in groups:
            groups[gid] = {}
            order.append(gid)
        groups[gid][f.get('member_index', 1)] = f['name']
gid = want or order[-1]
for k in sorted(groups[gid]):
    name = groups[gid][k]
    p = run / (name + '.straw')
    print(p if p.is_file() else run / name)
