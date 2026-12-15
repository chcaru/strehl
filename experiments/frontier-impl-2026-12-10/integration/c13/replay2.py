"""Lane frame-blur, round 5: replay finished captures through the capture checker (`strehl follow`), switch on or off.

  python r5_replay.py <strehl.exe> <out dir> <on|off> <tag>=<capture folder> [...] [--threads N]

Each replay: `strehl follow <capture> --interval-ms 50` with every STREHL_* / RAYON_* of the caller removed, a fresh
private STREHL_CACHE_DIR (the checker's plane journal, group journal and edge journal land there; the checker never
writes inside the capture folder), STREHL_FOLLOW_SMEAR=on for `on`, below-normal priority. The capture folder's
listing (names, sizes, modification times) is compared before and after. Kept per replay in <out dir>/<tag>/: the
checker's output (`stdout.txt`), its plane journal (`journal.jsonl`) and the cache's file list with SHA-256.
`--threads N` sets RAYON_NUM_THREADS (1 for the CPU-time figure).
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

exe, out, mode = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
args = sys.argv[4:]
threads = None
if '--threads' in args:
    i = args.index('--threads')
    threads = args[i + 1]
    args = args[:i] + args[i + 2:]


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).iterdir())]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


for spec in args:
    tag, folder = spec.split('=', 1)
    d = out / tag
    if d.exists():
        shutil.rmtree(d)
    cache = d / 'cache'
    cache.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['STREHL_CACHE_DIR'] = str(cache)
    if mode in ('on', 'off'):
        env['STREHL_FOLLOW_SMEAR'] = mode
    if threads:
        env['RAYON_NUM_THREADS'] = threads
    before = listing(folder)
    t0 = time.time()
    p = subprocess.run([exe, 'follow', folder, '--interval-ms', '50'], env=env, capture_output=True, text=True,
                       creationflags=0x00004000)
    wall = time.time() - t0
    (d / 'stdout.txt').write_text(p.stdout + p.stderr, encoding='utf-8')
    m = re.search(r'^journal\s+:\s+(.+?) \(', p.stdout, re.M)
    if m and pathlib.Path(m.group(1)).exists():
        shutil.copyfile(m.group(1), d / 'journal.jsonl')
    files = sorted(x for x in cache.rglob('*') if x.is_file())
    (d / 'cache-files.txt').write_text(''.join('%s\t%d\t%s\n' % (x.relative_to(cache), x.stat().st_size, sha(x))
                                               for x in files))
    shutil.rmtree(cache)
    same = before == listing(folder)
    moved = [l for l in p.stdout.splitlines() if l.startswith('moved')]
    lines = [json.loads(l) for l in open(d / 'journal.jsonl')] if (d / 'journal.jsonl').exists() else []
    sm = [l.get('smear_seconds') for l in lines if 'smear_seconds' in l]
    print('%-10s exit %d capture-unchanged %s planes %d smear-timed %d median smear %.3f s | %s' % (
        tag, p.returncode, same, len(lines), len(sm), sorted(sm)[len(sm) // 2] if sm else float('nan'),
        moved[-1] if moved else '-'), flush=True)
    with open(out / 'replays.txt', 'a', encoding='utf-8') as f:
        f.write('%s %s exit %d capture-unchanged %s planes %d wall %.0f s smear_seconds %s | %s\n' % (
            tag, mode, p.returncode, same, len(lines), wall, json.dumps(sm), moved[-1] if moved else '-'))
