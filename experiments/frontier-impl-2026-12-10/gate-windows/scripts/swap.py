"""Lane gate-windows, fifth review: the reviewer's case (reviews/gate-windows/pass5/swap.py) against the fix.

  python swap.py <first exe> <second exe> <tag>

Copies <first exe> to C:/strehl-scratch/impl/gate-windows/swap/<tag>/strehl.exe and renders case g under
windows-first from there into a fresh cache; 1.5 s in, renames the running file away and copies <second exe> to its
path (an in-place updater). Then renders <second exe> on the same cache (warm). Prints each master's SHA-256, the
build identities the cache's windows records carry, and the SHA-256 of both executables. With the identity read
through the handle opened at start, the records carry <first exe>'s hash and the second render re-measures (its
build is not the cache's); the stale case would carry <second exe>'s and let the second render read the first's
caches. GPU lock and queue, below-normal priority, quiet flag and Wow.exe honoured; masters deleted after hashing.
"""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
CAP = 'C:/strehl-scratch/impl/rig/caps/day2/stack-1797014497191-1156'
first, second, tag = sys.argv[1:4]
root = pathlib.Path('C:/strehl-scratch/impl/gate-windows/swap') / tag
if root.exists():
    shutil.rmtree(root)
root.mkdir(parents=True)
cache = root / 'cache'
cache.mkdir()
exe = root / 'strehl.exe'
shutil.copy2(first, exe)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def env_for(out):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic',
        'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
        'STREHL_CACHE_DIR': str(cache), 'STREHL_PIXEL_SHIFT_OFFSETS': 'windows-first',
    })
    return env


def render(run_exe, name, swap_to=None):
    out = root / name
    out.mkdir()
    m = out / 'master.tiff'
    cmd = [str(run_exe), 'stack', CAP, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(m)]
    note = ''
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as f:
        p = subprocess.Popen(cmd, env=env_for(out), stdout=f, stderr=subprocess.STDOUT, creationflags=0x00004000)
        if swap_to is not None:
            time.sleep(1.5)
            try:
                os.replace(exe, root / 'old.exe')
                shutil.copy2(swap_to, exe)
                note = 'swapped at 1.5 s'
            except OSError as e:
                note = 'swap failed: %s' % e
        rc = p.wait()
    digest = sha(m) if m.exists() else None
    m.unlink(missing_ok=True)
    (out / 'result.tiff').unlink(missing_ok=True)
    return rc, digest, note, (out / 'log.txt').read_text(encoding='utf-8', errors='replace')


while QUIET.exists() or 'wow.exe' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower():
    time.sleep(30)
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-gw.txt')
ticket.write_text('gw swap %s\n' % tag)
held = False
try:
    while True:
        older = any(t.name < ticket.name and time.time() - t.stat().st_mtime < 1200 for t in QUEUE.iterdir())
        if not older:
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(15)
    (LOCK / 'owner.txt').write_text('gw swap %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    rc1, m1, note, log1 = render(exe, 'first', swap_to=second)
    records = sorted(set(re.findall(r'build ([0-9a-f]{64})', ''.join(
        p.read_text(encoding='utf-8', errors='replace') for p in cache.rglob('*.jsonl')))))
    rc2, m2, _, log2 = render(pathlib.Path(second), 'second')
finally:
    ticket.unlink(missing_ok=True)
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()
print('first exe  ', sha(first), pathlib.Path(first).name)
print('second exe ', sha(second), pathlib.Path(second).name)
print('first render  exit %s master %s (%s)' % (rc1, m1, note))
print('cache windows records carry build(s):', records)
print('second render exit %s master %s' % (rc2, m2))
for name, log in (('first', log1), ('second', log2)):
    keep = [l for l in log.splitlines() if re.search(r'KEPT|group journal|member-1 plan of this|kept from an earlier|'
                                                      r'CA refinement   :', l)]
    print('--- %s render, cache lines:' % name)
    for l in keep[:8]:
        print('   ', l[:200])
