"""Candidate 19 install (a copy of c17/owner-files.py with the receiver's run lists added). Candidate 17 install: hash the owner's files (the 21 entries of the candidate 15 and 16 installs), read only.

  python -I owner-files.py <out.tsv>

Each file: SHA-256, size and write time. D:\\StrehlCaptures: a digest of its listing (every path, size and write
time under it), not of the files' contents. A missing entry is written as missing.
"""
import hashlib
import os
import pathlib
import sys

L = pathlib.Path(os.environ['LOCALAPPDATA'])
S = L / 'strehl'
FILES = [S / n for n in (
    'activities.json', 'capture-lens-memory.json', 'capture.json', 'depth-signatures.json', 'develop-presets.json',
    'export-presets.json', 'hold-programs/heating-hold.log', 'hold-programs/heating-hold.py',
    'hold-programs/t6-heat-target.py', 'holds.json', 'projects.json', 'projects.pre-fb-20261121.json',
    'projects.pre-g-20261121.json', 'projects.pre-studio2-20261121.json', 'projects.v1-backup-1795302244.json',
    'studio.json', 'warpmaps/optical-cutoffs.json', 'warpmaps/optical-restore-choices.json', 'workspace.json')]
FILES.append(L / 'StrehlCaptureReceiver' / 'receiver.json')
# Candidate 19: the receiver's run lists and its settings beside them, too (the root's list).
FILES += [L / 'StrehlCaptureReceiver' / n for n in ('receiver.runs.json', 'receiver.stored-sizes.json', 'native-desktop.json')]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


rows = []
for p in FILES:
    if p.exists():
        st = p.stat()
        rows.append(f'{p}\t{sha(p)}\t{st.st_size}\t{st.st_mtime_ns}')
    else:
        rows.append(f'{p}\tmissing')
listing = hashlib.sha256()
count = 0
for root, dirs, files in os.walk('D:/StrehlCaptures'):
    dirs.sort()
    for n in sorted(files):
        p = os.path.join(root, n)
        st = os.stat(p)
        listing.update(f'{p}|{st.st_size}|{st.st_mtime_ns}\n'.encode('utf-8', 'surrogateescape'))
        count += 1
rows.append(f'D:\\StrehlCaptures listing\t{listing.hexdigest()}\t{count} files')
holds = L / 'Strehl' / 'holds'
rows.append(f'{holds} entries\t{sorted(os.listdir(holds)) if holds.exists() else "missing"}')
pathlib.Path(sys.argv[1]).write_text('\n'.join(rows) + '\n', encoding='utf-8')
print('\n'.join(r.split('\t')[0][-60:] + '\t' + '\t'.join(r.split('\t')[1:])[:90] for r in rows))
