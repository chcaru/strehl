"""qf-restack: backup before the dragonfly and the butterfly (the root's brief of 2026-12-19 afternoon). For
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
    'dragonfly': [PICS / 'strehl-1795715293316-42828-0' / 'master.tiff',
                  PICS / 'strehl-1795715293316-42828-0' / 'result.strehl-edits.json',
                  PUB / 'dragonfly-result-HDR.avif', PUB / 'dragonfly-result-Web.avif'],
    'butterfly': [PICS / 'strehl-1796662060204-26336-0' / 'master.tiff',
                  PICS / 'strehl-1796662060204-26336-0' / 'result.strehl-edits.json',
                  PUB / 'butterfly-result-HDR-2.avif', PUB / 'stack-1796648455445-2293-result-Web.avif',
                  # the butterfly's earlier exports (12-06, the other capture's run), kept as well
                  PUB / 'butterfly-result-HDR.avif', PUB / 'butterfly-result-Web.avif'],
}
LISTINGS = [PICS / 'strehl-1795715293316-42828-0', PICS / 'strehl-1796662060204-26336-0',
            pathlib.Path(r'D:\StrehlCaptures\stack-1795713444768-14989'),
            pathlib.Path(r'D:\StrehlCaptures\stack-1796648455445-2293'), PUB, PICS]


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
