"""Lane restore-bright: one strehl render under the desktop's default render settings, through the GPU queue.

  python -I render.py <tag> <exe> <capture> <env-kind> [KEY=VALUE ...]

env-kind `pair`: the pair lane's environment (experiments/frontier-impl-2026-12-10/pair/scripts/render.py).
env-kind `accept`: the accept lane's (accept/render.py: adds STREHL_TIFF_COMPRESS=deflate; four-shot keys only for a
four-shot capture). Every STREHL_* / RAYON_* of the caller is removed first; a fresh private STREHL_CACHE_DIR per
render (warp map, group journal, cutoff store), deleted afterwards; a plan report
(STREHL_RESTORE_PLAN_REPORT) is written beside the log unless NOREPORT=1 is among the arms. KEY=VALUE arms last.

Outputs in C:/strehl-scratch/impl/restore-bright/out/<tag>/: log.txt, sha256.txt, master.tiff, plan-report.json,
result.tiff (deleted unless KEEPRESULT=1). LIMIT=<n> adds `--limit n` (planes). Capture folder listing (names, sizes, mtimes) before and after.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
SCR = pathlib.Path('C:/strehl-scratch/impl/restore-bright')

tag, exe, capture, kind = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
arms = sys.argv[5:]
out = SCR / 'out' / tag
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
cache = SCR / 'out' / (tag + '.cache')
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
manifest = json.loads((pathlib.Path(capture) / 'manifest.json').read_text())
four_shot = (manifest.get('pixel_shift_shots') or 0) >= 4
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache),
})
if kind == 'accept':
    env['STREHL_TIFF_COMPRESS'] = 'deflate'
elif kind != 'pair':
    raise SystemExit('env-kind is pair or accept')
if kind == 'pair' or four_shot:
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                'STREHL_RESTORE_GLINTS': 'carry'})
report = True
keep_result = False
extra = []
for kv in arms:
    k, v = kv.split('=', 1)
    if k == 'LIMIT':
        extra += ['--limit', v]
    elif k == 'NOREPORT':
        report = v != '1'
    elif k == 'KEEPRESULT':
        keep_result = v == '1'
    else:
        env[k] = v
if report:
    env['STREHL_RESTORE_PLAN_REPORT'] = str(out / 'plan-report.json')
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)] + extra


def listing(path):
    rows = []
    for p in sorted(pathlib.Path(capture).rglob('*')):
        st = p.stat()
        rows.append('%s %d %d' % (p.relative_to(capture), st.st_size, st.st_mtime_ns))
    path.write_text('\n'.join(rows) + '\n')


listing(out / 'listing-before.txt')
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-restore-bright.txt')
ticket.write_text('restore-bright %s\n' % tag)


def older_waiting():
    now = time.time()
    for t in QUEUE.iterdir():
        try:
            if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                return True
        except FileNotFoundError:
            pass
    return False


held = False
rc = -1
try:
    while True:
        if not older_waiting():
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(15)
    (LOCK / 'owner.txt').write_text('restore-bright %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s kind: %s arms: %s exe: %s start: %s\n' % (
            capture, kind, ' '.join(arms), exe, time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        (out / 'pid.txt').write_text('%d\n' % p.pid)
        rc = p.wait()
        log.write('\nexit %d wall %.1f s\n' % (rc, time.time() - t0))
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


listing(out / 'listing-after.txt')
same = (out / 'listing-before.txt').read_text() == (out / 'listing-after.txt').read_text()
digest = sha(master) if master.exists() else None
rdigest = sha(out / 'result.tiff') if (out / 'result.tiff').exists() else None
print(tag, 'exit', rc, 'master', digest, 'capture unchanged', same, flush=True)
(out / 'sha256.txt').write_text('master %s\nresult %s\nexit %d\ncapture listing unchanged %s\n' % (
    digest, rdigest, rc, same))
if not keep_result:
    (out / 'result.tiff').unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
sys.exit(rc)
