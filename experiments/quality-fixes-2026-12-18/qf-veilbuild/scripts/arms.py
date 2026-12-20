"""qf-veilbuild: the depth window review's runner (qf-review-depthwin/scripts/arms.py), copied with this lane's
paths, ticket and builds (c22 = candidate 22's package; others from qf-veilseam/builds). Added: a value
`@WORK` in KEY=VALUE is the arm's work folder; the log records wall time and the process tree's peak
working set (indicative only).

The review's notes follow.
qf-depthwin: the review qf-review-fusion's runner (arms.py) with this lane's paths, ticket and builds: render arms of one capture, one switch at a time, outside the library.

Adapted from the lane's restack.py (the desktop's four-shot environment at its defaults, as the lane's renders
ran), with the reviewer's paths, ticket name and a choice of build. Each arm writes into its own work folder
under C:/strehl-scratch/impl/qf-depthwin/work/<tag>/ (private STREHL_CACHE_DIR, scratch LOCALAPPDATA,
master.tiff, result.depth.tif, highlight report, log). The capture's listing is compared before and after.

    python -I arms.py <batch file>

Batch lines (`#` starts a comment):
    stack <tag> <c19|c20> <capture> [KEY=VALUE ...]      KEY=- removes a variable; WARPMAP=<file> copies the
                                                         file into the work folder and names it STREHL_WARPMAP
    develop <tag> <c19|c20> <master.tiff> <recipe.json> <speed>   HDR export as the lane's (Rec.2020, quality
                                                         100), out to the work folder; the master is read only

Machine rules (the root's brief): a ticket `<UTC time>-qf-depthwin.txt` in locks/queue; start only when it
is the oldest, no gpu.lock, no quiet.flag, idle_s >= 300, wow = 0 and 27 GB available; then mkdir gpu.lock with
owner.txt. A watchdog stops the render (its own process tree, by pid) under 10 GB available or when the owner
comes back, and the batch ends. Lock and ticket removed when the job ends, also when it fails.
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

EXES = {'c22': r'C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe',
        # The depth window review's build with STREHL_QF_PLANE_WINDOW (its halves): witnesses only.
        'rv2': r'C:\strehl-scratch\impl\qf-review-depthwin\builds\rv2\strehl-cli.exe'}
for _d in pathlib.Path('C:/strehl-scratch/impl/qf-veilseam/builds').glob('*/strehl-cli.exe'):
    EXES[_d.parent.name] = str(_d)
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-veilseam')
WORK, LOCAL, LEDGER = ROOT / 'work', ROOT / 'local', ROOT / 'ledger.txt'
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
OWNER_AREAS = [pathlib.Path('D:/StrehlCaptures'), pathlib.Path(os.environ['LOCALAPPDATA']),
               pathlib.Path('C:/Users/chris/Pictures/Strehl'), pathlib.Path('D:/edited'),
               pathlib.Path('C:/strehl-scratch/impl/restack'), pathlib.Path('C:/strehl-scratch/impl/integration'),
               pathlib.Path('C:/strehl-scratch/impl/qf-review-depthwin'), pathlib.Path('C:/strehl-scratch/impl/rig'),
               pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-depthwin')]
KILL_UNDER, NEED = 10.0, 27.0


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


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
        lowest, last, stopped = None, 0.0, ''
        t0, peak = time.time(), 0
        while p.poll() is None:
            fg = free_gb()
            lowest = fg if lowest is None else min(lowest, fg)
            try:
                peak = max(peak, sum(q.memory_info().rss for q in [ps] + ps.children(recursive=True)))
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
        log.write('\nexit %d stopped %r lowest_available_gb %s end %s wall_s %.1f peak_rss_gb %.2f\n' % (
            p.returncode, stopped, None if lowest is None else round(lowest, 1), time.strftime('%Y-%m-%d %H:%M:%S'),
            time.time() - t0, peak / 2 ** 30))
    return p.returncode, stopped, lowest


def ready():
    i, w = idle()
    return i >= 300 and w == 0 and free_gb() >= NEED and not QUIET.exists(), (i, w, free_gb())


def acquire(tag):
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-qf-veilbuild.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-veilbuild %s\n' % tag)
    waited = 0
    while True:
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists():
            ok, state = ready()
            if ok:
                try:
                    LOCK.mkdir()
                    (LOCK / 'owner.txt').write_text('qf-veilbuild %s %s\n' % (
                        tag, time.strftime('%Y-%m-%d %H:%M:%S')))
                    ok, state = ready()
                    if ok:
                        note('%s lock taken: idle_s %d wow %d available %.1f GB' % ((tag,) + state))
                        return ticket
                    (LOCK / 'owner.txt').unlink(missing_ok=True)
                    LOCK.rmdir()
                except FileExistsError:
                    pass
        if waited % 600 == 0:
            note('%s waiting: oldest %s lock %s quiet %s state %s' % (
                tag, names[0] if names else None, LOCK.exists(), QUIET.exists(), ready()[1]))
        time.sleep(20)
        waited += 20


def release(ticket):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError as e:
        note('lock not removed: %s' % e)
    ticket.unlink(missing_ok=True)


def job_stack(tag, build, capture, kv):
    work = WORK / tag
    refuse_owner_area(work, LOCAL)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    cache = work / 'cache'
    cache.mkdir()
    env = base_env(work, cache)
    wfrom = kv.pop('WARPMAP', None)
    cfrom = kv.pop('CACHEFROM', None)
    if cfrom:
        # The other arm's solved maps, copied into this run's empty cache folder under their own names (the
        # cache key), so this run reads the same alignment. Only warp maps: the cutoff store stays empty.
        got = sorted(pathlib.Path(cfrom).glob('*.warpmap.txt'))
        if not got:
            raise SystemExit('CACHEFROM %s holds no warp map' % cfrom)
        for m in got:
            shutil.copyfile(m, cache / m.name)
    argv = [x for x in kv.pop('ARGV', '').split(',') if x]
    if wfrom:
        shutil.copyfile(wfrom, work / 'warpmap.txt')
        env['STREHL_WARPMAP'] = str(work / 'warpmap.txt')
    for k, v in kv.items():
        if v == '-':
            env.pop(k, None)
        else:
            env[k] = v.replace('@WORK', str(work))
    before = listing(capture)
    master, result = work / 'master.tiff', work / 'result.tiff'
    cmd = [EXES[build], 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result),
           '--linear-master', str(master)] + argv
    rc, stopped, lowest = run_watched(cmd, env, work / 'stack.log')
    same = before == listing(capture)
    digest = sha(master) if master.exists() and rc == 0 and not stopped else None
    result.unlink(missing_ok=True)
    maps = sorted(cache.glob('*.warpmap.txt'))
    for m in maps:
        shutil.copyfile(m, work / m.name)
    shutil.rmtree(cache, ignore_errors=True)
    info = {'tag': tag, 'build': build, 'exe_sha256': sha(EXES[build]), 'capture': capture, 'exit': rc,
            'stopped': stopped, 'master_sha256': digest, 'input_unchanged': same,
            'lowest_available_gb': None if lowest is None else round(lowest, 1), 'set': kv, 'warpmap_from': wfrom, 'cache_from': cfrom,
            'maps': {m.name: sha(work / m.name) for m in maps}}
    (work / 'stack.json').write_text(json.dumps(info, indent=1))
    note('%s %s stack exit %d master %s input-unchanged %s lowest-available-gb %s set %s warpmap %s cachefrom %s %s' % (
        tag, build, rc, digest, same, info['lowest_available_gb'], kv, wfrom, cfrom, stopped))
    return rc == 0 and not stopped and same, bool(stopped and 'owner' in stopped)


def job_develop(tag, build, master, recipe, speed):
    work = WORK / tag
    refuse_owner_area(work, LOCAL)
    work.mkdir(parents=True, exist_ok=True)
    out = work / 'export.avif'
    out.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(LOCAL)
    st = os.stat(master)
    cmd = [EXES[build], 'develop', master, '--recipe', recipe, '--hdr', '--color-space', 'rec2020', '--quality',
           '100', '--speed', str(speed), '--out', str(out)]
    rc, stopped, lowest = run_watched(cmd, env, work / 'develop.log')
    st2 = os.stat(master)
    same = (st.st_size, st.st_mtime_ns) == (st2.st_size, st2.st_mtime_ns)
    digest = sha(out) if out.exists() and rc == 0 and not stopped else None
    note('%s %s develop exit %d out %s sha256 %s master-unchanged %s %s' % (tag, build, rc, out, digest, same,
                                                                           stopped))
    return rc == 0 and not stopped and same, bool(stopped and 'owner' in stopped)


def main(batch):
    jobs = []
    for line in open(batch, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if line:
            jobs.append(line.split())
    WORK.mkdir(parents=True, exist_ok=True)
    for j in jobs:
        tag = j[1]
        tries = 0
        while True:
            ticket = acquire(tag)
            try:
                if j[0] == 'develop':
                    ok, owner = job_develop(tag, j[2], j[3], j[4], j[5])
                else:
                    ok, owner = job_stack(tag, j[2], j[3], dict(x.split('=', 1) for x in j[4:]))
            finally:
                release(ticket)
            wd = False
            sj = WORK / tag / 'stack.json'
            if j[0] == 'stack' and sj.exists():
                wd = 'watchdog' in (json.loads(sj.read_text()).get('stopped') or '')
            if wd and tries < 2:
                # Stopped by the memory watchdog (another program's memory, not this run's own: see the log's
                # peak): discard and run it again from nothing once memory is back (acquire waits for 27 GB).
                tries += 1
                note('%s stopped by the memory watchdog: waiting to run it again (try %d)' % (tag, tries + 1))
                continue
            if not owner:
                break
            # The owner came back: discard the stopped run and wait for them to leave again (no picture is
            # skipped; the run starts over from nothing).
            note('%s stopped by the owner\'s return: waiting to run it again' % tag)
        if not ok:
            note('batch ended after %s (owner back or a failure)' % tag)
            return 1
    note('batch done: %s' % batch)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
