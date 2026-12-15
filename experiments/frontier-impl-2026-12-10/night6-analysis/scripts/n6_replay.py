"""Night 6 analysis: replay finished captures through the packaged checker (`strehl-cli follow`).

  python n6_replay.py <strehl-cli.exe> <out dir> <on|off|auto> <tag>=<capture folder> [...]

The frame-blur lane's r5_replay.py, with one addition: STREHL_WARPMAP points into the replay's own scratch folder,
so no alignment map can land beside a capture. Each replay: every STREHL_* / RAYON_* of the caller removed, a fresh
private STREHL_CACHE_DIR, STREHL_FOLLOW_SMEAR set to the mode (`auto` leaves it unset), below-normal priority. The
capture folder's listing (names, sizes, modification times) is compared before and after. Kept per replay in
<out dir>/<tag>/: the checker's output (`stdout.txt`) and its plane journal (`journal.jsonl`); the cache is deleted.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

exe, out, mode = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).iterdir())]


ver = subprocess.run([exe, '--version'], capture_output=True, text=True).stdout.strip()
print('checker', ver, flush=True)
for spec in sys.argv[4:]:
    tag, folder = spec.split('=', 1)
    d = out / tag
    if d.exists():
        shutil.rmtree(d)
    cache = d / 'cache'
    cache.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['STREHL_CACHE_DIR'] = str(cache)
    env['STREHL_WARPMAP'] = str(cache / 'warpmap.bin')
    if mode in ('on', 'off'):
        env['STREHL_FOLLOW_SMEAR'] = mode
    before = listing(folder)
    p = subprocess.run([exe, 'follow', folder, '--interval-ms', '50'], env=env, capture_output=True, text=True,
                       creationflags=0x00004000)
    (d / 'stdout.txt').write_text(p.stdout + p.stderr, encoding='utf-8')
    m = re.search(r'^journal\s+:\s+(.+?) \(', p.stdout, re.M)
    if m and pathlib.Path(m.group(1)).exists():
        shutil.copyfile(m.group(1), d / 'journal.jsonl')
    shutil.rmtree(cache)
    same = before == listing(folder)
    moved = [l for l in p.stdout.splitlines() if l.startswith('moved')]
    nlines = sum(1 for _ in open(d / 'journal.jsonl')) if (d / 'journal.jsonl').exists() else 0
    line = '%s %s exit %d capture-unchanged %s planes %d | %s' % (tag, mode, p.returncode, same, nlines,
                                                                   moved[-1] if moved else '-')
    print(line, flush=True)
    with open(out / 'replays.txt', 'a', encoding='utf-8') as f:
        f.write(ver + ' | ' + line + '\n')
