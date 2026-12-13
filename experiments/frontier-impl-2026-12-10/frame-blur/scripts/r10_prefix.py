"""Lane frame-blur, round 10: a short capture made from the first N groups of a kept one, by hard links.

  python r10_prefix.py <capture folder> <N> <out parent>

Writes <out parent>/<capture folder name>/ holding: the capture's events with every `capture_buffered` /
`capture_complete` event of a plane over N left out (each other event kept), its receipts for the kept files only,
its `manifest.json` and `result.json` copied, and a hard link (no data copied) to each kept frame. The source capture
is only read; its listing is compared before and after. What a capture stopped after N planes would hold, for the
checker's short-stack rule on real frames.
"""
import json
import os
import pathlib
import shutil
import sys

src, n, parent = pathlib.Path(sys.argv[1]), int(sys.argv[2]), pathlib.Path(sys.argv[3])


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir())]


before = listing(src)
dst = parent / src.name
if dst.exists():
    raise SystemExit('%s exists' % dst)
dst.mkdir(parents=True)
kept = set()
out = []
for line in (src / 'events.jsonl').open(encoding='utf-8'):
    e = json.loads(line)
    files = (e.get('data') or {}).get('response', {}).get('files') if isinstance(e.get('data'), dict) else None
    if e['event'] in ('capture_buffered', 'capture_complete') and files:
        if any(f.get('plane', 0) > n for f in files):
            continue
        kept.update(f['name'] for f in files)
    out.append(line if line.endswith('\n') else line + '\n')
(dst / 'events.jsonl').write_text(''.join(out), encoding='utf-8')
rec = [l for l in (src / 'transfer-receipts.jsonl').open(encoding='utf-8')
       if json.loads(l).get('logical_name') in kept]
(dst / 'transfer-receipts.jsonl').write_text(''.join(rec), encoding='utf-8')
for name in ('manifest.json', 'result.json'):
    shutil.copyfile(src / name, dst / name)
linked = 0
for name in sorted(kept):
    for cand in (name + '.straw', name):
        if (src / cand).exists():
            os.link(src / cand, dst / cand)
            linked += 1
            break
print('kept %d files, %d linked, %d receipts; source unchanged: %s' % (len(kept), linked, len(rec),
                                                                       before == listing(src)))
