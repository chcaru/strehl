"""qf-unionnoise: renders and heavy scans under the shared lock.

    python -I render.py <batch file>

Batch lines (`#` starts a comment):
    stack <tag> <capture> <map file> [KEY=VALUE ...] [HALVES=1] [ARG=--flag=value ...]
    run   <tag> <need GB> <program and arguments ...>        a full-frame script, its output in work/<tag>.log

The environment is lane qf-javanicafinish's (the desktop's for a four-shot capture at its defaults, plus the round's memory
limits). Every stack takes a map by name (STREHL_WARPMAP) and a fresh private cache that is removed at the end. HALVES=1 sets
STREHL_HALVES_DUMP: the odd and the even planes' own folds before restoration.

Lock: at most two lines a batch, no ticket placed while one of the closing lanes (FIRST) has one; one ticket a line in locks/queue; each line waits until its ticket is the oldest and no lock or
quiet.flag stands, makes the lock with its owner file inside, and gives both back when it ends. guard.py gives them back when
this process is ended from outside. Starts at 27 GB available, stops under 10 GB; nothing starts after LATEST. The capture's
listing (name, size, time) is compared before and after."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

EXE = os.environ.get('QF_EXE') or r'C:\strehl-scratch\impl\integration\c23\package\strehl-cli.exe'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-unionnoise')
WORK, RUNS, LOCAL, LEDGER = ROOT / 'work', ROOT / 'runs', ROOT / 'local', ROOT / 'ledger.txt'
KILL_UNDER = 10.0
FIRST = ('qf-hotsites', 'qf-glintsquares', 'qf-javanicafinish')
LATEST = os.environ.get('QF_LATEST', '16:30')


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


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


def base_env(work, cache):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(work / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(LOCAL),
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048',
        'STREHL_PYRAMID_WORKERS': '2'})
    return env


def run_watched(cmd, env, log_path):
    with open(log_path, 'w', encoding='utf-8', errors='replace') as log:
        log.write('cmd: %s\nenv: %s\nstart %s available_gb %.1f\n' % (
            ' '.join(str(c) for c in cmd),
            ' '.join('%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith(('STREHL_', 'RAYON_'))),
            time.strftime('%Y-%m-%d %H:%M:%S'), free_gb()))
        log.flush()
        p = subprocess.Popen([str(c) for c in cmd], env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        ps, lowest, peak, stopped = psutil.Process(p.pid), 1e9, 0, ''
        while p.poll() is None:
            lowest = min(lowest, free_gb())
            try:
                tree = [ps] + ps.children(recursive=True)
                peak = max(peak, sum(getattr(q.memory_info(), 'private', 0) for q in tree))
            except psutil.Error:
                pass
            if lowest < KILL_UNDER:
                stopped = 'STOPPED by the watchdog: available %.1f GB' % lowest
                for q in ([ps] + ps.children(recursive=True))[::-1]:
                    try:
                        q.kill()
                    except psutil.Error:
                        pass
                break
            time.sleep(1)
        p.wait()
        log.write('\nexit %d stopped %r lowest_available_gb %.1f peak_private_gb %.2f end %s\n' % (
            p.returncode, stopped, lowest, peak / 2 ** 30, time.strftime('%Y-%m-%d %H:%M:%S')))
    return p.returncode, stopped, lowest, peak / 2 ** 30


def acquire(ticket, tag, need):
    waited = 0
    while True:
        if time.strftime('%H:%M') >= LATEST:
            raise SystemExit('not started, it is past ' + LATEST)
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists():
            mine = LOCK.with_name('gpu.lock.%d' % os.getpid())
            try:
                mine.mkdir()
                (mine / 'owner.txt').write_text('qf-unionnoise %s pid %d %s\n' % (tag, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                os.rename(mine, LOCK)
                break
            except OSError:
                shutil.rmtree(mine, ignore_errors=True)
        if waited % 600 == 0:
            note('%s waits: %d tickets, oldest %s, lock %s' % (tag, len(names), names[0] if names else None, LOCK.exists()))
        time.sleep(5)
        waited += 5
    while free_gb() < need:
        if waited % 300 == 0:
            note('%s holds the lock and waits for memory: %.1f GB' % (tag, free_gb()))
        time.sleep(5)
        waited += 5
        if time.strftime('%H:%M') >= LATEST:
            release(ticket)
            raise SystemExit('not started, it is past ' + LATEST)


def release(ticket):
    try:
        if (' pid %d ' % os.getpid()) in (LOCK / 'owner.txt').read_text():
            (LOCK / 'owner.txt').unlink()
            LOCK.rmdir()
    except OSError as e:
        note('lock not removed: %s' % e)
    ticket.unlink(missing_ok=True)


def job_stack(tag, capture, map_from, rest):
    work, out = WORK / tag, RUNS / tag
    shutil.rmtree(work, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    for d in (work, out, LOCAL, work / 'cache'):
        d.mkdir(parents=True, exist_ok=True)
    env, args = base_env(work, work / 'cache'), []
    shutil.copyfile(map_from, work / 'warpmap.txt')
    env['STREHL_WARPMAP'] = str(work / 'warpmap.txt')
    for x in rest:
        k, v = x.split('=', 1)
        if k == 'ARG':
            args.append(v)
        elif k == 'HALVES':
            env['STREHL_HALVES_DUMP'] = str(out / 'halves')
        else:
            env[k] = v
    before = listing(capture)
    master, result = out / 'master.tiff', out / 'result.tiff'
    cmd = [EXE, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master), *args]
    rc, stopped, lowest, peak = run_watched(cmd, env, out / 'render.log')
    same = before == listing(capture)
    ok = rc == 0 and not stopped and master.exists()
    info = dict(tag=tag, capture=capture, exe=EXE, exe_sha256=sha(EXE), exit=rc, stopped=stopped, input_unchanged=same,
                master_sha256=sha(master) if ok else None, map_sha256=sha(work / 'warpmap.txt'), set=rest,
                lowest_available_gb=round(lowest, 1), peak_private_gb=round(peak, 2))
    (out / 'run.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    result.unlink(missing_ok=True)                              # the viewing copy is not read here
    shutil.rmtree(work / 'cache', ignore_errors=True)
    note('%s exit %d master %s input unchanged %s lowest %.1f GB peak %.1f GB %s' % (tag, rc, info['master_sha256'], same, lowest, peak, stopped))
    return ok and same


def main(batch):
    jobs = [s.split('#', 1)[0].split() for s in open(batch, encoding='utf-8')]
    jobs = [j for j in jobs if j]
    WORK.mkdir(parents=True, exist_ok=True)
    if len(jobs) > 2:
        raise SystemExit('two tickets a lane at most')
    seen = 0
    while any(n in t.name for t in QUEUE.iterdir() for n in FIRST):      # no ticket while one of theirs stands
        if seen % 600 == 0:
            note('%s not queued yet, tickets of the closing lanes stand' % ' '.join(j[1] for j in jobs))
        if time.strftime('%H:%M') >= LATEST:
            raise SystemExit('not started, it is past ' + LATEST)
        time.sleep(5)
        seen += 5
    now, tickets = time.time(), []
    for i, j in enumerate(jobs):
        t = QUEUE / ('%s-qf-unionnoise.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime(now + i)))
        t.write_text('qf-unionnoise %s pid %d\n' % (j[1], os.getpid()))
        tickets.append(t)
        subprocess.run([sys.executable, '-I', '-B', str(pathlib.Path(__file__).with_name('guard.py')), 'start', str(os.getpid()),
                        str(t), str(LOCK)], check=True)
    try:
        for j, t in zip(jobs, tickets):
            need = 27.0 if j[0] == 'stack' else float(j[2])
            acquire(t, j[1], need)
            try:
                note('%s starts, %.1f GB available' % (j[1], free_gb()))
                if j[0] == 'stack':
                    ok = job_stack(j[1], j[2], j[3], j[4:])
                else:
                    rc, stopped, lowest, peak = run_watched(j[3:], dict(os.environ), WORK / (j[1] + '.log'))
                    note('%s exit %d lowest %.1f GB peak %.1f GB %s' % (j[1], rc, lowest, peak, stopped))
                    ok = rc == 0 and not stopped
            finally:
                release(t)
            if not ok:
                note('batch ended after %s, a failure' % j[1])
                return 1
    finally:
        for t in tickets:
            t.unlink(missing_ok=True)
    note('batch done: %s' % batch)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
