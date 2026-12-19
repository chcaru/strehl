"""Candidate 20, step 1: a batch of isolated identity renders under the round's render rule (quality fixes
2026-12-18). Adapted from the gate review's render.py (reviews/qf-gate/scripts/render.py) and the preload review's
(C:/strehl-scratch/impl/qf-review-preload/render.py); their environments are kept as two presets so that each
review's recorded master can be reproduced exactly.

    python -I render20.py <batch file> [--flag-is-mine]

`--flag-is-mine`: the root has given this run its quiet.flag (step 2); the flag then does not hold it back.

Batch lines: `<tag> <preset> <exe> <capture> [KEY=VALUE ...]` (KEY=- removes a key), or `<tag> run <command ...>`
(a command run under the lock, such as the device tests). `#` starts a comment.

Presets (every STREHL_* and RAYON_* of the caller removed first; then the desktop's environment for a four-shot
capture, every setting at its default; a private STREHL_CACHE_DIR in the render's folder; LOCALAPPDATA a scratch
folder; the round's memory switches STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=2048, STREHL_PYRAMID_WORKERS=2):
- `gate`: as the gate review's script (no TIFF compression set, no fold trace).
- `preload`: as the preload review's script (STREHL_TIFF_COMPRESS=deflate, STREHL_FOLD_TRACE=1).

The rule: a ticket `<UTC time>-integration-c20.txt` in locks/queue; wait until it is the oldest and no quiet.flag,
then mkdir gpu.lock with owner.txt; both removed when the batch ends, also when it fails. Each job starts only with
33 GB available, idle_s >= 300 and wow = 0; a watchdog stops it (by its own pid) under 10 GB available or when the
owner comes back (idle_s under 60), and the batch then ends. The input folder's listing is compared before and
after. Peak private bytes and peak working set are sampled (rule 53); wall times are recorded but are not timings.
Outputs: C:/strehl-scratch/impl/integration/c20/render/<tag>/ (log.txt, sha256.txt); master and result deleted
once hashed; the cache deleted after each render.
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

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/integration/c20/render')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/integration/c20/render-local')
FLAG_IS_MINE = '--flag-is-mine' in sys.argv  # step 2: the root's quiet.flag was given to this run
# Under the root's flag (step 2, the root's conditions of 20:05): start at 27 GB, stop under 5 GB.
MIN_FREE = 27.0  # the root's line since 23:30 on 2026-12-18 (the PC idles near 33 GB)
KILL_UNDER = 5.0 if FLAG_IS_MINE else 10.0
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
OWNER_AREAS = [pathlib.Path('D:/StrehlCaptures'), pathlib.Path(os.environ['LOCALAPPDATA'])]


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def ready():
    i, w = idle()
    return i >= 300 and w == 0 and free_gb() >= MIN_FREE and (FLAG_IS_MINE or not QUIET.exists()), i, w


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


def note(line):
    SCR.mkdir(parents=True, exist_ok=True)
    with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(line, flush=True)


def inside(child, parent):
    c, p = os.path.normcase(os.path.realpath(str(child))), os.path.normcase(os.path.realpath(str(parent)))
    return c == p or c.startswith(p.rstrip('\\/') + os.sep)


def env_of(preset, out, cache):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(LOCAL),
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry',
    })
    if preset == 'preload':
        env.update({'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_FOLD_TRACE': '1'})
    elif preset != 'gate':
        raise SystemExit('unknown preset %s' % preset)
    env.update(MEMSW)
    return env


def watch(p, log):
    """Waits for p; returns (stopped reason or '', lowest available GB, peak private GB, peak working set GB)."""
    lowest, peak_priv, peak_ws, last = None, 0, 0, 0.0
    ps = psutil.Process(p.pid)
    stopped = ''
    while p.poll() is None:
        fg = free_gb()
        lowest = fg if lowest is None else min(lowest, fg)
        try:
            tree = [ps] + ps.children(recursive=True)
            mi = [q.memory_info() for q in tree]
            peak_priv = max(peak_priv, sum(getattr(m, 'private', 0) for m in mi))
            peak_ws = max(peak_ws, sum(m.rss for m in mi))
        except psutil.Error:
            pass
        if fg < KILL_UNDER:
            stopped = 'STOPPED by the watchdog: available %.1f GB' % fg
        elif time.time() - last > 10:
            last = time.time()
            i, w = idle()
            if i < 60 or w:
                stopped = 'STOPPED: owner back (idle_s %d wow %d)' % (i, w)
        if stopped:
            for q in ([ps] + ps.children(recursive=True))[::-1]:
                try:
                    q.kill()
                except psutil.Error:
                    pass
            log.write('\n%s\n' % stopped)
            break
        time.sleep(1)
    p.wait()
    # Windows keeps the process's own peak counters: read them where the process is still listed.
    return stopped, lowest, peak_priv / 2 ** 30, peak_ws / 2 ** 30


def render(tag, preset, exe, capture, kv):
    out = SCR / tag
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    # CACHE=<dir>: a cache shared between renders (the cross-version cache test); else a private one, deleted after.
    shared = kv.pop('CACHE', None)
    cache = pathlib.Path(shared) if shared else out / 'cache'
    cache.mkdir(parents=True, exist_ok=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    for a in OWNER_AREAS:
        if inside(cache, a) or inside(out, a):
            raise SystemExit('REFUSED: output inside an owner area')
    env = env_of(preset, out, cache)
    for k, v in kv.items():
        if v == '-':
            env.pop(k, None)
        else:
            env[k] = v
    master = out / 'master.tiff'
    cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(master)]
    before = listing(capture)
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('tag %s preset %s exe %s (sha256 %s) capture %s set %s available_gb %.1f start %s\nenv: %s\n' % (
            tag, preset, exe, sha(exe), capture, ' '.join('%s=%s' % x for x in sorted(kv.items())), free_gb(),
            time.strftime('%Y-%m-%d %H:%M:%S'),
            ' '.join('%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith(('STREHL_', 'RAYON_')))))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        stopped, lowest, priv, ws = watch(p, log)
        log.write('\nexit %d\n' % p.returncode)
    wall = time.time() - t0
    same = before == listing(capture)
    digest = sha(master) if master.exists() and not stopped and p.returncode == 0 else None
    (out / 'sha256.txt').write_text('%s\nexit %d\ninput-unchanged %s\nlowest-available-gb %s\n' % (
        digest, p.returncode, same, None if lowest is None else round(lowest, 1)))
    journal = [l.strip()[:200] for l in open(out / 'log.txt', encoding='utf-8', errors='replace')
               if l.startswith('group journal')]
    if journal:
        note('%s %s' % (tag, ' | '.join(journal)))
    note('%s exit %d master %s input-unchanged %s lowest-available-gb %s peak-private-gb %.2f peak-ws-gb %.2f '
         'wall-s %.1f%s' % (tag, p.returncode, digest, same, None if lowest is None else round(lowest, 1), priv, ws,
                            wall, ' ' + stopped if stopped else ''))
    if not shared:
        shutil.rmtree(cache, ignore_errors=True)
    master.unlink(missing_ok=True)
    (out / 'result.tiff').unlink(missing_ok=True)
    return not stopped and p.returncode == 0, bool(stopped and 'owner' in stopped)


def run_cmd(tag, argv):
    out = SCR / tag
    out.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        p = subprocess.Popen(argv, env=env, stdout=log, stderr=subprocess.STDOUT)
        stopped, lowest, priv, ws = watch(p, log)
    note('%s run exit %d lowest-available-gb %s%s' % (tag, p.returncode, None if lowest is None else round(lowest, 1),
                                                     ' ' + stopped if stopped else ''))
    return not stopped, bool(stopped and 'owner' in stopped)


def main(batch):
    jobs = []
    for line in open(batch, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if line:
            jobs.append(line.split())
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-integration-c20.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('integration c20 identity renders: %s\n' % ', '.join(j[0] for j in jobs))
    held = False
    try:
        while True:
            oldest = sorted(t.name for t in QUEUE.glob('*.txt'))[0]
            # Under the root's flag other lanes' tickets cannot move: start regardless of them, never while a
            # gpu.lock exists (mkdir fails then).
            if FLAG_IS_MINE or (oldest == ticket.name and not QUIET.exists()):
                try:
                    LOCK.mkdir()
                    held = True
                    break
                except FileExistsError:
                    pass
            time.sleep(30)
        (LOCK / 'owner.txt').write_text('integration c20 renders %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
        note('lock taken for %d jobs' % len(jobs))
        for j in jobs:
            tag = j[0]
            waited = 0
            while True:
                ok, i, w = ready()
                if ok:
                    break
                if waited % 600 == 0:
                    note('%s waiting: idle_s %d wow %d available %.1f GB quiet %s' % (
                        tag, i, w, free_gb(), QUIET.exists()))
                time.sleep(30)
                waited += 30
            if j[1] == 'run':
                done, owner = run_cmd(tag, j[2:])
            else:
                done, owner = render(tag, j[1], j[2], j[3], dict(x.split('=', 1) for x in j[4:]))
            if owner or not done:
                note('batch ended after %s (owner back or a failure)' % tag)
                break
    finally:
        if held:
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()
        ticket.unlink(missing_ok=True)
        note('lock and ticket released')


if __name__ == '__main__':
    main(sys.argv[1])
