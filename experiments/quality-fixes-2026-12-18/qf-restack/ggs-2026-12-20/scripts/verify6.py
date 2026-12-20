"""qf-restack, green-gold scarab of 2026-12-20: after the run. Listings against the snapshot (backup-check.json of
state-before4), the published folder against pub-before-ggs.txt, the new exports' facts.

    python -I verify6.py
"""
import hashlib
import json
import os
import pathlib
import time

L = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack\live')
snap = json.loads((L / 'state-before4' / 'backup-check.json').read_text(encoding='utf-8'))
PICS = pathlib.Path(r'C:\Users\chris\Pictures\Strehl')
PUB = pathlib.Path(r'D:\edited\macro\insects')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


for d, before in snap['listings'].items():
    dd = pathlib.Path(d)
    now = [[p.name, p.stat().st_size, p.stat().st_mtime_ns] for p in sorted(dd.iterdir()) if p.is_file() or dd == PICS]
    before = [list(x) for x in before]
    if dd == PICS:
        added = sorted(set(x[0] for x in now) - set(x[0] for x in before))
        removed = sorted(set(x[0] for x in before) - set(x[0] for x in now))
        print('%s: added %s removed %s' % (d, added, removed))
    elif dd == PUB:
        bn = {x[0]: x for x in before}
        changed = [x[0] for x in now if x[0] in bn and x != bn[x[0]]]
        added = [x for x in now if x[0] not in bn]
        removed = [n for n in bn if n not in [x[0] for x in now]]
        print('%s: changed %s removed %s added %s' % (d, changed, removed, added))
    else:
        print('%s: %s' % (d, 'EQUAL to the snapshot' if now == before else 'DIFFERS'))
for src, r in snap['files'].items():
    p = pathlib.Path(src)
    print('original %s still %s' % (p.name, 'equal' if sha(p) == r['sha256'] else 'CHANGED'))
w = pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl' / 'warpmaps' / 'optical-cutoffs.json'
print('fit store time', time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(w.stat().st_mtime)), 'size', w.stat().st_size)
for n in ('green-gold-scarab-result-HDR (2).avif', 'green-gold-scarab-result-Web (2).avif'):
    p = PUB / n
    if p.exists():
        print('new %s %d %s %s' % (n, p.stat().st_size,
                                    time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(p.stat().st_mtime)), sha(p)))
    else:
        print('new %s MISSING' % n)
