"""Lane rig-night3 (candidate 2): one render with the INSTALLED build, the desktop's default render settings and the
product's DEFAULT cache (%LOCALAPPDATA%\\strehl\\warpmaps), so the restoration store the owner's renders read is the one
written. Adapted from lane restore-gear's scripts/render.py: the same environment, GPU lock, listing check and
below-normal priority; the private cache, STORE_IN and CHOICES_IN removed. Outputs to C:/strehl-scratch/impl/rig-night3/seed/<tag>.

  python seed.py <tag> <capture>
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
SCR = pathlib.Path('C:/strehl-scratch/impl/rig-night3/seed')

tag, capture = sys.argv[1], sys.argv[2]
exe = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Strehl', 'strehl-cli.exe')
envs = []
store_in = None
choices_in = None
keep = False
for kv in sys.argv[3:]:
    k, v = kv.split('=', 1)
    if k == 'STORE_IN':
        store_in = pathlib.Path(v)
    elif k == 'CHOICES_IN':
        choices_in = pathlib.Path(v)
    elif k == 'KEEP_MASTER':
        keep = v == '1'
    else:
        envs.append((k, v))

out = SCR / tag
out.mkdir(parents=True, exist_ok=True)
cache = pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl' / 'warpmaps'   # the product's default cache, on purpose
assert store_in is None and choices_in is None
(out / 'store-after.json').unlink(missing_ok=True)
(out / 'choices-after.json').unlink(missing_ok=True)


def listing(d):
    rows = []
    for p in sorted(pathlib.Path(d).rglob('*')):
        st = p.stat()
        rows.append((str(p.relative_to(d)), st.st_size, st.st_mtime_ns))
    return rows


def wow_running():
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe', '/NH'], capture_output=True, text=True)
    return 'Wow.exe' in r.stdout


while QUIET.exists():
    print('quiet.flag present; waiting', flush=True)
    time.sleep(60)

wow = wow_running()
env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'STREHL_TIFF_COMPRESS': 'deflate',
})
for k, v in envs:
    env[k] = v
if wow:
    env['STREHL_GPU_FOLD'] = 'off'
    env['STREHL_RESTORE_DEVICE'] = 'off'
cpu_only = env.get('STREHL_GPU_FOLD') == 'off' and env.get('STREHL_RESTORE_DEVICE') == 'off'
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)]

before = listing(capture)
held = False
ticket = None
rc = -1
try:
    if not cpu_only:
        QUEUE.mkdir(parents=True, exist_ok=True)
        ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-n3.txt')
        ticket.write_text('rig-night3 %s\n' % tag)

        def older_waiting():
            now = time.time()
            for t in QUEUE.iterdir():
                try:
                    if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                        return True
                except FileNotFoundError:
                    pass
            return False

        while True:
            if not older_waiting() and not QUIET.exists():
                try:
                    LOCK.mkdir()
                    held = True
                    break
                except FileExistsError:
                    pass
            time.sleep(30)
        (LOCK / 'owner.txt').write_text('rig-night3 %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
        ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s store_in: %s choices_in: %s wow: %s exe: %s start: %s\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), store_in, choices_in, wow, exe,
            time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        rc = p.wait()
        log.write('\nexit %d\n' % rc)
finally:
    if ticket is not None:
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
print(tag, 'exit', rc, 'master', digest, 'capture-unchanged', same, 'wow', wow, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\ncapture-unchanged %s\nwow %s\n' % (digest, rc, same, wow))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s exit %d master %s capture-unchanged %s wow %s env %s store_in %s choices_in %s\n' % (
        tag, rc, digest, same, wow, ' '.join('%s=%s' % kv for kv in envs), store_in, choices_in))
(out / 'result.tiff').unlink(missing_ok=True)
if not keep:
    master.unlink(missing_ok=True)
sys.exit(rc)
