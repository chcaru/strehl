"""Lane step-thin: one strehl render of an arm, as the owner's desktop renders it, then the measurement extracts.

  python render.py <tag> <exe> <capture> <roi y0,x0,h,w> [KEY=VALUE ...]

The review of expose-long's render.py with this lane's paths. Every STREHL_* / RAYON_* of the caller is removed;
then the desktop's environment for a four-shot capture with the owner's saved RenderSettings (projects.json: every
field at its default; crates/strehl-ui/src/jobs.rs render_command); a fresh private STREHL_CACHE_DIR per render
holding a copy of the owner's store (optical-cutoffs.json, optical-restore-choices.json, seeded once from
%LOCALAPPDATA%/strehl/warpmaps into C:/strehl-scratch/impl/step-thin/seed); then the KEY=VALUE arms.
Command: stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff (as the desktop).

Waits while quiet.flag exists, while a game runs (Wow*.exe) and while free physical memory is under 35 GB before
taking the GPU lock (and while an older queue ticket waits); below-normal priority; the capture folder's listing is
compared before and after.

After the render (exit 0): master.tiff and result.tiff hashed; extracts written (extract.py): roi.npy (the linear
master's RGB inside the ROI, float16), web.npy (the whole linear master resized to the Web preset's 2546 px long
edge, Mitchell in linear light, float16), result-roi.png (the product's own display rendering inside the ROI, 8 bit);
then master.tiff and result.tiff are deleted (rule 58: a deterministic render of a kept capture, replaced by its
command, build and hashes). The depth map, logs and the store after the render are kept.
Outputs in C:/strehl-scratch/impl/step-thin/out/<tag>/.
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
SCR = pathlib.Path('C:/strehl-scratch/impl/step-thin')
SEED = SCR / 'seed'
HERE = pathlib.Path(__file__).resolve().parent

tag, exe, capture, roi = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
envs = [tuple(kv.split('=', 1)) for kv in sys.argv[5:]]
keep = ('KEEP', '1') in envs  # arm word: keep master.tiff and result.tiff, extract later (ROI chosen on them)
envs = [kv for kv in envs if kv[0] != 'KEEP']

out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
for name in ('optical-cutoffs.json', 'optical-restore-choices.json'):
    shutil.copyfile(SEED / name, cache / name)


def listing(d):
    rows = []
    for p in sorted(pathlib.Path(d).rglob('*')):
        st = p.stat()
        rows.append((str(p.relative_to(d)), st.st_size, st.st_mtime_ns))
    return rows


def free_gb():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory'],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip()) / 1024 / 1024
    except ValueError:
        return 0.0


def game():
    r = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True)
    return any(line.lower().startswith('"wow') for line in r.stdout.splitlines())


env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_TIFF_COMPRESS': 'deflate',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
})
for k, v in envs:
    env[k] = v
master = out / 'master.tiff'
result = out / 'result.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master)]

before = listing(capture)
held = False
rc = -1
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-step-thin.txt')
ticket.write_text('step-thin %s\n' % tag)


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
        if not older_waiting() and not QUIET.exists() and not game():
            try:
                LOCK.mkdir()
                held = True
            except FileExistsError:
                held = False
            if held:
                fg = free_gb()
                if fg >= 35.0:
                    break
                print('%s free %.1f GB under 35; waiting' % (tag, fg), flush=True)
                LOCK.rmdir()
                held = False
        ticket.touch()
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('step-thin %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s start: %s free_gb: %.1f\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), exe, time.strftime('%Y-%m-%d %H:%M:%S'), free_gb()))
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
dm = sha(master) if master.exists() else None
dr = sha(result) if result.exists() else None
for name, dst in (('optical-cutoffs.json', 'store-after.json'), ('optical-restore-choices.json', 'choices-after.json')):
    if (cache / name).exists():
        shutil.copyfile(cache / name, out / dst)
print(tag, 'exit', rc, 'master', dm, 'capture-unchanged', same, flush=True)
(out / 'sha256.txt').write_text('master %s\nresult %s\nexit %d\ncapture-unchanged %s\n' % (dm, dr, rc, same))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s exit %d master %s result %s capture-unchanged %s capture %s env %s\n' % (
        tag, rc, dm, dr, same, capture, ' '.join('%s=%s' % kv for kv in envs)))
shutil.rmtree(cache, ignore_errors=True)
if rc == 0 and master.exists() and not keep:
    x = subprocess.run([sys.executable, '-I', str(HERE / 'extract.py'), str(out), roi])
    print(tag, 'extract exit', x.returncode, flush=True)
    if x.returncode == 0:
        master.unlink()
        result.unlink(missing_ok=True)
sys.exit(rc)
