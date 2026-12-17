"""Lane rig, night 9 (d8check.py with the night 9 paths): the owner's files after the session against before (rig-handover.md section 5).

    python d8check.py BEFORE.tsv AFTER.tsv

Prints every path added, removed or changed (size, modification time or SHA-256), then the D: listing against
`d-before.txt`, the PC's holds folder, and the Pi's holds.json against its copy (filecmp, not shallow).
"""
import os
import pathlib
import sys

import pi


def load(p):
    rows = {}
    for line in open(p, encoding='utf-8'):
        if line.strip():
            path, size, mtime, h = line.rstrip('\n').split('\t')
            rows[path] = (size, mtime, h)
    return rows


b, a = load(sys.argv[1]), load(sys.argv[2])
print('before', len(b), 'after', len(a))
for k in sorted(set(b) | set(a)):
    if k not in a:
        print('REMOVED', k)
    elif k not in b:
        print('ADDED', k)
    elif a[k] != b[k]:
        print('CHANGED', k, 'size', b[k][0], '->', a[k][0], 'sha', b[k][2][:16], '->', a[k][2][:16])
d0 = set(open('C:/strehl-scratch/impl/rig-night9/d-before.txt').read().split())
d1 = set(os.listdir('D:/StrehlCaptures'))
print('D: entries before', len(d0), 'after', len(d1), 'added', sorted(d1 - d0), 'removed', sorted(d0 - d1))
hd = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl' / 'holds'
print('PC holds folder files', len(list(hd.iterdir())) if hd.exists() else 'absent')
print('Pi holds.json', pi.run('import filecmp,hashlib\nprint(filecmp.cmp("/etc/strehl-capture/holds.json",'
                              '"/root/holds.json.owner-before-night9",shallow=False), hashlib.sha256(open('
                              '"/etc/strehl-capture/holds.json","rb").read()).hexdigest()[:16])', root=True))
