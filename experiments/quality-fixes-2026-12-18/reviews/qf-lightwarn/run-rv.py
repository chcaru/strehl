"""Review of qf-lightwarn (the lane's run-lw.py with this review's build, places and lane name; builds lw, c22, c23): reference masters under the lock (adapted from the qf-smallfixes review's
run.py, itself adapted from the integrator's run22.py).

    python -I run23.py <batch file>

Batch lines (`#` starts a comment):
    stack <tag> <capture> [BUILD=c23|c22] [FOLD=gpu|cpu] [TRACE=1] [KEY=VALUE ...] [MAP_FROM=<map file>] [KEEP=1]

Rules (lane-rules-2026-12-19, candidate 23 brief): a ticket in locks/queue; wait until it is the oldest, no gpu.lock and
no quiet.flag; start only with 27 GB available; with LW_WAIT_IDLE=1 (a timing) also idle_s 300 or more and wow=0; a
watchdog stops the job's own process tree under 10 GB available or when quiet.flag appears. STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=2048,
STREHL_PYRAMID_WORKERS=2. Every STREHL_* inherited is removed. The capture's listing is compared before and after.
Wall time, host CPU load (mean over the run, all processes) and peak private memory of the job's tree are recorded.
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

ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-review-lightwarn/renders')
WORK = ROOT / 'work'
LOCAL = ROOT / 'local'
LEDGER = ROOT / 'ledger.txt'
BUILDS = {'lw': r'C:\strehl-scratch\impl\qf-review-lightwarn\bin\strehl.exe',
          'c23': r'C:\strehl-scratch\impl\integration\c23\package\strehl-cli.exe',
          'c22': r'C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe'}
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
OWNER_AREAS = [pathlib.Path('D:/StrehlCaptures'), pathlib.Path(os.environ['LOCALAPPDATA']),
               pathlib.Path(os.environ['USERPROFILE']) / 'Pictures' / 'Strehl', pathlib.Path('D:/edited'),
               pathlib.Path('C:/strehl-scratch/impl/rig/caps')]
KILL_UNDER = 10.0
# The rules sheet's 15:20 update of 2026-12-21: renders, test runs and scratch desktops may run beside the owner's
# work, below normal priority. Only a timing still waits for an idle machine (LW_WAIT_IDLE=1).
WAIT_IDLE = os.environ.get('LW_WAIT_IDLE') == '1'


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
    """cargo or rustc processes started from this lane's trees. Counted only for timings (C23_WAIT_BUILDS=1):
    builds may run outside the lock beside a render that is not a timing."""
    if os.environ.get('LW_WAIT_BUILDS') != '1':
        return 0
    n = 0
    for q in psutil.process_iter(['name', 'cwd']):
        try:
            if (q.info['name'] or '').lower() in ('cargo.exe', 'rustc.exe') and \
                    'qf-lightwarn' in (q.info.get('cwd') or ''):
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
        t0 = time.time()
        psutil.cpu_percent(None)
        loads = []
        while p.poll() is None:
            fg = free_gb()
            lowest = fg if lowest is None else min(lowest, fg)
            try:
                tree = [ps] + ps.children(recursive=True)
                peak = max(peak, sum(getattr(q.memory_info(), 'private', 0) for q in tree))
            except psutil.Error:
                pass
            loads.append(psutil.cpu_percent(None))
            if fg < KILL_UNDER:
                stopped = 'STOPPED by the watchdog: available %.1f GB' % fg
            elif time.time() - last > 10:
                last = time.time()
                i, w, _ = idle()
                if WAIT_IDLE and (w or i < 300):
                    stopped = 'STOPPED: the owner is using the machine (idle_s %d wow %d)' % (i, w)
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
        wall = time.time() - t0
        load = sum(loads[1:]) / max(1, len(loads) - 1)
        log.write('\nexit %d stopped %r lowest_available_gb %s peak_private_gb %.2f wall_s %.1f host_cpu_mean_pct %.0f end %s\n' % (
            p.returncode, stopped, None if lowest is None else round(lowest, 1), peak / 2 ** 30, wall, load,
            time.strftime('%Y-%m-%d %H:%M:%S')))
    return p.returncode, stopped, lowest, peak / 2 ** 30, wall, load


def acquire(tag):
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-qf-review-lightwarn.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    held = os.environ.pop('LW_TICKET', None)  # a place this lane already holds in the queue
    if held:
        ticket = QUEUE / held
    ticket.write_text('qf-review-lightwarn %s\n' % tag)
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    waited = 0
    while True:
        # Everything is probed before the lock is taken, so the lock is never held while this job waits.
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists():
            i, w, line = idle()
            fg = free_gb()
            builds = my_builds()
            if (not WAIT_IDLE or (i >= 300 and w == 0)) and fg >= 27.0 and not builds:
                try:
                    LOCK.mkdir()
                    (LOCK / 'owner.txt').write_text('qf-review-lightwarn %s %s\n' % (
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
    build = kv.pop('BUILD', 'lw')
    exe = BUILDS[build]
    fold = kv.pop('FOLD', 'gpu')
    if fold == 'cpu':
        env['STREHL_GPU_FOLD'] = 'off'
    if kv.pop('TRACE', '0') == '1':
        env['STREHL_FOLD_TRACE'] = '1'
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
    rc, stopped, lowest, peak, wall, load = run_watched(cmd, env, work / 'stack.log')
    same = before == listing(capture)
    digest = sha(master) if master.exists() and rc == 0 and not stopped else None
    lifts = lift_lines(work / 'stack.log')
    info = {'tag': tag, 'capture': capture, 'exit': rc, 'stopped': stopped, 'build': build, 'fold': fold,
            'wall_s': round(wall, 1), 'host_cpu_mean_pct': round(load), 'exe': exe, 'exe_sha256': sha(exe),
            'master_sha256': digest, 'input_unchanged': same, 'map_from': map_from,
            'lowest_available_gb': None if lowest is None else round(lowest, 1), 'peak_private_gb': round(peak, 2),
            'lift_path_last': lifts[-1] if lifts else None, 'lift_path_all': lifts, 'set': kv}
    (work / 'stack.json').write_text(json.dumps(info, indent=1))
    note('%s stack exit %d master %s input-unchanged %s lift %s lowest-gb %s peak-gb %.1f wall %.1f s host-cpu %.0f %% %s' % (
        tag, rc, digest, same, info['lift_path_last'], info['lowest_available_gb'], peak, wall, load, stopped))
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
