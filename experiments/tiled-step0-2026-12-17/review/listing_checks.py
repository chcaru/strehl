"""Review of lane step0-analysis: listing facts (read only; nothing opened but directory entries).

1. Each named capture folder: files, the latest write time, names not in the capture journal.
2. The owner's cache `%LOCALAPPDATA%\\strehl`: files written after 03:50 on 2026-12-17, counted per top folder (names
   and counts only; no file is opened).

    python -I listing_checks.py <out.txt>
"""
import datetime as dt
import json
import os
import pathlib
import sys

CAPS = [
    r'C:\strehl-scratch\impl\rig\caps\night9\stack-1797504313105-91147',
    r'C:\strehl-scratch\impl\rig\caps\night9\stack-1797507535283-91147',
    r'C:\strehl-scratch\impl\rig\caps\night7\stack-1797418181422-52011',
    r'C:\strehl-scratch\impl\rig\caps\night7\stack-1797422515933-52011',
]
OWNER = pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl'
SINCE = dt.datetime(2026, 12, 17, 3, 50).timestamp()
out = []
for c in CAPS:
    folder = pathlib.Path(c)
    names = set()
    for line in open(folder / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e.get('event') == 'capture_buffered':
            names.update(f['name'] + '.straw' for f in e['data']['response']['files'])
    files = [p for p in folder.rglob('*') if p.is_file()]
    latest = max(p.stat().st_mtime for p in files)
    straw = {p.name for p in files if p.suffix == '.straw'}
    other = sorted(p.name for p in files if p.suffix != '.straw')
    out.append('%s: %d files (%d .straw, journal %d, missing %d, extra %d), other files %s, latest write %s, '
               'written after 03:50 on 12-17: %d' % (
                   folder.name, len(files), len(straw), len(names), len(names - straw), len(straw - names), other,
                   dt.datetime.fromtimestamp(latest).strftime('%Y-%m-%d %H:%M:%S'),
                   sum(p.stat().st_mtime > SINCE for p in files)))
counts = {}
total = 0
if OWNER.exists():
    for root, dirs, fs in os.walk(OWNER):
        for f in fs:
            p = pathlib.Path(root) / f
            try:
                if p.stat().st_mtime > SINCE:
                    rel = p.relative_to(OWNER).parts
                    top = rel[0] if len(rel) > 1 else '(top level)'
                    counts[top] = counts.get(top, 0) + 1
                    total += 1
            except OSError:
                pass
    out.append('owner cache %s: %d files written after 03:50 on 2026-12-17; by top folder %s' % (OWNER, total, counts))
else:
    out.append('owner cache %s: absent' % OWNER)
text = '\n'.join(out) + '\n'
print(text)
pathlib.Path(sys.argv[1]).write_text(text, encoding='utf-8')
