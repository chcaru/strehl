"""gs3b timings (rule 51), after experiments/night-2026-12-07/gs3/time-gs3.py: GS3: later renders (warm cache: map and group journal kept) of the two captures,
STREHL_GLINT_LAYER off and on, alternating, on the GPU fold and the CPU fold, with the fold trace.
Harness after experiments/night-2026-12-07/q13/time-first-render.py (host checks, lock, load record).

  python time-gs3b.py --cli=<strehl.exe> [--reps-gpu=2] [--reps-cpu=1] <name>=<capture> [...]

Every STREHL_* variable of the caller is removed, then STREHL_PIXEL_SHIFT=remosaic, STREHL_FOLD_TRACE=1,
a private STREHL_CACHE_DIR per capture (warmed by one untimed render first), RAYON_NUM_THREADS=32,
STREHL_PYRAMID_WORKERS=32, STREHL_GPU_FOLD=off for the CPU fold, STREHL_GLINT_LAYER=depth for "on".
Before each timed run the host is checked (no cargo, rustc, other strehl process except the capture
receiver, Wow.exe, or working python); the CPU load over the 3 s before it is recorded. host-quiet.lock is
held at most 26 minutes per window, then left free 26 minutes; the untimed warm-up render takes
render.lock (the root's rule of 19:20). Masters are hashed (SHA-256) then deleted.
Appends one JSON line per run to <scratch>/timings.jsonl.
"""
import atexit, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time
import psutil

SCRATCH = pathlib.Path('C:/strehl-scratch/sw/gs3b/timing')
LOCK = pathlib.Path('C:/strehl-scratch/sw/locks/host-quiet.lock')
RENDER_LOCK = pathlib.Path('C:/strehl-scratch/sw/locks/render.lock')
cli, reps_gpu, reps_cpu, captures = None, 2, 1, []
for a in sys.argv[1:]:
    if a.startswith('--cli='):
        cli = a.split('=', 1)[1]
    elif a.startswith('--reps-gpu='):
        reps_gpu = int(a.split('=', 1)[1])
    elif a.startswith('--reps-cpu='):
        reps_cpu = int(a.split('=', 1)[1])
    else:
        captures.append(a.split('=', 1))
assert cli and captures, __doc__
SCRATCH.mkdir(parents=True, exist_ok=True)


def offenders():
    bad, pythons = [], []
    for p in psutil.process_iter(['pid', 'name', 'cmdline']):
        name = (p.info['name'] or '').lower()
        cmd = ' '.join(p.info['cmdline'] or [])
        if name in ('cargo.exe', 'rustc.exe', 'wow.exe'):
            bad.append('%d %s' % (p.info['pid'], name))
        elif name.startswith('strehl') and '--capture-receiver' not in cmd:
            bad.append('%d %s %s' % (p.info['pid'], name, cmd[:120]))
        elif name == 'python.exe' and p.info['pid'] != os.getpid():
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


def acquire():
    global held_since
    while held_since is None:
        # The root's queue (20:58): another lane holds the next slot while next-slot.txt exists.
        if (LOCK.parent / 'next-slot.txt').exists():
            print('next slot reserved:', (LOCK.parent / 'next-slot.txt').read_text(errors='replace').strip(),
                  '- waiting 60 s', flush=True)
            time.sleep(60)
            continue
        try:
            fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, ('gs3b %s\n' % time.strftime('%Y-%m-%d %H:%M:%S')).encode())
            os.close(fd)
            held_since = time.time()
            print('lock taken', time.strftime('%H:%M:%S'), flush=True)
        except FileExistsError:
            print('lock held by', LOCK.read_text(errors='replace').strip(), '- waiting 60 s', flush=True)
            time.sleep(60)


def release(pause=0):
    global held_since
    if held_since is not None:
        LOCK.unlink(missing_ok=True)
        print('lock released after %.1f min' % ((time.time() - held_since) / 60), flush=True)
        held_since = None
        time.sleep(pause)


atexit.register(release)


def wait_quiet():
    while True:
        bad = offenders()
        if not bad:
            return
        print('host busy, waiting 30 s:', '; '.join(bad), flush=True)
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


TRACE = re.compile(r'fold trace|^folded|^total|glint layer|gpu fold', re.I)


def run(name, capture, fold, arm, rep, timed=True):
    cache = SCRATCH / 'cache' / pathlib.Path(capture).name
    cache.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1',
                'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
    if fold == 'cpu':
        env['STREHL_GPU_FOLD'] = 'off'
    if arm == 'on':
        env['STREHL_GLINT_LAYER'] = 'depth'
    tag = '%s-%s-%s-r%d' % (name, fold, arm, rep)
    out = SCRATCH / 'out' / tag
    out.mkdir(parents=True, exist_ok=True)
    master, result = out / 'master.tiff', out / 'result.tiff'
    cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master)]
    host = None
    if timed:
        if held_since is not None and time.time() - held_since > 26 * 60:
            release(26 * 60)
        # Wait for a quiet host WITHOUT the lock, then take it and check again: the lock is
        # never held while waiting on other work (gs3b held it 10 minutes that way at 20:05).
        while True:
            if held_since is None:
                wait_quiet()
                acquire()
            bad = offenders()
            if not bad:
                break
            print('host busy under the lock, releasing:', '; '.join(bad), flush=True)
            release(30)
        host = load()
    else:
        # the root's render.lock rule (19:20): one untimed render per hold. Holding
        # host-quiet.lock ourselves implies render.lock; otherwise take render.lock.
        took_render = False
        while held_since is None:
            if not LOCK.exists():
                try:
                    fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                    os.write(fd, ('gs3b %s warm %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), name)).encode())
                    os.close(fd)
                    took_render = True
                    break
                except FileExistsError:
                    pass
            print('untimed run waits:', RENDER_LOCK.read_text(errors='replace').strip() if RENDER_LOCK.exists() else '',
                  LOCK.read_text(errors='replace').strip() if LOCK.exists() else '', flush=True)
            time.sleep(45)
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
    wall = time.time() - t0
    text = (out / 'log.txt').read_text(encoding='utf-8', errors='replace')
    digest = hashlib.sha256(master.read_bytes()).hexdigest() if master.exists() else None
    rec = {'run': tag, 'timed': timed, 'exit': p.returncode, 'wall_s': round(wall, 2), 'master_sha256': digest,
           'host': host, 'time': time.strftime('%H:%M:%S'),
           'trace': [l for l in text.splitlines() if TRACE.search(l)][-12:]}
    with open(SCRATCH / 'timings.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec) + '\n')
    print(tag, 'exit', p.returncode, '%.1f s' % wall, digest[:12] if digest else None,
          host and host['cpu_percent'], flush=True)
    for f in (master, result):
        f.unlink(missing_ok=True)
    if not timed and took_render:
        RENDER_LOCK.unlink(missing_ok=True)


for name, capture in captures:
    # warm the cache (map, journals) untimed, outside the lock
    run(name, capture, 'gpu', 'off', 0, timed=False)
    for fold, reps in (('gpu', reps_gpu), ('cpu', reps_cpu)):
        for rep in range(reps):
            order = ('off', 'on') if rep % 2 == 0 else ('on', 'off')
            for arm in order:
                run(name, capture, fold, arm, rep)
release()
print('done')
