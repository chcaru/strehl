"""Candidate 20 install (rig-day12 as the install agent): read-only checks. Never prints a key or an address.

    python -I inst20.py receipt DIR RECEIPT          every file of DIR against RECEIPT (path, bytes, SHA-256)
    python -I inst20.py hashes DIR_A DIR_B           two folders equal file for file by SHA-256
    python -I inst20.py owner OUT.tsv                the owner's files: SHA-256 where the round's rule allows,
                                                     name, size and time only for capture.json, holds.json,
                                                     hold-programs and the receiver's folder; the D: listing
    python -I inst20.py procs                        Strehl processes: pid, start time, path, the arguments'
                                                     shape (flags only)
"""
import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys

L = pathlib.Path(os.environ['LOCALAPPDATA'])


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def receipt(d, r):
    d = pathlib.Path(d)
    rec = json.loads(pathlib.Path(r).read_text(encoding='utf-8'))
    ok = 0
    for f in rec['files']:
        p = d / f['path']
        got = (p.stat().st_size, sha(p)) if p.exists() else None
        same = got == (f['bytes'], f['sha256'])
        ok += same
        print('%-24s %s %s' % (f['path'], 'equal' if same else 'DIFFERS', (got[1][:16] if got else 'missing')))
    extra = sorted(x.name for x in d.iterdir() if x.is_file() and x.name not in {f['path'] for f in rec['files']})
    print('build', rec['build_id'], '| %d of %d equal' % (ok, len(rec['files'])), '| files not in the receipt:', extra,
          '| folders:', sorted(x.name for x in d.iterdir() if x.is_dir()))
    if (d / 'desktop-package.json').exists():
        print('receipt in the folder equal to the given one:', sha(d / 'desktop-package.json') == sha(r))


def hashes(a, b):
    a, b = pathlib.Path(a), pathlib.Path(b)
    fa = {str(p.relative_to(a)): sha(p) for p in a.rglob('*') if p.is_file()}
    fb = {str(p.relative_to(b)): sha(p) for p in b.rglob('*') if p.is_file()}
    print('files', len(fa), len(fb), 'equal' if fa == fb else 'DIFFER',
          [k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)][:10])


NAMES_ONLY = ('capture.json', 'holds.json')


def owner(out):
    s = L / 'strehl'
    files = [s / n for n in (
        'activities.json', 'capture-lens-memory.json', 'capture.json', 'depth-signatures.json', 'develop-presets.json',
        'export-presets.json', 'holds.json', 'projects.json', 'studio.json', 'warpmaps/optical-cutoffs.json',
        'warpmaps/optical-restore-choices.json', 'workspace.json')]
    rows = []
    for p in files:
        if not p.exists():
            rows.append('%s\tmissing' % p.name)
            continue
        st = p.stat()
        h = 'name-size-time' if p.name in NAMES_ONLY else sha(p)
        rows.append('%s\t%s\t%d\t%d' % (p.relative_to(s), h, st.st_size, st.st_mtime_ns))
    for d in (s / 'hold-programs', L / 'StrehlCaptureReceiver'):
        for p in sorted(d.iterdir()) if d.exists() else []:
            if p.is_file():
                st = p.stat()
                rows.append('%s/%s\tname-size-time\t%d\t%d' % (d.name, p.name, st.st_size, st.st_mtime_ns))
    holds = L / 'Strehl' / 'holds'
    rows.append('Strehl/holds entries\t%s' % (sorted(os.listdir(holds)) if holds.exists() else 'missing'))
    rows.append('Strehl/logs exists\t%s' % (L / 'Strehl' / 'logs').exists())
    top = sorted('%s|%d' % (e.name, e.stat().st_mtime_ns) for e in os.scandir('D:/StrehlCaptures'))
    rows.append('D:/StrehlCaptures top entries\t%d\t%s' % (len(top), hashlib.sha256('\n'.join(top).encode()).hexdigest()))
    pathlib.Path(out).write_text('\n'.join(rows) + '\n', encoding='utf-8')
    print('\n'.join(r[:150] for r in rows))


def procs():
    ps = ('Get-CimInstance Win32_Process | Where-Object { $_.Name -eq "Strehl.exe" -or $_.Name -eq "strehl-cli.exe" } | '
          'ForEach-Object { "{0}`t{1}`t{2}`t{3}" -f $_.ProcessId, $_.CreationDate.ToString("s"), $_.ExecutablePath, $_.CommandLine }')
    r = subprocess.run(['pwsh', '-NoProfile', '-Command', ps], capture_output=True, text=True, timeout=60)
    home = str(pathlib.Path.home())
    for line in r.stdout.splitlines():
        f = line.split('\t')
        if len(f) < 4:
            continue
        flags = [a for a in f[3].split() if a.startswith('--')]
        print(f[0], f[1], f[2].replace(home, '~'), flags)


if __name__ == '__main__':
    op, a = sys.argv[1], sys.argv[2:]
    {'receipt': lambda: receipt(*a), 'hashes': lambda: hashes(*a), 'owner': lambda: owner(*a), 'procs': procs}[op]()
