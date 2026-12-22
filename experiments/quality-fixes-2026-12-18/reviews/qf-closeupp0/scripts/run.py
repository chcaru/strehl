"""Review of qf-closeupp0: the runner, copied from the lane (paths, lane name and the candidate 23 binary changed).
idle rules, its watchdog) with paths and lane name changed, and these additions:

    python -I run.py <batch file>

    arm     <tag> <capture> [mkarm options]          copy an arm to arms\\<tag> (waits for 135 GB free on C:)
    drop    <tag>                                    delete arms\\<tag> (this lane's copies only)
    stack   <tag> <capture|arm:NAME> <out dir> [KEY=VALUE ...] [MAP_FROM=<map>]
    align   <tag> <capture|arm:NAME> [KEY=VALUE ...] the stack command stopped after its alignment (research switch
                                                     STREHL_ALIGN_INFOCUS_STOP: exit 1 with its own message is success)
    edges   <tag> <capture|arm:NAME>                 `strehl align --out` with its edge report: the ordinary ladder's
                                                     edges, held-out score, cycle floor (every pair measured afresh)

    develop <tag> <master> <recipe json> <out avif>  the owner's HDR export settings, speed 6

stack and align write the in-focus report (tiles, tracks, census) to work\\<tag>\\report unless REPORT=off. A job the
watchdog stops because the owner came back is queued again, up to 40 times; any other failure ends the batch.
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

EXE = r'C:\strehl-scratch\impl\integration\c23\package\strehl-cli.exe'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
WORK = pathlib.Path('C:/strehl-scratch/impl/qf-review-closeupp0/work')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/qf-review-closeupp0/local')
ARMS = pathlib.Path('C:/strehl-scratch/impl/qf-review-closeupp0/arms')
LEDGER = pathlib.Path('C:/strehl-scratch/impl/qf-review-closeupp0/ledger.txt')
MEMSW = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
OWNER_AREAS = [pathlib.Path('D:/StrehlCaptures'), pathlib.Path(os.environ['LOCALAPPDATA']),
               pathlib.Path('C:/Users/chris/Pictures/Strehl'), pathlib.Path('D:/edited')]
KILL_UNDER = 10.0
SHORT = ('align', 'edges')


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


def shape_env(env, capture):
    """A single-shot arm has no four-shot groups: the engine refuses `remosaic` there, so the two switches go."""
    rec = pathlib.Path(str(capture) + '.arm.json')
    if rec.exists() and json.loads(rec.read_text())['opts'].get('single') == '1':
        env.pop('STREHL_PIXEL_SHIFT', None)
        env.pop('STREHL_PIXEL_SHIFT_ASSEMBLY', None)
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
    """Queue, then take the lock only when this ticket is the oldest and memory allows. Up to 14:46 on 2026-12-21 it also
    waited for an idle PC; the round's rules then allowed renders beside the owner's work, at below-normal priority."""
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-qf-review-closeupp0.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-review-closeupp0 %s\n' % tag)
    waited = 0
    while True:
        names = sorted(t.name for t in QUEUE.iterdir())
        mine = bool(names) and names[0] == ticket.name
        i, w = idle() if mine else (0, 0)
        fg = free_gb()
        if mine and fg >= need_gb and not QUIET.exists() and not LOCK.exists():
            try:
                LOCK.mkdir()
            except FileExistsError:
                continue
            (LOCK / 'owner.txt').write_text('qf-review-closeupp0 %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
            return ticket
        if waited % 600 == 0:
            note('%s waits: oldest %s lock %s quiet %s idle_s %s wow %s available %.1f GB' % (
                tag, names[0] if names else None, LOCK.exists(), QUIET.exists(), i, w, fg))
        time.sleep(20)
        waited += 20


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
    env = shape_env(base_env(work, cache), capture)
    map_from = kv.pop('MAP_FROM', None)
    # STORE_FROM: a hand-written restoration cutoff store put in the private cache before the render (the
    # review's test of a desktop master: its stored fit, written by hand from the desktop's log).
    store_from = kv.pop('STORE_FROM', None)
    if store_from:
        shutil.copyfile(store_from, cache / 'optical-cutoffs.json')
        note('%s cutoff store copied from %s' % (tag, store_from))
    if kv.pop('REPORT', 'on') != 'off':
        env['STREHL_ALIGN_INFOCUS_REPORT'] = str(work / 'report')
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
    shutil.rmtree(cache, ignore_errors=True)
    return rc == 0 and not stopped and same, bool(stopped and 'owner' in stopped)


def job_align(tag, capture, kv, edges):
    work = WORK / tag
    refuse_owner_area(work, LOCAL)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    cache = work / 'cache'
    cache.mkdir()
    env = shape_env(base_env(work, cache), capture)
    env.update(kv)
    if edges:
        env['STREHL_ALIGN_EDGES_OUT'] = str(work / 'edges.json')
        env.pop('STREHL_ALIGN_TILES')
        cmd = [EXE, 'align', capture, '--out', str(work / 'ordinary.warpmap.txt')]
    else:
        env['STREHL_ALIGN_INFOCUS_REPORT'] = str(work / 'report')
        env['STREHL_ALIGN_INFOCUS_STOP'] = '1'
        cmd = [EXE, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(work / 'unused.tiff')]
    before = listing(capture)
    rc, stopped, lowest, peak = run_watched(cmd, env, work / 'align.log')
    same = before == listing(capture)
    text = (work / 'align.log').read_text(encoding='utf-8', errors='replace')
    good = rc == 0 if edges else (rc == 1 and 'stopped after the in-focus solve' in text)
    maps = sorted(cache.glob('*.warpmap.txt'))
    for m in maps:
        shutil.copyfile(m, work / ('ordinary.warpmap.txt' if len(maps) == 1 else m.name))
    shutil.rmtree(cache, ignore_errors=True)
    note('%s %s exit %d good %s input-unchanged %s lowest-available-gb %s peak-private-gb %.2f %s' % (
        tag, 'edges' if edges else 'align', rc, good, same, None if lowest is None else round(lowest, 1), peak, stopped))
    for line in text.splitlines():
        if 'census, span 4' in line or 'in-focus solve:' in line or 'held-out' in line or 'refused' in line:
            note('%s   %s' % (tag, line.strip()[:420]))
    return good and not stopped and same, bool(stopped and 'owner' in stopped)


def job_develop(tag, master, recipe, out):
    """The owner's HDR export: `develop --hdr --color-space rec2020 --quality 100`, speed 6, one recipe file."""
    work = WORK / tag
    out = pathlib.Path(out)
    refuse_owner_area(work, out, LOCAL)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    env = shape_env(base_env(work, work), master)
    before = listing(master)
    cmd = [EXE, 'develop', master, '--recipe', recipe, '--hdr', '--color-space', 'rec2020', '--quality', '100',
           '--speed', '6', '--out', str(out)]
    rc, stopped, lowest, peak = run_watched(cmd, env, work / 'develop.log')
    same = before == listing(master)
    note('%s develop exit %d %s input-unchanged %s lowest-available-gb %s peak-private-gb %.2f %s' % (
        tag, rc, sha(out)[:16] if rc == 0 and out.exists() else None, same, lowest and round(lowest, 1), peak, stopped))
    return rc == 0 and not stopped and same, bool(stopped and 'owner' in stopped)


def where(x):
    return str(ARMS / x[4:]) if x.startswith('arm:') else x


def main(batch):
    jobs = [x.split('#', 1)[0].split() for x in open(batch, encoding='utf-8')]
    jobs = [j for j in jobs if j]
    for d in (WORK, ARMS):
        d.mkdir(parents=True, exist_ok=True)
    held, since = None, 0.0
    for n, j in enumerate(jobs):
        kind, tag = j[0], j[1]
        if kind == 'arm':
            waited = 0
            while shutil.disk_usage('C:/').free / 1e9 < 135:
                if waited % 1800 == 0:
                    note('%s arm waits: C: %.1f GB free, under 135' % (tag, shutil.disk_usage('C:/').free / 1e9))
                time.sleep(60)
                waited += 60
            r = subprocess.run([sys.executable, '-I', str(pathlib.Path(__file__).with_name('mkarm.py')), j[2],
                                str(ARMS / tag)] + j[3:], capture_output=True, text=True)
            note('%s arm exit %d %s C: %.1f GB free' % (tag, r.returncode, (r.stdout + r.stderr)[-700:].strip(),
                                                       shutil.disk_usage('C:/').free / 1e9))
            if r.returncode:
                return 1
            continue
        if kind == 'drop':
            t = (ARMS / tag).resolve()
            assert t.parent == ARMS.resolve() and t != ARMS.resolve(), t
            shutil.rmtree(t)
            note('%s arm deleted, C: %.1f GB free' % (tag, shutil.disk_usage('C:/').free / 1e9))
            continue
        for attempt in range(40):
            ticket, held = held, None
            if ticket is None:
                ticket, since = acquire(tag, 27.0), time.time()
            try:
                note('%s start (%s), attempt %d' % (tag, kind, attempt + 1))
                if kind == 'stack':
                    ok, owner = job_stack(tag, where(j[2]), j[3], dict(x.split('=', 1) for x in j[4:]))
                elif kind == 'develop':
                    ok, owner = job_develop(tag, j[2], j[3], j[4])
                elif kind in ('align', 'edges'):
                    ok, owner = job_align(tag, where(j[2]), dict(x.split('=', 1) for x in j[3:]), kind == 'edges')
                else:
                    raise SystemExit('unknown job %s' % kind)
            except BaseException:
                release(ticket)
                raise
            # short alignment jobs in a row share one turn of the lock, for at most ten minutes at a job's start and
            # only while the machine is still free for them; everything else gives the lock back after each job
            if ok and kind in SHORT and n + 1 < len(jobs) and jobs[n + 1][0] in SHORT and time.time() - since < 600 \
                    and free_gb() >= 27 and not QUIET.exists():
                held = ticket
            else:
                release(ticket)
            if not owner:
                break
        if not ok:
            note('batch ended after %s' % tag)
            return 1
    note('batch done: %s' % batch)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
