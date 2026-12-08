"""Plan lane, round of 2026-12-08 (copied from the perf lane's driver, software round 2026-12-07): run desktop-equivalent renders under trace.py.

  python prof.py (--cli=<strehl.exe> | --arm=LABEL=<strehl.exe>[;K=V...] ...) --tag-prefix=P
                 [--threads] [--reps=N] [--no-lock] [--no-quiet] [--extra=K=V ...] RUN [RUN ...]

RUN is <name>[@cachetag]:<fold>:<state>[:<arm>], fold gpu|cpu, state cold|warm; arm names an
--arm (its executable plus extra environment), else --cli is used. @cachetag picks a separate
private cache (default: the capture name). --reps=N repeats the list, every other repetition
in reverse order (ABBA). Captures by name:
  bfly   = D:/StrehlCaptures/stack-1796648455445-2293 (butterfly f/8, 99 four-shot planes)
  scarab = D:/StrehlCaptures/stack-1796268703331-23913 (green scarab, 182 planes)

Environment: every STREHL_* and RAYON_* of the caller is removed, then the desktop's render
environment (crates/strehl-ui/src/jobs.rs `render_command` with default settings):
STREHL_UI_PROGRESS=1, STREHL_GPU_FOLD=auto|off, STREHL_TEMPORAL_ENERGY=off,
STREHL_TIFF_COMPRESS=deflate, STREHL_DEPTH_MAP=on, STREHL_HIGHLIGHT_REPORT=<out>/highlight-report.jsonl,
STREHL_ALIGN_TILES=infocus, STREHL_HIGHLIGHT_SHIFT=fallback, STREHL_TONE_GROUND=key,
STREHL_PIXEL_SHIFT=remosaic, STREHL_PIXEL_SHIFT_ASSEMBLY=refused, STREHL_RESTORE_GLINTS=carry;
args `stack <dir> --merge pyramid --srgb --out <out>/result.tiff --linear-master <out>/master.tiff`.
Plus STREHL_FOLD_TRACE=1 and a private STREHL_CACHE_DIR per capture (cold: emptied except its
gpu/ self-test record before the run; warm: kept). No RAYON_NUM_THREADS (the desktop default).

Untimed runs (--no-lock) hold render.lock for each render (the root's rule of 2026-12-07 19:20).
No timed run starts while next-slot.txt or owner-gaming.txt exists, nor within 5 minutes of
Wow.exe running; --not-before=HH:MM:SS keeps a lane's own 25-minute gap after a restart.
Every timed run holds the host-quiet lock (taken only when the host is quiet and no other lock is
held; released once 25 minutes are held, then 25 minutes left free), checks the host quiet
first (no cargo/rustc/Wow/other strehl except the capture receiver/python >= 10 %) and records
the load. Master file SHA-256 and the
photograph's decoded pixels' SHA-256 go to <scratch>/runs.jsonl; outputs are then deleted.
"""
import hashlib, json, os, pathlib, shutil, subprocess, sys, time
import psutil

HERE = pathlib.Path(__file__).resolve().parent
SCRATCH = pathlib.Path('C:/strehl-scratch/sw/plan')
TRACES = SCRATCH / 'traces'
LOCK = pathlib.Path('C:/strehl-scratch/sw/locks/host-quiet.lock')
# Root rule of 2026-12-07 19:20 (locks/README.txt): every render holds render.lock, one
# render per hold; holding host-quiet.lock implies it.
RENDER_LOCK = pathlib.Path('C:/strehl-scratch/sw/locks/render.lock')
# Root rule of 2026-12-07 20:50: while next-slot.txt exists, host-quiet.lock is promised to
# the lane it names; do not take it.
NEXT_SLOT = pathlib.Path('C:/strehl-scratch/sw/locks/next-slot.txt')
# Root rule of 2026-12-07 21:09: no timing while the owner plays (owner-gaming.txt exists or
# Wow.exe runs) nor until Wow.exe has been closed for 5 minutes.
GAMING = pathlib.Path('C:/strehl-scratch/sw/locks/owner-gaming.txt')
WOW_CLEAR_S = 300
CAPTURES = {'bfly': 'D:/StrehlCaptures/stack-1796648455445-2293',
            'scarab': 'D:/StrehlCaptures/stack-1796268703331-23913'}

cli, prefix, threads, reps, use_lock, quiet, extra, runs = None, 'p', False, 1, True, True, {}, []
not_before = None  # --not-before=HH:MM:SS today: no timed run starts earlier (a lane's 25-min gap)
arms = {}  # label -> (cli, {env})
for a in sys.argv[1:]:
    if a.startswith('--arm='):
        label, spec = a.split('=', 1)[1].split('=', 1)
        path, *kvs = spec.split(';')
        arms[label] = (path, dict(kv.split('=', 1) for kv in kvs if kv))
    elif a.startswith('--cli='):
        cli = a.split('=', 1)[1]
    elif a.startswith('--tag-prefix='):
        prefix = a.split('=', 1)[1]
    elif a == '--threads':
        threads = True
    elif a.startswith('--reps='):
        reps = int(a.split('=', 1)[1])
    elif a.startswith('--not-before='):
        hh, mm, ss = (int(x) for x in a.split('=', 1)[1].split(':'))
        lt = time.localtime()
        not_before = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, ss, 0, 0, -1))
    elif a == '--no-lock':
        use_lock = False
    elif a == '--no-quiet':
        quiet = False  # untimed smoke runs only
    elif a.startswith('--extra='):
        k, v = a.split('=', 1)[1].split('=', 1)
        extra[k] = v
    else:
        runs.append(a.split(':'))
assert (cli or arms) and runs, __doc__
TRACES.mkdir(parents=True, exist_ok=True)


def offenders():
    bad, pythons = [], []
    me = {os.getpid(), os.getppid()}
    for p in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            name = (p.info['name'] or '').lower()
            cmd = ' '.join(p.info['cmdline'] or [])
        except psutil.Error:
            continue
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
    return bad


held_since = None
wow_seen = 0.0
foreign_seen = [0.0]  # when host-quiet.lock was last seen held by another lane


def slot_ours():
    """next-slot.txt names this lane (the root reserves perf's windows, 2026-12-07 23:29)."""
    try:
        return 'slot: plan' in NEXT_SLOT.read_text(errors='replace')
    except OSError:
        return False


def slot_taken():
    """next-slot.txt promises the next window to another lane."""
    return NEXT_SLOT.exists() and not slot_ours()


def reserve_slot():
    """Queue for the next host-quiet window while another lane holds it (as the other lanes do)."""
    try:
        fd = os.open(str(NEXT_SLOT), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return
    os.write(fd, ('plan %s waiting for host-quiet (next slot: plan; queued while another lane holds '
                  'the lock; plan deletes it when it takes the lock)\n'
                  % time.strftime('%Y-%m-%d %H:%M:%S')).encode())
    os.close(fd)
    print('next-slot.txt reserved for plan', time.strftime('%H:%M:%S'), flush=True)


def gaming():
    """Why timing must wait for the owner, or None."""
    global wow_seen
    for q in psutil.process_iter(['name']):
        if (q.info['name'] or '').lower() == 'wow.exe':
            wow_seen = time.time()
    if GAMING.exists():
        return 'owner-gaming.txt exists'
    if time.time() - wow_seen < WOW_CLEAR_S:
        return 'Wow.exe ran %.0f s ago' % (time.time() - wow_seen)
    return None


def acquire():
    global held_since
    while held_since is None:
        try:
            fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, ('plan %s\n' % time.strftime('%Y-%m-%d %H:%M:%S')).encode())
            os.close(fd)
            held_since = time.time()
            print('lock taken', time.strftime('%H:%M:%S'), flush=True)
            if slot_ours():
                NEXT_SLOT.unlink(missing_ok=True)
                print('next-slot.txt (ours) deleted', flush=True)
        except FileExistsError:
            print('lock held by', LOCK.read_text(errors='replace').strip(), '- waiting 60 s', flush=True)
            time.sleep(60)


def release(pause=0):
    global held_since
    if held_since is not None:
        LOCK.unlink(missing_ok=True)
        print('lock released after %.1f min at %s' % ((time.time() - held_since) / 60,
                                                      time.strftime('%H:%M:%S')), flush=True)
        held_since = None
        if pause:
            # This round has no slot reservation (locks/README.txt): the gap is simply left free.
            print('pausing %d min for other lanes' % (pause // 60), flush=True)
            time.sleep(pause)
        elif slot_ours():
            NEXT_SLOT.unlink(missing_ok=True)


def wait_quiet():
    while True:
        bad = offenders()
        if not bad:
            return
        print(time.strftime('%H:%M:%S'), 'host busy, waiting 30 s:', '; '.join(b[:60] for b in bad), flush=True)
        time.sleep(30)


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
        if c >= 20.0 and p.info['name'] != 'System Idle Process':
            busy.append('%s %d %.0f%%' % (p.info['name'], p.info['pid'], c))
    return {'busy_processes': busy, 'cpu_percent': round(sum(per) / len(per), 1),
            'mem_available_gb': round(psutil.virtual_memory().available / 2**30, 1)}


def sha_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 24), b''):
            h.update(block)
    return h.hexdigest()


def sha_pixels(path):
    import tifffile
    a = tifffile.imread(str(path))
    h = hashlib.sha256()
    h.update(('%s %s' % (a.dtype.str, a.shape)).encode())
    h.update(a.tobytes())
    return h.hexdigest()


def env_for(name, fold, out, arm_env=None):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
    env.update({
        'STREHL_UI_PROGRESS': '1',
        'STREHL_GPU_FOLD': 'off' if fold == 'cpu' else 'auto',
        'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_TIFF_COMPRESS': 'deflate',
        'STREHL_DEPTH_MAP': 'on',
        'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus',
        'STREHL_HIGHLIGHT_SHIFT': 'fallback',
        'STREHL_TONE_GROUND': 'key',
        'STREHL_PIXEL_SHIFT': 'remosaic',
        'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry',
        'STREHL_FOLD_TRACE': '1',
        'STREHL_CACHE_DIR': str(SCRATCH / 'cache' / name),
        'STREHL_PERF_OUT': str(TRACES),
    })
    env.update(extra)
    env.update(arm_env or {})
    return env


def run(name, fold, state, rep, arm=None):
    # name@tag: the capture `name` with a cache of its own (`<name>@<tag>`).
    capture = CAPTURES[name.split('@')[0]]
    exe, arm_env = arms[arm] if arm else (cli, {})
    tag = '%s-%s-%s-%s%s-r%d' % (prefix, name, fold, state, '-' + arm if arm else '', rep)
    out = SCRATCH / 'out' / tag
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cache = SCRATCH / 'cache' / name
    cache.mkdir(parents=True, exist_ok=True)
    if state == 'cold':
        for child in cache.iterdir():
            if child.name != 'gpu':
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    env = env_for(name, fold, out, arm_env)
    host = None
    if use_lock:
        if held_since is not None and time.time() - held_since > 25 * 60:
            release(25 * 60)
        # Wait for a quiet host without holding the lock (other lanes' long jobs
        # would otherwise run out the window), then take it and check again.
        while True:
            if held_since is None:
                while not_before is not None and time.time() < not_before:
                    time.sleep(20)
                while gaming():
                    print(time.strftime('%H:%M:%S'), 'owner gaming, waiting 60 s:', gaming(), flush=True)
                    time.sleep(60)
                while True:
                    while LOCK.exists() or RENDER_LOCK.exists() or slot_taken():
                        if LOCK.exists():
                            foreign_seen[0] = time.time()
                            # Queue for the next window as the other lanes do (next-slot.txt).
                            if not NEXT_SLOT.exists():
                                reserve_slot()
                        held = LOCK if LOCK.exists() else RENDER_LOCK if RENDER_LOCK.exists() else NEXT_SLOT
                        print('waiting: %s held by' % held.name, held.read_text(errors='replace').strip(), flush=True)
                        time.sleep(45)
                    # Another lane's hold is followed by 25 free minutes (locks/README.txt).
                    gap = foreign_seen[0] + 25 * 60 - time.time()
                    if gap <= 0:
                        break
                    print(time.strftime('%H:%M:%S'), 'another lane released host-quiet.lock; %.0f s of its 25-minute gap left' % gap, flush=True)
                    time.sleep(min(gap, 60))
                wait_quiet()
                acquire()
            bad = offenders()
            if RENDER_LOCK.exists():
                bad = bad + ['render.lock taken by another lane']
            # A next-slot.txt written while this lane holds the lock queues for the window after
            # this one; it does not end this one.
            if slot_taken() and held_since is not None and time.time() - held_since < 5:
                bad = bad + ['next-slot.txt promises the slot to another lane']
            if gaming():
                bad = bad + ['owner gaming: ' + gaming()]
            if not bad:
                break
            print('host busy under the lock, releasing:', '; '.join(bad), flush=True)
            release()
            time.sleep(30)
    else:
        while True:
            while LOCK.exists():
                print('untimed run waits: host-quiet.lock held by', LOCK.read_text(errors='replace').strip(), flush=True)
                time.sleep(45)
            if quiet:
                wait_quiet()
            try:
                fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, ('plan %s\n' % time.strftime('%Y-%m-%d %H:%M:%S')).encode())
                os.close(fd)
                break
            except FileExistsError:
                print('untimed run waits: render.lock held by', RENDER_LOCK.read_text(errors='replace').strip(), flush=True)
                time.sleep(45)
    host = load()
    args = [sys.executable, str(HERE / 'trace.py'), '--exe', exe, '--tag', tag]
    if threads:
        args.append('--threads')
    args += ['--', 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
             '--linear-master', str(out / 'master.tiff')]
    t0 = time.time()
    try:
        p = subprocess.run(args, env=env, capture_output=True, text=True)
    finally:
        if not use_lock:
            RENDER_LOCK.unlink(missing_ok=True)
    wall = time.time() - t0
    summary = (p.stdout or '').strip().splitlines()[-1:] or ['']
    rec = {'run': tag, 'cli': exe, 'extra': extra, 'arm': arm, 'arm_env': arm_env, 'exit': p.returncode, 'driver_wall_s': round(wall, 2),
           'trace_summary': summary[0], 'host_before': host, 'start': time.strftime('%H:%M:%S', time.localtime(t0)),
           'intruders_after': offenders()}
    m, r = out / 'master.tiff', out / 'result.tiff'
    rec['master_sha256'] = sha_file(m) if m.exists() else None
    rec['result_pixels_sha256'] = sha_pixels(r) if r.exists() else None
    for f in sorted(out.iterdir()):
        if f.name not in ('master.tiff', 'result.tiff'):
            rec['side:' + f.name] = sha_file(f)
    with open(SCRATCH / 'runs.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec) + '\n')
    print(tag, 'exit', p.returncode, summary[0][:60], (rec['master_sha256'] or '-')[:12],
          (rec['result_pixels_sha256'] or '-')[:12], 'load', host and host['cpu_percent'],
          'intruders', rec['intruders_after'], flush=True)
    if p.returncode != 0:
        print(p.stderr[-3000:], flush=True)
    shutil.rmtree(out, ignore_errors=True)


try:
    for rep in range(reps):
        # ABBA: every other repetition runs the list backwards.
        for spec in (runs if rep % 2 == 0 else runs[::-1]):
            run(*spec[:3], rep, spec[3] if len(spec) > 3 else None)
finally:
    release()
print('done', time.strftime('%H:%M:%S'))
