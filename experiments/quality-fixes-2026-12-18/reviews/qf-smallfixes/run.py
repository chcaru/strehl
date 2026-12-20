"""Review of lane qf-smallfixes: masters, Q63 planted renders and Q52 align, under the lock (adapted from the lane's myrun.py).

    python -I run.py <batch file>

Adapted from the integrator's run22.py (read 2026-12-20). Batch lines (`#` starts a comment):
    stack <tag> <capture> [KEY=VALUE ...] [MAP_FROM=<map file>]   (EXE=<path> to name another engine; KEEP=1 keeps
                                                                   the master, which is otherwise deleted once hashed)
    align <tag> <capture> <exe> [KEY=VALUE ...]                   (strehl align --out <work>/map.txt)

Rules (lane-rules-2026-12-19): a ticket `<UTC>-qf-review-smallfixes.txt` in locks/queue; wait until it is the oldest, no
gpu.lock and no quiet.flag; mkdir gpu.lock with owner.txt; start only with 27 GB available, idle.ps1 wow=0 and no
cargo or rustc of this lane running; a watchdog stops the job's own process tree under 10 GB available or when wow
starts; lock and ticket removed when the job ends. STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=2048,
STREHL_PYRAMID_WORKERS=2. GPU fold only. Every STREHL_* inherited is removed. The capture's listing is compared
before and after. Work (cache, map, logs, masters) under C:/strehl-scratch/impl/qf-review-smallfixes/renders/work/<tag>/.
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

import psutil

ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-review-smallfixes/renders')
WORK = ROOT / 'work'
LOCAL = ROOT / 'local'
LEDGER = ROOT / 'ledger.txt'
EXE = r'C:\strehl-scratch\impl\qf-review-smallfixes\package\strehl.exe'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
OWNER_AREAS = [pathlib.Path('D:/StrehlCaptures'), pathlib.Path(os.environ['LOCALAPPDATA']),
               pathlib.Path('C:/Users/chris/Pictures/Strehl'), pathlib.Path('D:/edited'),
               pathlib.Path('C:/strehl-scratch/impl/rig/caps')]
KILL_UNDER = 10.0


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                       capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1), r.stdout.strip()


def note(line):
    with open(LEDGER, 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


def listing(d):
    d = pathlib.Path(d)
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.rglob('*'))]


def inside(child, parent):
    c, p = os.path.normcase(os.path.realpath(str(child))), os.path.normcase(os.path.realpath(str(parent)))
    return c == p or c.startswith(p.rstrip('\\/') + os.sep)


def refuse_owner_area(*paths):
    for x in paths:
        for a in OWNER_AREAS:
            if inside(x, a):
                raise SystemExit('REFUSED: %s is inside an owner area %s' % (x, a))


def base_env(work, cache):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(work / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(LOCAL),
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry',
    })
    env.update(MEMSW)
    return env


def my_builds():
    """cargo or rustc processes started from this lane's worktree."""
    n = 0
    for q in psutil.process_iter(['name', 'cwd']):
        try:
            if (q.info['name'] or '').lower() in ('cargo.exe', 'rustc.exe') and \
                    'qf-review-smallfixes' in (q.info.get('cwd') or ''):
                n += 1
        except psutil.Error:
            pass
    return n


def run_watched(cmd, env, log_path):
    with open(log_path, 'w', encoding='utf-8', errors='replace') as log:
        log.write('cmd: %s\nenv: %s\nstart %s available_gb %.1f\n' % (
            ' '.join(str(c) for c in cmd),
            ' '.join('%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith(('STREHL_', 'RAYON_'))),
            time.strftime('%Y-%m-%d %H:%M:%S'), free_gb()))
        log.flush()
        p = subprocess.Popen([str(c) for c in cmd], env=env, stdout=log, stderr=subprocess.STDOUT,
                             creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        ps = psutil.Process(p.pid)
        lowest, peak, last, stopped = None, 0, 0.0, ''
        while p.poll() is None:
            fg = free_gb()
            lowest = fg if lowest is None else min(lowest, fg)
            try:
                tree = [ps] + ps.children(recursive=True)
                peak = max(peak, sum(getattr(q.memory_info(), 'private', 0) for q in tree))
            except psutil.Error:
                pass
            if fg < KILL_UNDER:
                stopped = 'STOPPED by the watchdog: available %.1f GB' % fg
            elif time.time() - last > 10:
                last = time.time()
                i, w, _ = idle()
                if w:
                    stopped = 'STOPPED: wow running'
                elif i < 300:
                    stopped = 'STOPPED: the owner is using the machine (idle_s %d)' % i
            if QUIET.exists():
                stopped = 'STOPPED: quiet.flag appeared'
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
        log.write('\nexit %d stopped %r lowest_available_gb %s peak_private_gb %.2f end %s\n' % (
            p.returncode, stopped, None if lowest is None else round(lowest, 1), peak / 2 ** 30,
            time.strftime('%Y-%m-%d %H:%M:%S')))
    return p.returncode, stopped, lowest, peak / 2 ** 30


def acquire(tag):
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-qf-review-smallfixes.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-review-smallfixes %s\n' % tag)
    waited = 0
    while True:
        # Update of 15:10 on 2026-12-20: wait whenever idle_s < 300 or wow=1. Everything is probed before
        # the lock is taken, so the lock is never held while this job waits (for the owner or a build).
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists():
            i, w, line = idle()
            fg = free_gb()
            builds = my_builds()
            if i >= 300 and w == 0 and fg >= 27.0 and not builds:
                try:
                    LOCK.mkdir()
                    (LOCK / 'owner.txt').write_text('qf-review-smallfixes %s %s\n' % (
                        tag, time.strftime('%Y-%m-%d %H:%M:%S')))
                    note('%s start probe: %s available %.1f GB, no build of this review running' % (tag, line, fg))
                    return ticket
                except FileExistsError:
                    pass
            elif waited % 600 == 0:
                note('%s first in the queue, waiting: idle_s %d wow %d available %.1f GB builds %d' % (
                    tag, i, w, fg, builds))
        if waited % 600 == 0:
            note('%s waiting for the queue: oldest %s lock %s quiet %s' % (
                tag, names[0] if names else None, LOCK.exists(), QUIET.exists()))
        time.sleep(20)
        waited += 20


def release(ticket):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError as e:
        note('lock not removed: %s' % e)
    ticket.unlink(missing_ok=True)


def lift_lines(log_path):
    return re.findall(r'=auto: the lift path on (\d+) of (\d+) fused planes',
                      open(log_path, encoding='utf-8', errors='replace').read())


def job_stack(tag, capture, kv):
    work = WORK / tag
    refuse_owner_area(work, LOCAL)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    cache = work / 'cache'
    cache.mkdir()
    env = base_env(work, cache)
    map_from = kv.pop('MAP_FROM', None)
    exe = kv.pop('EXE', EXE)
    keep = kv.pop('KEEP', '0') == '1'
    for k, v in kv.items():
        if v == '-':
            env.pop(k, None)
        else:
            env[k] = v
    wmap = work / 'warpmap.txt'
    before = listing(capture)
    if map_from:
        shutil.copyfile(map_from, wmap)
        note('%s map copied from %s (sha256 %s)' % (tag, map_from, sha(wmap)[:16]))
        env['STREHL_WARPMAP'] = str(wmap)
    master, result = work / 'master.tiff', work / 'result.tiff'
    cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master)]
    rc, stopped, lowest, peak = run_watched(cmd, env, work / 'stack.log')
    same = before == listing(capture)
    digest = sha(master) if master.exists() and rc == 0 and not stopped else None
    lifts = lift_lines(work / 'stack.log')
    info = {'tag': tag, 'capture': capture, 'exit': rc, 'stopped': stopped, 'exe': exe, 'exe_sha256': sha(exe),
            'master_sha256': digest, 'input_unchanged': same, 'map_from': map_from,
            'lowest_available_gb': None if lowest is None else round(lowest, 1), 'peak_private_gb': round(peak, 2),
            'lift_path_last': lifts[-1] if lifts else None, 'lift_path_all': lifts, 'set': kv}
    (work / 'stack.json').write_text(json.dumps(info, indent=1))
    note('%s stack exit %d master %s input-unchanged %s lift %s lowest-gb %s %s' % (
        tag, rc, digest, same, info['lift_path_last'], info['lowest_available_gb'], stopped))
    if not map_from:
        for m in sorted(cache.glob('*.warpmap.txt')):
            shutil.copyfile(m, work / m.name)
    shutil.rmtree(cache, ignore_errors=True)
    if not keep:
        # Disk: a master is kept only when its crops are owed (KEEP=1); its hash is recorded above.
        for f in (master, result):
            if f.exists():
                f.unlink()
    return rc == 0 and not stopped and same


def job_align(tag, capture, exe, kv):
    work = WORK / tag
    refuse_owner_area(work, LOCAL)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    cache = work / 'cache'
    cache.mkdir()
    env = base_env(work, cache)
    for k, v in kv.items():
        if v == '-':
            env.pop(k, None)
        else:
            env[k] = v
    before = listing(capture)
    out = work / 'map.txt'
    rc, stopped, lowest, peak = run_watched([exe, 'align', capture, '--out', str(out)], env, work / 'align.log')
    same = before == listing(capture)
    strategy = None
    if out.exists():
        for line in open(out, encoding='utf-8', errors='replace'):
            if line.startswith('strategy'):
                strategy = line.strip()
                break
    note('%s align exit %d strategy %r map %s input-unchanged %s %s' % (
        tag, rc, strategy, sha(out)[:16] if out.exists() else None, same, stopped))
    shutil.rmtree(cache, ignore_errors=True)
    return rc == 0 and not stopped and same


def main(batch):
    jobs = []
    for line in open(batch, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if line:
            jobs.append(line.split())
    WORK.mkdir(parents=True, exist_ok=True)
    for j in jobs:
        kind, tag = j[0], j[1]
        ticket = acquire(tag)
        try:
            note('%s start (%s)' % (tag, kind))
            if kind == 'stack':
                ok = job_stack(tag, j[2], dict(x.split('=', 1) for x in j[3:]))
            elif kind == 'align':
                ok = job_align(tag, j[2], j[3], dict(x.split('=', 1) for x in j[4:]))
            else:
                raise SystemExit('unknown job %s' % kind)
        finally:
            release(ticket)
        if not ok:
            note('batch ended after %s (a failure or a stop)' % tag)
            return 1
    note('batch done: %s' % batch)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
