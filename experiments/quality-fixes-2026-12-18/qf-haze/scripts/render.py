"""Lane qf-haze: renders. Copied from the finish lane's render.py and changed only in its lane name, its scratch paths and the program (this
lane's build; QF_EXE names another). That file was copied from ../qf-step34/scripts/render.py and changed
only in its paths, its lane name, the package (c23) and the owner rule: by the root's ruling of this round a render may
run while the PC is in use (always below normal priority), so it neither waits for an idle PC nor stops for its use.

    python -I render.py <batch file>

The cache's JSON files (the stored restoration cutoffs, the highlight plan) are kept beside the map.

Batch lines (`#` starts a comment):
    stack   <tag> <capture> <out dir> [KEY=VALUE ...] [MAP_FROM=<map file>]

The environment is the desktop's for a four-shot capture with every setting at its default (jobs.rs
`render_command`), plus the round's memory limits. With no MAP_FROM the render solves its own alignment into a
private STREHL_CACHE_DIR (a fresh map for that arm; `strehl align --out` cannot make the in-focus map, review
qf-restack section 5), and the solved map is kept. With MAP_FROM that map is copied into the work folder and named
by STREHL_WARPMAP. A KEY of `-` removes it. STREHL_OPTICAL_RESTORE=off or STREHL_OPTICAL_RESTORE_CUTOFF=r,g,b set
the matched restoration.

Rules (lane sheet of 2026-12-19 and its addendum): a ticket `<UTC time>-qf-javanicafinish.txt` in locks/queue for each job;
wait until it is the oldest, no gpu.lock and no quiet.flag; mkdir gpu.lock with owner.txt; the job starts only with
27 GB available, idle_s >= 300 and wow = 0; a watchdog stops it (its own process tree, by pid) under 10 GB
available or when the owner comes back (idle_s < 60 or wow), and the batch then ends. Lock and ticket removed when
the job ends, also when it fails. The capture's listing (name, size, mtime) is compared before and after.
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

EXE = os.environ.get('QF_EXE') or r'C:\strehl-scratch\impl\qf-haze\target\release\strehl.exe'      # another lane's built program, by name
LOCKS = pathlib.Path(os.environ.get('QF_LOCKS_TEST') or 'C:/strehl-scratch/impl/locks')      # the variable is for guard.py's own test
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
WORK = pathlib.Path('C:/strehl-scratch/impl/qf-haze/work')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/qf-haze/local')
LEDGER = pathlib.Path('C:/strehl-scratch/impl/qf-haze/ledger.txt')
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
OWNER_AREAS = [pathlib.Path('D:/StrehlCaptures'), pathlib.Path(os.environ['LOCALAPPDATA']),
               pathlib.Path('C:/Users/chris/Pictures/Strehl'), pathlib.Path('D:/edited')]
KILL_UNDER = 10.0
# The root's quiet.flag of 2026-12-19 03:21 is raised for this lane: QF_FLAG_IS_MINE=1 lets its jobs run under it.
FLAG_IS_MINE = os.environ.get('QF_FLAG_IS_MINE') == '1'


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
                if False:       # the owner rule of this round, see the top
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
    # QF_TICKET: this lane's own ticket of a run that was started again before its turn came
    ticket = QUEUE / (os.environ.pop('QF_TICKET', None) or '%s-qf-haze-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), os.getpid()))      # the pid: two jobs of one second shared a ticket on 12-22, and one waited for ever
    ticket.write_text('qf-haze %s pid %d\n' % (tag, os.getpid()))
    # guard.py gives the lock and the ticket back if this process is ended from outside
    subprocess.run([sys.executable, '-I', '-B', str(pathlib.Path(__file__).with_name('guard.py')), 'start', str(os.getpid()), str(ticket), str(LOCK)], check=True)
    waited = 0
    while True:
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and (FLAG_IS_MINE or not QUIET.exists()) and not LOCK.exists():
            try:
                # made under another name with its owner inside, then renamed: the lock never stands without a name and a pid
                mine = LOCK.with_name('gpu.lock.%d' % os.getpid())
                mine.mkdir()
                (mine / 'owner.txt').write_text('qf-haze %s pid %d %s\n' % (tag, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                os.rename(mine, LOCK)
                break
            except OSError:
                shutil.rmtree(mine, ignore_errors=True)
        if waited % 600 == 0:
            note('%s waiting for the queue: oldest %s lock %s quiet %s' % (
                tag, names[0] if names else None, LOCK.exists(), QUIET.exists()))
        time.sleep(20)
        waited += 20
    waited = 0
    while True:
        i, w = idle()
        fg = free_gb()
        if fg >= need_gb and (FLAG_IS_MINE or not QUIET.exists()):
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


def group_lines(log_path):
    keep = []
    for line in open(log_path, encoding='utf-8', errors='replace'):
        low = line.lower()
        if line.startswith(('four-shot groups:', 'group journal', 'group check', 'alignment       :',
                            'pixel shift     : frame')) or 'align-result' in line or 'optical-restore' in low \
                or 'cutoff' in low or 'restor' in low[:40] or 'folded' in low[:40]:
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
    # STORE_FROM: a hand-written restoration cutoff store put in the private cache before the render (the
    # review's test of a desktop master: its stored fit, written by hand from the desktop's log).
    store_from = kv.pop('STORE_FROM', None)
    if store_from:
        shutil.copyfile(store_from, cache / 'optical-cutoffs.json')
        note('%s cutoff store copied from %s' % (tag, store_from))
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
    master, result = outdir / 'master.tiff', outdir / 'result.tiff'
    for x in (master, result):
        x.unlink(missing_ok=True)
    cmd = [EXE, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master)]
    rc, stopped, lowest, peak = run_watched(cmd, env, work / 'stack.log')
    same = before == listing(capture)
    digest = sha(master) if master.exists() and rc == 0 and not stopped else None
    if digest:
        shutil.copyfile(work / 'stack.log', outdir / 'render.log')
        for extra in ('result.four-shot-groups.json',):
            if (work / extra).exists():
                shutil.copyfile(work / extra, outdir / extra)
    info = {'tag': tag, 'capture': capture, 'exe': EXE, 'exe_sha256': sha(EXE), 'exit': rc, 'stopped': stopped,
            'master': str(master), 'master_sha256': digest, 'input_unchanged': same,
            'lowest_available_gb': None if lowest is None else round(lowest, 1), 'peak_private_gb': round(peak, 2),
            'set': kv, 'map_from': map_from, 'map_sha256': sha(wmap) if wmap.exists() else None, 'warpmap_env': env.get('STREHL_WARPMAP'),
            'groups': group_lines(work / 'stack.log')}
    (work / 'stack.json').write_text(json.dumps(info, indent=1))
    note('%s stack exit %d master %s input-unchanged %s lowest-available-gb %s peak-private-gb %.2f %s' % (
        tag, rc, digest, same, info['lowest_available_gb'], peak, stopped))
    for g in info['groups']:
        if g.startswith(('four-shot groups:', 'group journal', 'group check')) or 'cutoff' in g.lower():
            note('%s   %s' % (tag, g[:300]))
    if not map_from:
        maps = sorted(cache.glob('*.warpmap.txt'))
        for m in maps:
            shutil.copyfile(m, work / m.name)
        note('%s solved map(s) kept from the private cache: %s' % (
            tag, ', '.join('%s %s' % (m.name, sha(m)[:16]) for m in maps) or 'NONE'))
    for j in cache.rglob('*.json'):
        shutil.copyfile(j, work / ('cache-' + j.name))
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
        need = 27.0 if kind in ('stack', 'run') else 12.0
        ticket = acquire(tag, need)
        try:
            note('%s start (%s) with %s' % (tag, kind, EXE))
            if kind == 'stack':
                ok, owner = job_stack(tag, j[2], j[3], dict(x.split('=', 1) for x in j[4:]))
            elif kind == 'develop':
                ok, owner = job_develop(tag, j[2], j[3], j[4], j[5])
            elif kind == 'pixshift':
                ok, owner = job_pixshift(tag, j[2], j[3])
            elif kind == 'run':
                # any program of this lane that holds over 2 GB: run <tag> <log> <command ...>
                rc, stopped, lowest, peak = run_watched(j[3:], dict(os.environ), j[2])
                note('%s run exit %d lowest-available-gb %.1f peak-private-gb %.2f %s' % (tag, rc, lowest or -1, peak, stopped))
                ok, owner = rc == 0 and not stopped, False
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
