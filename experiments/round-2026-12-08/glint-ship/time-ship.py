"""glint-ship lane: rule 51 timings of the glint layer, after
experiments/software-round-2026-12-07/gs3b/time-gs3b.py (host checks, lock, load record).

  python time-ship.py --cli=<strehl.exe> --plan=<plan.json> [--free-since=HH:MM]

plan.json: {"arms": {"off": {"STREHL_GLINT_LAYER": "off"}, "on": {...}, ...},
            "sets": [{"name": "scarab", "capture": "D:/...", "fold": "gpu"|"cpu",
                      "kind": "later"|"first", "arms": ["off", "on"], "reps": 3}, ...]}

Every STREHL_* variable of the caller is removed, then STREHL_PIXEL_SHIFT=remosaic, STREHL_FOLD_TRACE=1,
a private STREHL_CACHE_DIR per capture, RAYON_NUM_THREADS=32, STREHL_PYRAMID_WORKERS=32,
STREHL_GPU_FOLD=off for the CPU fold, and the arm's variables. "later": the cache warmed by one untimed
render (under render.lock) before the set's first timed run. "first": the capture's cache directory is
deleted before every run (no alignment map, journals or decoded planes), so each run is a first render.
Within a set, rep r runs the arms in order (r even) or reversed (r odd): interleaved, ABBA.

Host rules (C:/strehl-scratch/sw/locks/README.txt and the lane brief): every timed run holds
host-quiet.lock (atomic create), at most 29 minutes per hold (a run is not started if its expected time
would pass that), then the lock is left free; a hold starts at least 25 minutes after the lock was last
seen held (by anyone; at start, after --free-since, else after the harness started watching). No timed
run while owner-gaming.txt exists, Wow.exe runs or ran within the last 5 minutes (re-checked before every
run), or another cargo, rustc, strehl* (except the capture receiver) or working python process runs.
next-slot.txt: written by this harness while it waits for a hold, if nobody else's is there; while
another lane's is there, this harness waits. The CPU load over the 3 s before each run is recorded.
Masters are hashed (SHA-256) then deleted. One JSON line per run in <scratch>/timing/timings.jsonl.
"""
import atexit
import datetime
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

SCRATCH = pathlib.Path('C:/strehl-scratch/sw/glint-ship/timing')
LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
LOCK = LOCKS / 'host-quiet.lock'
RENDER_LOCK = LOCKS / 'render.lock'
NEXT = LOCKS / 'next-slot.txt'
GAMING = [LOCKS / 'owner-gaming.txt', pathlib.Path('C:/strehl-scratch/sw/owner-gaming.txt')]
LANE = 'glint-ship'
HOLD_MAX = 29 * 60
BUSY_CPU = 3.0
BUSY_PROC = 20.0
QUIET_FOR = 5 * 60
busy_seen = 0.0
GAP = 25 * 60

cli = plan_path = None
free_since = None
for a in sys.argv[1:]:
    if a.startswith('--cli='):
        cli = a.split('=', 1)[1]
    elif a.startswith('--plan='):
        plan_path = a.split('=', 1)[1]
    elif a.startswith('--free-since='):
        hh, mm = a.split('=', 1)[1].split(':')
        free_since = datetime.datetime.now().replace(hour=int(hh), minute=int(mm), second=0).timestamp()
assert cli and plan_path, __doc__
plan = json.load(open(plan_path))
SCRATCH.mkdir(parents=True, exist_ok=True)
LOG = SCRATCH / 'timings.jsonl'

last_held = free_since if free_since is not None else time.time()
wow_seen = time.time()  # until watched for 5 minutes, assume it may have run
held_since = None
wrote_next = False


def say(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def watch():
    """Update when the lock was last seen held by another lane and when Wow.exe last ran."""
    global last_held, wow_seen
    if LOCK.exists() and held_since is None:
        last_held = time.time()
    if any((p.info['name'] or '').lower() == 'wow.exe' for p in psutil.process_iter(['name'])):
        wow_seen = time.time()


def offenders():
    bad, pythons = [], []
    me = {os.getpid(), os.getppid()}
    for p in psutil.process_iter(['pid', 'name', 'cmdline']):
        name = (p.info['name'] or '').lower()
        cmd = ' '.join(p.info['cmdline'] or [])
        if name in ('cargo.exe', 'rustc.exe', 'wow.exe'):
            bad.append('%d %s' % (p.info['pid'], name))
        elif name.startswith('strehl') and '--capture-receiver' not in cmd:
            bad.append('%d %s %s' % (p.info['pid'], name, cmd[:120]))
        elif name == 'python.exe' and p.info['pid'] not in me:
            try:
                p.cpu_percent(None)
                pythons.append((p, cmd))
            except psutil.Error:
                pass
    if pythons:
        time.sleep(1.0)
        for p, cmd in pythons:
            try:
                c = p.cpu_percent(None)
            except psutil.Error:
                continue
            if c >= 10.0:
                bad.append('%d python.exe %.0f%% %s' % (p.pid, c, cmd[:120]))
    if any(g.exists() for g in GAMING):
        bad.append('owner-gaming.txt')
    if time.time() - wow_seen < 5 * 60:
        bad.append('Wow.exe ran %.1f min ago' % ((time.time() - wow_seen) / 60))
    # Any other load (added 13:37 after Windows Update ran under a hold): the host's CPU over 3 s
    # above BUSY_CPU %, or any process at BUSY_PROC % of a core or more, makes the host busy; it
    # must then stay free of both for QUIET_FOR seconds before a timed run.
    global busy_seen
    h = load()
    if h['cpu_percent'] > BUSY_CPU or h['busy_processes']:
        busy_seen = time.time()
        bad.append('load %.1f %% %s' % (h['cpu_percent'], '; '.join(h['busy_processes'])))
    elif time.time() - busy_seen < QUIET_FOR:
        bad.append('host loaded %.1f min ago' % ((time.time() - busy_seen) / 60))
    return bad


def next_slot_other():
    if not NEXT.exists():
        return None
    t = NEXT.read_text(errors='replace').strip()
    return None if t.startswith(LANE) else t


def claim_next():
    global wrote_next
    if not NEXT.exists():
        try:
            fd = os.open(str(NEXT), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, ('%s %s waiting for host-quiet\n' % (LANE, time.strftime('%Y-%m-%d %H:%M:%S'))).encode())
            os.close(fd)
            wrote_next = True
            say('next-slot.txt written')
        except FileExistsError:
            pass


def drop_next():
    global wrote_next
    if wrote_next:
        NEXT.unlink(missing_ok=True)
        wrote_next = False


def acquire(need):
    """Take host-quiet.lock for a run expected to take `need` seconds."""
    global held_since
    if held_since is not None and time.time() - held_since + need > HOLD_MAX:
        release()
    while held_since is None:
        watch()
        other = next_slot_other()
        wait = last_held + GAP - time.time()
        bad = offenders()
        if other:
            say('next slot is another lane\'s:', other)
        elif LOCK.exists():
            say('host-quiet held by', LOCK.read_text(errors='replace').strip())
            claim_next()
        elif wait > 0:
            say('gap: %.1f min to go' % (wait / 60))
            claim_next()
        elif bad:
            say('host busy:', '; '.join(bad))
            claim_next()
        else:
            try:
                fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, ('%s %s timings (rule 51)\n' % (LANE, time.strftime('%Y-%m-%d %H:%M:%S'))).encode())
                os.close(fd)
                held_since = time.time()
                drop_next()
                say('host-quiet taken')
                break
            except FileExistsError:
                continue
        time.sleep(60)


def release():
    global held_since, last_held
    if held_since is not None:
        LOCK.unlink(missing_ok=True)
        say('host-quiet released after %.1f min' % ((time.time() - held_since) / 60))
        held_since = None
        last_held = time.time()


def cleanup():
    release()
    drop_next()


atexit.register(cleanup)


def load():
    procs = []
    for p in psutil.process_iter(['pid', 'name']):
        try:
            p.cpu_percent(None)
            procs.append(p)
        except psutil.Error:
            pass
    per = psutil.cpu_percent(interval=3.0, percpu=True)
    busy = []
    for p in procs:
        try:
            c = p.cpu_percent(None)
        except psutil.Error:
            continue
        if c >= BUSY_PROC and p.info['name'] != 'System Idle Process':
            busy.append('%s %d %.0f%%' % (p.info['name'], p.info['pid'], c))
    return {'busy_processes': busy, 'cpu_percent': round(sum(per) / len(per), 1),
            'mem_available_gb': round(psutil.virtual_memory().available / 2**30, 1)}


KEEP = re.compile(r'fold trace|^                  |^folded|^total|glint layer|glint trace|restore trace|gpu fold|'
                  r'^optical restore|^tone ', re.I)


def run(s, arm, rep, timed=True):
    capture = s['capture']
    cache = SCRATCH / 'cache' / pathlib.Path(capture).name
    if timed and s['kind'] == 'first':
        shutil.rmtree(cache, ignore_errors=True)
    cache.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1',
                'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
    if s['fold'] == 'cpu':
        env['STREHL_GPU_FOLD'] = 'off'
    env.update(plan['arms'][arm])
    tag = '%s-%s-%s-%s-r%d' % (s['name'], s['fold'], s['kind'], arm, rep) if timed else '%s-warm' % s['name']
    out = SCRATCH / 'out' / tag
    out.mkdir(parents=True, exist_ok=True)
    master, result = out / 'master.tiff', out / 'result.tiff'
    cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master)]
    host, took_render = None, False
    if timed:
        need = s.get('expect_s', 60) * 1.15
        while True:
            acquire(need)
            watch()
            bad = offenders()
            if not bad:
                break
            say('host busy under the lock, releasing:', '; '.join(bad))
            release()
        host = load()
    else:
        while held_since is None:
            watch()
            if not LOCK.exists():
                try:
                    fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                    os.write(fd, ('%s %s warm %s\n' % (LANE, time.strftime('%Y-%m-%d %H:%M:%S'), s['name'])).encode())
                    os.close(fd)
                    took_render = True
                    break
                except FileExistsError:
                    pass
            say('untimed run waits:', RENDER_LOCK.read_text(errors='replace').strip() if RENDER_LOCK.exists() else '',
                LOCK.read_text(errors='replace').strip() if LOCK.exists() else '')
            time.sleep(45)
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
    wall = time.time() - t0
    after = offenders() if timed else []
    text = (out / 'log.txt').read_text(encoding='utf-8', errors='replace')
    digest = hashlib.sha256(master.read_bytes()).hexdigest() if master.exists() else None
    rec = {'run': tag, 'set': s['name'], 'fold': s['fold'], 'kind': s['kind'], 'arm': arm, 'rep': rep,
           'timed': timed, 'exit': p.returncode, 'wall_s': round(wall, 2), 'master_sha256': digest,
           'host': host, 'after': after, 'time': time.strftime('%H:%M:%S'), 'cli': cli,
           'trace': [l for l in text.splitlines() if KEEP.search(l)]}
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec) + '\n')
    say(tag, 'exit', p.returncode, '%.1f s' % wall, digest[:12] if digest else None,
        host and host['cpu_percent'], 'OVERLAP: ' + '; '.join(after) if after else '')
    for f in (master, result):
        f.unlink(missing_ok=True)
    if took_render:
        RENDER_LOCK.unlink(missing_ok=True)
    return wall


warmed = set()
for s in plan['sets']:
    if s['kind'] == 'later' and s['capture'] not in warmed:
        run(s, s['arms'][0], 0, timed=False)
        warmed.add(s['capture'])
    for rep in range(s.get('rep0', 0), s.get('rep0', 0) + s['reps']):
        arms = s['arms'] if rep % 2 == 0 else list(reversed(s['arms']))
        for arm in arms:
            s['expect_s'] = run(s, arm, rep)
    if s['kind'] == 'first':
        warmed.discard(s['capture'])
cleanup()
say('done')
