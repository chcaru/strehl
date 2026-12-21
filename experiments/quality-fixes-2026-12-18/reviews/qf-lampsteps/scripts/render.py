"""qf-lampsteps, question 3: renders and exports for the light-step pairs, with candidate 22's package for the
stack and the qf-clidevelop build (head fb8c0703b) for the exports at the owner's presets. Adapted from
qf-restack's restack.py (the integration's `gate` environment: the desktop's defaults for a four-shot capture).

    python -I render.py <batch file>

Batch lines (`#` starts a comment):
    stack   <tag> <capture> [KEY=VALUE ...] [MAP_FROM=<map file>] [EXE=<strehl-cli.exe>]
    develop <tag> <master.tiff> <preset name> <out.avif> [extra develop arguments ...]

Rules (the lane sheet, addendum of 2026-12-20): a ticket `<UTC time>-qf-review-lampsteps.txt` in locks/queue for each
job; wait until it is the oldest, no gpu.lock and no quiet.flag; mkdir gpu.lock with owner.txt; start only with
27 GB available (stack) or 12 GB (develop), idle_s >= 300 and wow = 0; a watchdog stops the job (its own process
tree, by pid) under 10 GB available or when the owner comes back. The lock and ticket are removed when the job
ends, also when it fails. The capture's listing (name, size, mtime) is compared before and after. Work folders:
C:/strehl-scratch/impl/qf-review-lampsteps/work/<tag>/ (cache, map, logs, master).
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

EXE = r'C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe'
DEV = r'C:\strehl-scratch\impl\qf-lampsteps\clidev\target\release\strehl.exe'
PRESETS = r'C:\strehl-scratch\impl\qf-lampsteps\export-presets.json'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
WORK = pathlib.Path('C:/strehl-scratch/impl/qf-review-lampsteps/work')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/qf-review-lampsteps/local')
LEDGER = pathlib.Path('C:/strehl-scratch/impl/qf-review-lampsteps/ledger.txt')
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
OWNER_AREAS = [pathlib.Path('D:/StrehlCaptures'), pathlib.Path(os.environ['LOCALAPPDATA']),
               pathlib.Path('C:/Users/chris/Pictures/Strehl'), pathlib.Path('D:/edited'),
               pathlib.Path('C:/strehl-scratch/impl/rig')]
# qf-rigsessions' scratch (its folder name is set outside this file): read only too.
if os.environ.get('QF_RIGSESSIONS_SCRATCH'):
    OWNER_AREAS.append(pathlib.Path(os.environ['QF_RIGSESSIONS_SCRATCH']))
KILL_UNDER = 10.0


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
    if d.is_file():
        s = d.stat()
        return [(d.name, s.st_size, s.st_mtime_ns)]
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.rglob('*'))]


def inside(child, parent):
    c, p = os.path.normcase(os.path.realpath(str(child))), os.path.normcase(os.path.realpath(str(parent)))
    return c == p or c.startswith(p.rstrip('\\/') + os.sep)


def refuse_owner_area(*paths):
    for x in paths:
        for a in OWNER_AREAS:
            if inside(x, a):
                raise SystemExit('REFUSED: %s is inside a read-only area %s' % (x, a))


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
    # No STREHL_WARPMAP: it must name an existing map (merge_cmd.rs alignment_for_observed). The render solves
    # its own alignment as the desktop does and keeps it in the private STREHL_CACHE_DIR (qf-restack's route,
    # its identity control); the capture's listing is compared before and after.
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
        log.write('\nexit %d stopped %r lowest_available_gb %s peak_private_gb %.2f end %s\n' % (
            p.returncode, stopped, None if lowest is None else round(lowest, 1), peak / 2 ** 30,
            time.strftime('%Y-%m-%d %H:%M:%S')))
    return p.returncode, stopped, lowest, peak / 2 ** 30


def acquire(tag, need_gb):
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-qf-review-lampsteps.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-review-lampsteps %s\n' % tag)
    waited = 0
    while True:
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists():
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        if waited % 600 == 0:
            note('%s waiting for the queue: oldest %s lock %s quiet %s' % (
                tag, names[0] if names else None, LOCK.exists(), QUIET.exists()))
        time.sleep(20)
        waited += 20
    (LOCK / 'owner.txt').write_text('qf-review-lampsteps %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    waited = 0
    while True:
        i, w = idle()
        fg = free_gb()
        if i >= 300 and w == 0 and fg >= need_gb and not QUIET.exists():
            return ticket
        if waited % 600 == 0:
            note('%s lock held, waiting: idle_s %d wow %d available %.1f GB quiet %s' % (tag, i, w, fg, QUIET.exists()))
        time.sleep(30)
        waited += 30


def release(ticket):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError as e:
        note('lock not removed: %s' % e)
    ticket.unlink(missing_ok=True)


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
    exe = kv.pop('EXE', EXE)
    map_from = kv.pop('MAP_FROM', None)
    if map_from:
        # An arm of a stack already rendered: that render's own solved map, named by STREHL_WARPMAP, so the
        # arms differ in their frames only.
        shutil.copyfile(map_from, work / 'warpmap.txt')
        env['STREHL_WARPMAP'] = str(work / 'warpmap.txt')
        note('%s map copied from %s (sha256 %s)' % (tag, map_from, sha(work / 'warpmap.txt')[:16]))
    for k, v in kv.items():
        if v == '-':
            env.pop(k, None)
        else:
            env[k] = v
    before = listing(capture)
    master, result = work / 'master.tiff', work / 'result.tiff'
    cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master)]
    rc, stopped, lowest, peak = run_watched(cmd, env, work / 'stack.log')
    same = before == listing(capture)
    digest = sha(master) if master.exists() and rc == 0 and not stopped else None
    info = {'tag': tag, 'capture': capture, 'exe': exe, 'exe_sha256': sha(exe), 'exit': rc, 'stopped': stopped,
            'master_sha256': digest, 'input_unchanged': same,
            'lowest_available_gb': None if lowest is None else round(lowest, 1), 'peak_private_gb': round(peak, 2),
            'set': kv}
    (work / 'stack.json').write_text(json.dumps(info, indent=1))
    note('%s stack exit %d master %s input-unchanged %s lowest-available-gb %s peak-private-gb %.2f %s' % (
        tag, rc, digest, same, info['lowest_available_gb'], peak, stopped))
    if not map_from:
        maps = sorted(cache.glob('**/*.warpmap.txt'))
        for m in maps:
            shutil.copyfile(m, work / m.name)
        note('%s solved map(s) kept from the private cache: %s' % (
            tag, ', '.join('%s %s' % (m.name, sha(m)[:16]) for m in maps) or 'NONE'))
    shutil.rmtree(cache, ignore_errors=True)
    return rc == 0 and not stopped and same, bool(stopped and 'owner' in stopped)


def job_develop(tag, master, preset, out, extra):
    work = WORK / tag
    refuse_owner_area(work, out)
    work.mkdir(parents=True, exist_ok=True)
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(LOCAL)
    before = listing(master)
    cmd = [DEV, 'develop', master, '--export-presets', PRESETS, '--preset', preset, '--out', str(out)] + extra
    rc, stopped, lowest, peak = run_watched(cmd, env, work / ('develop-%s.log' % preset))
    same = before == listing(master)
    digest = sha(out) if out.exists() and rc == 0 and not stopped else None
    note('%s develop %s exit %d out %s sha256 %s master-unchanged %s %s' % (
        tag, preset, rc, out, digest, same, stopped))
    return rc == 0 and not stopped and same, bool(stopped and 'owner' in stopped)


def main(batch):
    jobs = []
    for line in open(batch, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if line:
            jobs.append(line.split())
    WORK.mkdir(parents=True, exist_ok=True)
    for j in jobs:
        kind, tag = j[0], j[1]
        need = 27.0 if kind == 'stack' else 12.0
        ticket = acquire(tag, need)
        try:
            note('%s start (%s)' % (tag, kind))
            if kind == 'stack':
                ok, owner = job_stack(tag, j[2], dict(x.split('=', 1) for x in j[3:]))
            elif kind == 'develop':
                ok, owner = job_develop(tag, j[2], j[3], j[4], j[5:])
            else:
                raise SystemExit('unknown job %s' % kind)
        finally:
            release(ticket)
        if owner or not ok:
            note('batch ended after %s (owner back or a failure)' % tag)
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
