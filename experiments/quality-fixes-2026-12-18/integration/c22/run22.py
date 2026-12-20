"""Candidate 22 (a copy of run21.py; c22 work folders, EXE=c21 for candidate 21's package c21b, EXE=c22 for
candidate 22's package). Candidate 21 (integration lane): identity renders and the CPU-fold arms, from lane qf-pinned's cpufold.py (read and
copied, 2026-12-19). Two modes: with C21_UNDER_FLAG=1 a job starts only while the root's quiet.flag exists and the
watchdog stops at 5 GB; without it a job starts only while no quiet.flag exists and stops at 10 GB. Either way it
starts with 27 GB available, the owner away (idle_s >= 300, wow 0), no gpu.lock and no cargo or rustc running.
A stack line names EXE=c20 or EXE=c21 (the packages' CLIs). The lane's text follows.

qf-pinned: the four-shot CPU fold proofs, to run ONLY under the root's quiet flag (the root creates it and says so). Adapted from the lane's run.py: a job starts only while quiet.flag EXISTS (the opposite of run.py), and the watchdog stops at QFP_KILL_UNDER GB available (default 10; the root may lower it, as it did to 5 for lane qf-fusion). A stack line may name EXE=c20 for candidate 20's package. Not started by the lane. qf-restack's text follows.
package, outside the library. Adapted from the integration's render20.py (preset `gate`: the desktop's
environment for a four-shot capture with every setting at its default, as recorded in projects.json for these
runs), with the alignment isolated by STREHL_WARPMAP: `strehl align --out <scratch map>` first (STREHL_PIXEL_SHIFT
set, so it solves the member-1 plane list the render aligns), then `strehl stack` reading that map.

    python -I restack.py <batch file>

Batch lines (`#` starts a comment):
    stack   <tag> <capture> <out dir> [KEY=VALUE ...] [MAP_FROM=<map file>]
    develop <tag> <master.tiff> <recipe.json> <speed> <out.avif>
    pixshift <tag> <capture> <on|off>      (strehl pixel-shift --json, CPU only, no lock needed but gated)

Rules (the root's brief): a ticket `<UTC time>-qf-pinned.txt` in locks/queue for each job; wait until it is the
oldest, no gpu.lock and no quiet.flag; mkdir gpu.lock with owner.txt; the job starts only with 27 GB available
(stack) or 12 GB (develop, pixshift), idle_s >= 300 and wow = 0; a watchdog stops it (its own process tree, by
pid) under 10 GB available or when the owner comes back (idle_s < 60 or wow), and the batch then ends. Lock and
ticket removed when the job ends, also when it fails. The capture's listing (name, size, mtime) is compared
before and after. The work folder (cache, map, logs) is C:/strehl-scratch/impl/qf-pinned/work/<tag>/.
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

EXE = os.environ.get('QFP_EXE', r'C:\strehl-scratch\impl\wt\qf-pinned\target\release\strehl.exe')
C20 = r'C:\strehl-scratch\impl\integration\c20\package\strehl-cli.exe'
C21 = r'C:\strehl-scratch\impl\integration\c21b\package\strehl-cli.exe'  # candidate 21 (installed 12-19)
C22 = r'C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe'
UNDER_FLAG = os.environ.get('C21_UNDER_FLAG') == '1'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
WORK = pathlib.Path('C:/strehl-scratch/impl/integration/c22/work')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/integration/c22/local')
LEDGER = pathlib.Path('C:/strehl-scratch/impl/integration/c22/ledger.txt')
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
OWNER_AREAS = [pathlib.Path('D:/StrehlCaptures'), pathlib.Path(os.environ['LOCALAPPDATA']),
               pathlib.Path('C:/Users/chris/Pictures/Strehl'), pathlib.Path('D:/edited')]
# The root's lines for candidate 21's night: 5 GB for the four-shot CPU-fold arms under the flag, 10 GB otherwise
# (set per job in job_stack).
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


def run_watched(cmd, env, log_path, mode='w'):
    """Runs cmd with output to log_path; returns (exit, stopped, lowest GB, peak private GB)."""
    with open(log_path, mode, encoding='utf-8', errors='replace') as log:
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
    ticket = QUEUE / ('%s-integration-c22.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('integration c22 %s\n' % tag)
    waited = 0
    while True:
        names = sorted(t.name for t in QUEUE.iterdir())
        # Under the root's flag other lanes' tickets cannot move: they are not waited for (a gpu.lock is).
        first = UNDER_FLAG or (names and names[0] == ticket.name)
        if first and QUIET.exists() == UNDER_FLAG and not LOCK.exists():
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
    (LOCK / 'owner.txt').write_text('integration c22 %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    waited = 0
    while True:
        i, w = idle()
        fg = free_gb()
        builds = [q.info['name'] for q in psutil.process_iter(['name'])
                  if (q.info['name'] or '').lower() in ('cargo.exe', 'rustc.exe')]
        if i >= 300 and w == 0 and fg >= need_gb and QUIET.exists() == UNDER_FLAG and not builds:
            probe = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                    r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
            note('%s start probe: %s available %.1f GB, no cargo or rustc running' % (tag, probe.stdout.strip(), fg))
            return ticket
        if waited % 600 == 0:
            note('%s lock held, waiting: idle_s %d wow %d available %.1f GB quiet %s builds running %d' % (
                tag, i, w, fg, QUIET.exists(), len(builds)))
        time.sleep(30)
        waited += 30


def release(ticket):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError as e:
        note('lock not removed: %s' % e)
    ticket.unlink(missing_ok=True)


def group_lines(log_path):
    keep = []
    for line in open(log_path, encoding='utf-8', errors='replace'):
        if line.startswith(('four-shot groups:', 'group journal', 'group check', 'alignment       :',
                            'pixel shift     : frame')) or 'align-result' in line:
            keep.append(line.strip()[:400])
    return keep


def job_stack(tag, capture, outdir, kv):
    work = WORK / tag
    outdir = pathlib.Path(outdir)
    refuse_owner_area(work, outdir, LOCAL)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    outdir.mkdir(parents=True, exist_ok=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    cache = work / 'cache'
    cache.mkdir()
    env = base_env(work, cache)
    map_from = kv.pop('MAP_FROM', None)
    global KILL_UNDER
    KILL_UNDER = 5.0 if UNDER_FLAG and kv.get('STREHL_GPU_FOLD') == 'off' else 10.0
    note('%s stop line %.0f GB' % (tag, KILL_UNDER))
    exe = {'c20': C20, 'c21': C21, 'c22': C22}[kv.pop('EXE')]
    region_recipe = kv.pop('REGION_RECIPE', None)
    for k, v in kv.items():
        if v == '-':
            env.pop(k, None)
        else:
            env[k] = v
    wmap = work / 'warpmap.txt'
    before = listing(capture)
    if map_from:
        # An arm of a stack already rendered: the alignment that render solved, named by STREHL_WARPMAP.
        shutil.copyfile(map_from, wmap)
        note('%s map copied from %s (sha256 %s)' % (tag, map_from, sha(wmap)[:16]))
        env['STREHL_WARPMAP'] = str(wmap)
    # Otherwise the render solves its own alignment, as the desktop's does, and writes the map only into its
    # private STREHL_CACHE_DIR (the `align --out` route failed the identity control: `strehl align` solves the
    # ordinary map, the render's own solve the in-focus one; evidence/warpmap-route/).
    master, result = outdir / 'master.tiff', work / 'result.tiff'
    for x in (master, result):
        x.unlink(missing_ok=True)
    cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master)]
    if region_recipe:
        cmd += ['--region-recipe', region_recipe]
    rc, stopped, lowest, peak = run_watched(cmd, env, work / 'stack.log')
    same = before == listing(capture)
    digest = sha(master) if master.exists() and rc == 0 and not stopped else None
    if digest:
        shutil.copyfile(work / 'stack.log', outdir / 'render.log')
        for extra in ('result.four-shot-groups.json',):
            if (work / extra).exists():
                shutil.copyfile(work / extra, outdir / extra)
    info = {'tag': tag, 'capture': capture, 'exit': rc, 'stopped': stopped,
            'exe_used': exe, 'exe_used_sha256': sha(exe), 'master': str(master), 'master_sha256': digest, 'input_unchanged': same,
            'lowest_available_gb': None if lowest is None else round(lowest, 1), 'peak_private_gb': round(peak, 2),
            'set': kv, 'map_from': map_from, 'map_sha256': sha(wmap) if wmap.exists() else None, 'warpmap_env': env.get('STREHL_WARPMAP'),
            'groups': group_lines(work / 'stack.log')}
    (work / 'stack.json').write_text(json.dumps(info, indent=1))
    note('%s stack exit %d master %s input-unchanged %s lowest-available-gb %s peak-private-gb %.2f %s' % (
        tag, rc, digest, same, info['lowest_available_gb'], peak, stopped))
    for g in info['groups']:
        if g.startswith(('four-shot groups:', 'group journal', 'group check')):
            note('%s   %s' % (tag, g[:300]))
    if not map_from:
        maps = sorted(cache.glob('*.warpmap.txt'))
        for m in maps:
            shutil.copyfile(m, work / m.name)
        note('%s solved map(s) kept from the private cache: %s' % (
            tag, ', '.join('%s %s' % (m.name, sha(m)[:16]) for m in maps) or 'NONE'))
    shutil.rmtree(cache, ignore_errors=True)
    return rc == 0 and not stopped and same, bool(stopped and 'owner' in stopped)


def job_develop(tag, master, recipe, speed, out):
    work = WORK / tag
    refuse_owner_area(work, out)
    work.mkdir(parents=True, exist_ok=True)
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(LOCAL)
    before = listing(master)
    cmd = [EXE, 'develop', master, '--recipe', recipe, '--hdr', '--color-space', 'rec2020', '--quality', '100',
           '--speed', str(speed), '--out', str(out)]
    rc, stopped, lowest, peak = run_watched(cmd, env, work / 'develop.log')
    same = before == listing(master)
    digest = sha(out) if out.exists() and rc == 0 and not stopped else None
    note('%s develop exit %d out %s bytes %s sha256 %s master-unchanged %s recipe %s speed %s %s' % (
        tag, rc, out, out.stat().st_size if out.exists() else None, digest, same, recipe, speed, stopped))
    return rc == 0 and not stopped and same, bool(stopped and 'owner' in stopped)


def job_pixshift(tag, capture, arm):
    work = WORK / 'pixshift'
    work.mkdir(parents=True, exist_ok=True)
    cache = work / ('cache-%s' % tag)
    cache.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(LOCAL), 'STREHL_GPU_FOLD': 'off',
                'RAYON_NUM_THREADS': '8', 'STREHL_GROUP_CHECK_GAIN': arm})
    before = listing(capture)
    out = work / ('%s-%s.json' % (tag, arm))
    rc, stopped, lowest, peak = run_watched([EXE, 'pixel-shift', capture, '--json', str(out)], env,
                                            work / ('%s-%s.txt' % (tag, arm)))
    same = before == listing(capture)
    note('%s pixel-shift %s exit %d input-unchanged %s %s' % (tag, arm, rc, same, stopped))
    shutil.rmtree(cache, ignore_errors=True)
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
                ok, owner = job_stack(tag, j[2], j[3], dict(x.split('=', 1) for x in j[4:]))
            elif kind == 'develop':
                ok, owner = job_develop(tag, j[2], j[3], j[4], j[5])
            elif kind == 'pixshift':
                ok, owner = job_pixshift(tag, j[2], j[3])
            else:
                raise SystemExit('unknown job %s' % kind)
        finally:
            release(ticket)
        if owner or not ok:
            note('batch ended after %s (owner back or a failure)' % tag)
            return 1
    note('batch done: %s' % batch)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
