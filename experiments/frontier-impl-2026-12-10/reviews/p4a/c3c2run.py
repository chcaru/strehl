"""Review of lane p4a: lane c3c2's group_placement (its `strehl stillness probe`, long = short = the group)
on chosen base groups of a capture, read only; one JSON per group in out/c3c2/<capture>/p<plane>.json.

  python c3c2run.py <capture> [plane ...]      (no planes: every base plane)
"""
import collections
import json
import pathlib
import subprocess
import sys

EXE = 'C:/strehl-scratch/impl/p4a-review/bin-c3c2/strehl.exe'
cap = pathlib.Path(sys.argv[1])
want = {int(p) for p in sys.argv[2:]}
groups = {}
for line in open(cap / 'events.jsonl', encoding='utf-8'):
    e = json.loads(line)
    d = e.get('data') or {}
    r = d.get('response') or {}
    fs = r.get('files')
    cr = (r.get('camera_reply') or {}).get('files') or []
    if not isinstance(fs, list) or len(fs) != 4 or not cr or 'ordinal' not in d:
        continue
    shutter = (d.get('exposure') or {}).get('shutter')
    groups.setdefault((d['ordinal'] + 1, shutter), (cr[0].get('group_id'), [f['name'] for f in fs]))
base = collections.Counter(s for _, s in groups).most_common(1)[0][0]
out = pathlib.Path('C:/strehl-scratch/impl/p4a-review/out/c3c2') / cap.name
out.mkdir(parents=True, exist_ok=True)
for (plane, shutter), (gid, names) in sorted(groups.items()):
    if shutter != base or (want and plane not in want):
        continue
    dst = out / ('p%d.json' % plane)
    if dst.exists():
        continue
    files = [str(cap / (n + '.straw')) if (cap / (n + '.straw')).exists() else str(cap / n) for n in names]
    rc = subprocess.run([EXE, 'stillness', 'probe', '--long', *files, '--short', *files, '--json', str(dst)],
                        capture_output=True, text=True).returncode
    p = json.load(open(dst))['long_placement'] if rc == 0 and dst.exists() else None
    print(plane, gid, 'exit', rc, '' if p is None else ' '.join(
        '(%+.3f, %+.3f) +- (%.3f, %.3f)' % (*m['offset'], *m['spread']) for m in p['members'][1:]), flush=True)
