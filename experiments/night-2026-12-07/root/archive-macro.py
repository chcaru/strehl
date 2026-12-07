"""Owner option (b), 2026-12-07: archive the uncompressed (> 50 MB) ARWs under D:\\personal\\macro
losslessly as <name>.ARW.straw beside them, and delete each original only after the archive's
verify reproduces the original's SHA-256 and size. coffee-bean is never touched. Resumable: an
ARW whose archive already exists and verifies is just deleted; one whose archive is bad is redone.
Log: one JSON line per file."""
import concurrent.futures as cf
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time

TOOL = os.path.expandvars(r'%LOCALAPPDATA%\StrehlCaptureReceiver\strehl-raw-archive.exe')
ROOT = pathlib.Path(r'D:\personal\macro')
FOLDERS = ['couch-fibers-cpl', 'dry-erase-marker-head-cpl', r'flat-fields\flat-fields',
           r'flat-fields\subject-focus-sweep-no-cpl', r'flat-fields\subject-focus-sweep-with-cpl',
           'flat-on-ruler-cpl', 'highly-angled-ruler-mm-cpl', 'tweezers-cpl']
LOG = pathlib.Path(r'C:\strehl-scratch\night\root\archive-log.jsonl')
DRY = '--dry' in sys.argv


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(8 << 20), b''):
            h.update(b)
    return h.hexdigest()


def verify(straw):
    r = subprocess.run([TOOL, 'verify', str(straw)], capture_output=True, text=True)
    m = re.search(r'Verified (\d+) bytes SHA-256 ([0-9a-f]{64})', r.stdout)
    return (r.returncode, int(m.group(1)) if m else None, m.group(2) if m else None)


def one(arw):
    straw = arw.with_name(arw.name + '.straw')
    rec = {'arw': str(arw), 'bytes': arw.stat().st_size}
    digest = sha(arw)
    rec['sha256'] = digest
    if straw.exists():
        code, n, d = verify(straw)
        if not (code == 0 and n == rec['bytes'] and d == digest):
            if DRY:
                return dict(rec, action='would-redo')
            straw.unlink()
    if not straw.exists():
        if DRY:
            return dict(rec, action='would-pack')
        r = subprocess.run([TOOL, 'pack', str(arw), str(straw)], capture_output=True, text=True)
        if r.returncode != 0:
            return dict(rec, action='pack-failed', err=(r.stdout + r.stderr)[-400:])
    code, n, d = verify(straw)
    if not (code == 0 and n == rec['bytes'] and d == digest):
        straw.unlink(missing_ok=True)
        return dict(rec, action='verify-failed', code=code, n=n, d=d)
    st = arw.stat()
    os.utime(straw, (st.st_atime, st.st_mtime))
    rec['straw_bytes'] = straw.stat().st_size
    if DRY:
        return dict(rec, action='would-delete')
    arw.unlink()
    return dict(rec, action='archived')


def main():
    files = []
    for f in FOLDERS:
        d = ROOT / f
        assert d.is_dir(), d
        assert 'coffee-bean' not in str(d)
        files += sorted(p for p in d.iterdir() if p.suffix.upper() == '.ARW' and p.stat().st_size > 50 << 20)
    print(len(files), 'files', sum(p.stat().st_size for p in files) / 2**30, 'GiB', flush=True)
    t = time.time()
    counts = {}
    with LOG.open('a', encoding='utf-8') as log, cf.ThreadPoolExecutor(4) as ex:
        for i, rec in enumerate(ex.map(one, files)):
            counts[rec['action']] = counts.get(rec['action'], 0) + 1
            log.write(json.dumps(rec) + '\n')
            log.flush()
            if i % 100 == 0:
                print(i, counts, '%.0f s' % (time.time() - t), flush=True)
    print('done', counts, '%.0f s' % (time.time() - t), flush=True)


main()
