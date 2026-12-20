"""qf-restack: backup before the green-gold scarab (the root's brief of 2026-12-19 evening). For
each file: SHA-256 of the original; if a backup copy is already there, verify it by SHA-256; otherwise copy
(never move) and verify. Also writes listings (name, size, mtime) of the two projects' run folders and
capture folders, and of the published folder, for the after-checks.

    python -I backup2.py <out json>
"""
import hashlib
import json
import os
import pathlib
import shutil
import sys

B = pathlib.Path(r'C:\strehl-scratch\impl\restack\published-backup')
PICS = pathlib.Path(r'C:\Users\chris\Pictures\Strehl')
PUB = pathlib.Path(r'D:\edited\macro\insects')
ITEMS = {
    'green-gold-scarab': [PICS / 'strehl-1796517716087-30520-0' / 'master.tiff',
                          PICS / 'strehl-1796517716087-30520-0' / 'result.strehl-edits.json',
                          PUB / 'green-gold-scarab-result-HDR.avif', PUB / 'green-gold-scarab-result-Web.avif'],
}
LISTINGS = [PICS / 'strehl-1796517716087-30520-0', pathlib.Path(r'D:\StrehlCaptures\stack-1796516720085-650'), PUB,
            PICS]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


report = {'files': {}, 'listings': {}}
for subject, files in ITEMS.items():
    dest = B / subject
    dest.mkdir(parents=True, exist_ok=True)
    for src in files:
        h = sha(src)
        target = dest / src.name
        state = 'already there'
        if not target.exists():
            shutil.copy2(src, target)
            state = 'copied'
        h2 = sha(target)
        report['files'][str(src)] = {'bytes': src.stat().st_size, 'mtime_ns': src.stat().st_mtime_ns, 'sha256': h,
                                     'backup': str(target), 'state': state, 'verified': h == h2}
        print(subject, src.name, src.stat().st_size, h[:16], state, 'VERIFIED' if h == h2 else 'DIFFERS', flush=True)
for d in LISTINGS:
    report['listings'][str(d)] = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir())
                                  if p.is_file() or d == PICS]
pathlib.Path(sys.argv[1]).write_text(json.dumps(report, indent=1), encoding='utf-8')
print('written', sys.argv[1])
