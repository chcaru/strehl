"""qf-restack, green-gold scarab run of 2026-12-20: scratch copies of the three settings files the lane may
open, with SHA-256; names, sizes and times of the other files under %LOCALAPPDATA%\\strehl (never their contents).

    python -I snap4.py <out folder>
"""
import hashlib
import os
import pathlib
import shutil
import sys
import time

L = pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl'
out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


for n in ('projects.json', 'develop-presets.json', 'export-presets.json'):
    shutil.copy2(L / n, out / n)
    print(n, (out / n).stat().st_size, sha(out / n), 'equal' if sha(L / n) == sha(out / n) else 'DIFFERS')
with open(out / 'listing.txt', 'w', encoding='utf-8') as f:
    for p in sorted(L.iterdir()):
        if p.is_file():
            f.write('%s\t%d\t%s\n' % (p.name, p.stat().st_size,
                                      time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(p.stat().st_mtime))))
    w = L / 'warpmaps' / 'optical-cutoffs.json'
    f.write('warpmaps/optical-cutoffs.json\t%d\t%s\n' % (w.stat().st_size, time.strftime(
        '%Y-%m-%d %H:%M:%S', time.localtime(w.stat().st_mtime))))
print('listing written')
