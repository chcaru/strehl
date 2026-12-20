"""Candidate 21 install (rig-day12 as the install agent): read-only checks under the root's sheet of 2026-12-19.
Opens no key-bearing file: capture.json, holds.json, hold-programs and the receiver's folder by name, size and
time only; under %LOCALAPPDATA%\\strehl only develop-presets.json, export-presets.json and projects.json hashed.

    python -I inst21.py package DIR               SHA-256 of Strehl.exe and strehl-cli.exe in DIR
    python -I inst21.py owner OUT.tsv             the owner's files as above
    python -I inst21.py build DIR ID              whether the bytes of DIR's Strehl.exe and strehl-cli.exe hold ID
                                                  (no program is run)
"""
import hashlib
import os
import pathlib
import sys

L = pathlib.Path(os.environ['LOCALAPPDATA'])
HASHABLE = {'develop-presets.json', 'export-presets.json', 'projects.json'}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def package(d):
    for n in ('Strehl.exe', 'strehl-cli.exe'):
        print(n, sha(pathlib.Path(d) / n))


def owner(out):
    rows = []
    for d in (L / 'strehl', L / 'StrehlCaptureReceiver'):
        for dp, dns, fns in os.walk(d):
            dns[:] = [x for x in dns if x.lower() not in ('warpmaps', 'cache', 'logs')]
            for fn in sorted(fns):
                p = pathlib.Path(dp) / fn
                st = p.stat()
                rel = p.relative_to(L)
                h = sha(p) if (p.parent == L / 'strehl' and fn in HASHABLE) else 'name-size-time'
                rows.append('%s\t%s\t%d\t%d' % (rel, h, st.st_size, st.st_mtime_ns))
    holds = L / 'Strehl' / 'holds'
    rows.append('Strehl/holds entries\t%s' % (sorted(os.listdir(holds)) if holds.exists() else 'missing'))
    pathlib.Path(out).write_text('\n'.join(sorted(rows)) + '\n', encoding='utf-8')
    print(len(rows), 'rows')


def build(d, ident):
    needle = ident.encode()
    for n in ('Strehl.exe', 'strehl-cli.exe'):
        data = (pathlib.Path(d) / n).read_bytes()
        print(n, 'holds', ident, ':', needle in data)


if __name__ == '__main__':
    op, a = sys.argv[1], sys.argv[2:]
    {'package': lambda: package(*a), 'owner': lambda: owner(*a), 'build': lambda: build(*a)}[op]()
