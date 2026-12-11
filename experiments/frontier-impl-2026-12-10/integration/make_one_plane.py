"""A genuine one-plane capture in scratch from a stack (read only): one ordinal's frames (base and highlight),
the run's own events and that ordinal's, a manifest naming one plane, receipts re-hashed for the edited files.
The x1 review's construction (reviews/x1.md, "The one-plane hang"); its script was not committed.

    python -I make_one_plane.py <stack> <ordinal> <out dir>
"""
import hashlib
import json
import pathlib
import shutil
import sys

src, ordinal, out = pathlib.Path(sys.argv[1]), int(sys.argv[2]), pathlib.Path(sys.argv[3])
dst = out / src.name
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir(parents=True)

lines = (src / 'events.jsonl').read_text(encoding='utf-8').splitlines()
kept, names = [], []
for line in lines:
    e = json.loads(line)
    o = e.get('data', {}).get('ordinal') if isinstance(e.get('data'), dict) else None
    if o is None or o == ordinal:
        kept.append(line)
        if e['event'] in ('capture_buffered', 'capture_complete'):
            names += [f['name'] for f in e['data']['response']['files']]
assert names, 'no frames for that ordinal'
events = ('\n'.join(kept) + '\n').encode('utf-8')
(dst / 'events.jsonl').write_bytes(events)

m = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
plane = m['focus_positions'][ordinal]
m['focus_positions'] = [plane]
m['planned_planes'] = 1
m['planned_raws'] = m['pixel_shift_shots']
manifest = json.dumps(m, indent=2).encode('utf-8')
(dst / 'manifest.json').write_bytes(manifest)
shutil.copy2(src / 'result.json', dst / 'result.json')

copied = []
for n in names:
    for f in src.glob(n + '*'):
        shutil.copy2(f, dst / f.name)
        copied.append(f.name)

edited = {'events.jsonl': events, 'manifest.json': manifest}
receipts = []
for line in (src / 'transfer-receipts.jsonl').read_text(encoding='utf-8').splitlines():
    r = json.loads(line)
    name = r['logical_name']
    if name in edited:
        b = edited[name]
        r.update(sha256=hashlib.sha256(b).hexdigest(), bytes=len(b), storage_bytes=len(b), wire_bytes=len(b))
    elif name.startswith('frame-') and name not in names:
        continue
    receipts.append(json.dumps(r, separators=(',', ':')))
(dst / 'transfer-receipts.jsonl').write_text('\n'.join(receipts) + '\n', encoding='utf-8')
print('one plane', plane, 'ordinal', ordinal, 'frames', names, 'files', copied, 'events', len(kept), 'into', dst)
