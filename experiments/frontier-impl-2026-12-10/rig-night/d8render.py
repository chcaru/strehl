"""Lane rig, day 8 (n7render.py with the scratch moved to rig-day8) (copied from lane restore-short's render.py; scratch, ticket name and result kept changed): one strehl render under the desktop's default render settings (from lane restore-gear's and
lane expose-long's render.py).

  python -I render.py <tag> <exe> <capture> [KEY=VALUE ...]

Every STREHL_* / RAYON_* of the caller is removed; then the desktop's environment for a four-shot capture with every
RenderSettings field at its default (as restore-gear/scripts/render.py); a fresh private STREHL_CACHE_DIR per render
(warp map, group journal, cutoff store and choices land there, never in the capture and never in the owner's cache);
then the KEY=VALUE arms.

Arm words (not passed to strehl):
- STORE_IN=<file>: copied into the fresh cache as optical-cutoffs.json before the render.
- CHOICES_IN=<file>: copied in as optical-restore-choices.json.
  What the render leaves is copied to <out>/store-after.json and <out>/choices-after.json. The cache is deleted after.
- KEEP_MASTER=1 keeps master.tiff (default: deleted after hashing).

Before taking the GPU lock: waits while quiet.flag exists, while Wow.exe runs (the owner is playing), while an older
queue ticket waits, and while free physical memory is under 35 GB (30 GB for a CPU-fold render, which only small
stacks may run), polling every 30 s. Below-normal priority. The capture folder's listing (names, sizes, modification
times) is compared before and after.

Outputs in C:/strehl-scratch/impl/rig-day8/render/out/<tag>/ (result.tiff kept for crops): log.txt, sha256.txt, store-after.json.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/rig-day8/render')

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = []
store_in = None
choices_in = None
keep = False
ignore_quiet = False
min_free_word = None
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    if k == 'STORE_IN':
        store_in = pathlib.Path(v)
    elif k == 'CHOICES_IN':
        choices_in = pathlib.Path(v)
    elif k == 'KEEP_MASTER':
        keep = v == '1'
    elif k == 'IGNORE_QUIET':
        ignore_quiet = v == '1'   # day 8: the root's quiet flag is set for this lane's arms; its renders are part of them
    elif k == 'MIN_FREE':
        min_free_word = float(v)   # night 7: an explicit floor for this render, stated in the record
    else:
        envs.append((k, v))

out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
# After night 7: the render's cache, store and maps must be scratch (scratchguard.py); an arm word may not move them.
import scratchguard as G  # noqa: E402
try:
    G.check('render output folder', out)
    G.check('render cache', cache)
    if any(k.upper() in ('STREHL_CACHE_DIR', 'LOCALAPPDATA') for k, _ in envs):
        raise G.Refused('REFUSED: an arm word may not set STREHL_CACHE_DIR or LOCALAPPDATA')
except G.Refused as e:
    print(e, flush=True)
    sys.exit(2)
if store_in is not None:
    shutil.copyfile(store_in, cache / 'optical-cutoffs.json')
if choices_in is not None:
    shutil.copyfile(choices_in, cache / 'optical-restore-choices.json')
(out / 'store-after.json').unlink(missing_ok=True)
(out / 'choices-after.json').unlink(missing_ok=True)


def listing(d):
    rows = []
    for p in sorted(pathlib.Path(d).rglob('*')):
        st = p.stat()
        rows.append((str(p.relative_to(d)), st.st_size, st.st_mtime_ns))
    return rows


def free_gb():
    # night 7: available memory (free plus the reclaimable standby cache), not FreePhysicalMemory, which a large
    # capture move fills with cache
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '[int]((Get-Counter \'\\Memory\\Available KBytes\').CounterSamples[0].CookedValue)'],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip()) / 1024 / 1024
    except ValueError:
        return 0.0


def wow_running():
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe', '/NH'], capture_output=True, text=True)
    return 'Wow.exe' in r.stdout


env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
})
for k, v in envs:
    env[k] = v
cpu = env.get('STREHL_GPU_FOLD') == 'off'
min_free = 30.0 if cpu else 35.0
if min_free_word is not None:
    min_free = min_free_word
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)]

before = listing(capture)
held = False
rc = -1
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-rig-day8.txt')
ticket.write_text('rig-day8 %s\n' % tag)


def older_waiting():
    now = time.time()
    for t in QUEUE.iterdir():
        try:
            if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                return True
        except FileNotFoundError:
            pass
    return False


try:
    while True:
        if not older_waiting() and (ignore_quiet or not QUIET.exists()) and not wow_running():
            try:
                LOCK.mkdir()
                held = True
            except FileExistsError:
                held = False
            if held:
                fg = free_gb()
                if fg >= min_free:
                    break
                print('%s free %.1f GB under %.0f; waiting' % (tag, fg, min_free), flush=True)
                LOCK.rmdir()
                held = False
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('rig-day8 %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s store_in: %s choices_in: %s exe: %s start: %s free_gb: %.1f\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), store_in, choices_in, exe,
            time.strftime('%Y-%m-%d %H:%M:%S'), free_gb()))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        rc = p.wait()
        log.write('\nexit %d\n' % rc)
finally:
    ticket.unlink(missing_ok=True)
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


after = listing(capture)
same = before == after
digest = sha(master) if master.exists() else None
if (cache / 'optical-cutoffs.json').exists():
    shutil.copyfile(cache / 'optical-cutoffs.json', out / 'store-after.json')
if (cache / 'optical-restore-choices.json').exists():
    shutil.copyfile(cache / 'optical-restore-choices.json', out / 'choices-after.json')
print(tag, 'exit', rc, 'master', digest, 'capture-unchanged', same, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\ncapture-unchanged %s\n' % (digest, rc, same))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s %s exit %d master %s capture-unchanged %s env %s store_in %s choices_in %s exe %s capture %s\n' % (
        time.strftime('%Y-%m-%d %H:%M:%S'), tag, rc, digest, same, ' '.join('%s=%s' % kv for kv in envs),
        store_in, choices_in, pathlib.Path(exe).name, capture))
if not keep:
    master.unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
sys.exit(rc)
