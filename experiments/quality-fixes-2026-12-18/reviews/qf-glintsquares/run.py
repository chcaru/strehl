"""qf-glintsquares: one render at a time under the shared lock, with a queue ticket and the memory rule.

    python -I run.py <batch file>

Each line: <tag> <capture folder> [KEY=VALUE ...]; '#' starts a comment. EXE=<path> picks another binary,
KEY=- unsets a variable of the base environment. Output goes to runs\\<tag> of the lane's scratch, caches and maps to
work\\<tag> (a fresh folder for each arm, so an arm that changes the kernel never reads another arm's map).
An arm whose master already exists is skipped.

    @develop <out avif> <master> <recipe json> <preset name> [KEY=VALUE ...]

writes the finished picture as the owner's export preset does (export-presets.json, copied to the scratch).
"""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import psutil
sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-glintsquares')

SCR = pathlib.Path('C:/strehl-scratch/impl/qf-review-glintsquares')
EXE = r'C:\strehl-scratch\impl\qf-review-glintsquares\bin\strehl-head.exe'
NEED = float(os.environ.get('NEED_GB', '27'))
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
BASE = {
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on',
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_ALIGN_CHOICE': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback',
    'STREHL_TONE_GROUND': 'key', 'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic',
    'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_DECODE_THREADS': '4',
    'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2',
}


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def note(s):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + s
    print(line, flush=True)
    with open(SCR / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def acquire(tag):
    t = QUEUE / (os.environ.pop('TICKET', '') or time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()) + '-qf-review-glintsquares.txt')
    t.write_text(tag + '\n')
    while True:
        first = sorted(QUEUE.glob('*.txt'))[:1]
        if first == [t] and not QUIET.exists() and free_gb() >= NEED:
            try:
                LOCK.mkdir()
                (LOCK / 'owner.txt').write_text('qf-review-glintsquares %s pid %d\n' % (tag, os.getpid()))
                return t
            except FileExistsError:
                pass
        time.sleep(5)


HELD = []
HOLD_S = float(os.environ.get('HOLD_S', '0'))  # start no further job in a hold older than this


def acquire_short(tag):
    """One hold serves several jobs, still one at a time, and starts no job once it is HOLD_S old (the lock goes back within 15 minutes)."""
    if HELD and time.time() - HELD[1] < HOLD_S and not QUIET.exists() and free_gb() >= NEED:
        return HELD[0]
    if HELD:
        t = HELD[0]; HELD.clear(); release(t); time.sleep(6)
    HELD[:] = [acquire(tag), time.time()]
    return HELD[0]


def release(t):
    if HELD and t == HELD[0]:
        return
    shutil.rmtree(LOCK, ignore_errors=True)
    t.unlink(missing_ok=True)


def job(tag, capture, over):
    out, work = SCR / 'runs' / tag, SCR / 'work' / tag
    if (out / 'master.tiff').exists():
        note('%s exists, skipped' % tag)
        return
    exe = over.pop('EXE', EXE)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update(BASE)
    env.update(over)
    env = {k: v for k, v in env.items() if v != '-'}
    frame = re.search(r'-f\d+$', tag)
    if frame:
        if (SCR / 'work' / ('crops-%s.npy' % tag)).exists():
            return note('%s kept, skipped' % tag)
        work = SCR / 'work' / (tag[:frame.start()] + '-frames')
    env['STREHL_CACHE_DIR'] = str(work / 'cache')
    env['STREHL_HIGHLIGHT_REPORT'] = str(work / 'highlight-report.jsonl')
    env['LOCALAPPDATA'] = str(SCR / 'local')
    if 'STREHL_WARPMAP' in over:
        env['STREHL_WARPMAP'] = over['STREHL_WARPMAP']
    ticket = acquire_short(tag)
    try:
        out.mkdir(parents=True, exist_ok=True)
        (work / 'cache').mkdir(parents=True, exist_ok=True)
        (SCR / 'local').mkdir(exist_ok=True)
        cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
               '--linear-master', str(out / 'master.tiff')]
        low = free_gb()
        start = low
        t0 = time.time()
        with open(out / 'render.log', 'w', encoding='utf-8') as log:
            log.write('cmd: %s\nenv: %s\nexe sha256 %s\n' % (' '.join(cmd), ' '.join(
                sorted('%s=%s' % kv for kv in env.items() if kv[0].startswith('STREHL_'))), sha(exe)))
            log.flush()
            p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                                 creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            stopped = ''
            while p.poll() is None:
                low = min(low, free_gb())
                if low < 10:
                    p.kill()
                    stopped = 'memory'
                time.sleep(1)
        (out / 'result.tiff').unlink(missing_ok=True)
    finally:
        release(ticket)
    ok = p.returncode == 0 and not stopped
    note('%s exit %s %s start %.1f GB lowest %.1f GB, %.0f s; master %s' % (
        tag, p.returncode, stopped, start, low, time.time() - t0, sha(out / 'master.tiff')[:16] if ok else 'NONE'))
    if ok and frame:
        from post import keep
        keep(tag)
        import gc; gc.collect()
        shutil.rmtree(out)
    if not ok and (out / 'master.tiff').exists():
        (out / 'master.tiff').unlink()


def develop(out, master, recipe, preset, over):
    if pathlib.Path(out).exists():
        return note('%s exists, skipped' % out)
    exe = over.pop('EXE', EXE)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update(over, LOCALAPPDATA=str(SCR / 'local'), STREHL_CACHE_DIR=str(SCR / 'work' / 'develop'))
    ticket = acquire_short('develop')
    try:
        cmd = [exe, 'develop', master, '--recipe', recipe, '--export-presets', str(SCR / 'export-presets.json'),
               '--preset', preset, '--without-side-files', '--out', out]
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, errors='replace',
                           creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        pathlib.Path(out + '.log').write_text(' '.join(cmd) + '\n' + r.stdout + r.stderr, encoding='utf-8')
    finally:
        release(ticket)
    note('develop %s %s exit %d %s' % (out, preset, r.returncode, sha(out)[:16] if r.returncode == 0 else r.stderr[-300:]))


import atexit
atexit.register(lambda: HELD and [release(t) for t in [HELD[0]] if not HELD.clear()])
for ln in open(sys.argv[1], encoding='utf-8'):
    w = ln.split('#')[0].split()
    if w and w[0] == '@develop':
        develop(*w[1:5], dict(x.split('=', 1) for x in w[5:]))
    elif w:
        job(w[0], w[1], dict(x.split('=', 1) for x in w[2:]))
note('batch done %s' % sys.argv[1])
