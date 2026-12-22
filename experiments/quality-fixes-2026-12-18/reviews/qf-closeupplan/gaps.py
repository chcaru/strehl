"""Read-only: the longest pauses between saved RAWs, and how late a RAW is saved after its group's record."""
import json
import pathlib
import sys

out = []
late = []
for parent in sys.argv[1:]:
    for path in sorted(pathlib.Path(parent).glob('*/transfer-receipts.jsonl')):
        t = []
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                x = json.loads(line)
            except ValueError:
                continue
            if str(x.get('logical_name', '')).endswith('.ARW') and 'saved_unix_ms' in x:
                t.append((x['saved_unix_ms'] / 1000, x['logical_name']))
        for a, b in zip(t, t[1:]):
            out.append((b[0] - a[0], path.parent.name, a[1], b[1]))
        ev = path.parent / 'events.jsonl'
        if not ev.is_file():
            continue
        saved = {n: s for s, n in t}
        for line in ev.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e['event'] == 'capture_buffered':
                for f in e['data']['response'].get('files', []):
                    if f['name'] in saved:
                        late.append((saved[f['name']] - e['unix_ms'] / 1000, path.parent.name, f['name']))
out.sort(reverse=True)
late.sort(reverse=True)
print('longest pauses between saved RAWs')
for x in out[:6]:
    print('  %.1f s %s %s -> %s' % x)
print('latest saves after the group record (PC clock minus Pi clock)', len(late))
for x in late[:10]:
    print('  %.1f s %s %s' % x)
