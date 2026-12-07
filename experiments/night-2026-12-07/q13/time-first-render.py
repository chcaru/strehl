"""Q13 timings (rule 51): first, journal-less and later renders of four-shot captures, with the fold trace.

  python time-first-render.py --cli=<strehl.exe> --tag=<build> [--folds=gpu,cpu] [--arms=cold,nojournal,warm]
                              [--reps=N] [--keep-cache] [--hash] [--not-before=HH:MM] [--smoke]
                              [KEY=VALUE ...] <name>=<capture> [...]

Arms, per capture and fold, in the order given (each arm reuses what the arm before left in the cache):
  cold       the capture's cache folder emptied except its `gpu` folder (self-test record, pipeline cache):
             no warp map, no group journal, no edge journal, no verified-archive records. A first render.
  nojournal  only the group journal removed (`groups/`): the map and every other record kept. Its difference
             from `warm` is what the group checks cost a render.
  warm       nothing removed: a later render (the journal holds every group).
Every STREHL_* variable of the caller is removed, then STREHL_PIXEL_SHIFT=remosaic, STREHL_FOLD_TRACE=1,
a private STREHL_CACHE_DIR per capture under the scratch folder, RAYON_NUM_THREADS=32 and
STREHL_PYRAMID_WORKERS=32 (as experiments/opportunities-impl-2026-12-05/analysis/render.py), STREHL_GPU_FOLD=off
for the CPU fold, and the KEY=VALUE switches. Before each run the host is checked: no cargo, rustc or other
strehl process (the installed capture receiver excepted), no Wow.exe and no other python process using 10 % of
a core or more; the run waits until it is quiet.
The host's CPU load over the 3 s before each run is recorded. Masters are deleted after each run.
Writes <scratch>/out/<tag>/<run>/log.txt and appends one JSON line per run to <scratch>/runs.jsonl.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import psutil

SCRATCH = pathlib.Path('C:/strehl-scratch/night/q13')

cli, tag, folds, arms, reps, keep_cache = None, None, ['gpu', 'cpu'], ['cold', 'nojournal', 'warm'], 1, False
switches, captures, smoke, hash_masters, not_before = [], [], False, False, None
for a in sys.argv[1:]:
    if a.startswith('--cli='):
        cli = a.split('=', 1)[1]
    elif a.startswith('--tag='):
        tag = a.split('=', 1)[1]
    elif a.startswith('--folds='):
        folds = a.split('=', 1)[1].split(',')
    elif a.startswith('--arms='):
        arms = a.split('=', 1)[1].split(',')
    elif a.startswith('--reps='):
        reps = int(a.split('=', 1)[1])
    elif a == '--keep-cache':
        keep_cache = True
    elif a == '--hash':
        hash_masters = True
    elif a == '--smoke':
        smoke = True
    elif a.startswith('--not-before='):
        not_before = a.split('=', 1)[1]
    elif '=' in a and a.split('=', 1)[0].startswith('STREHL_'):
        switches.append(a)
    else:
        captures.append(a.split('=', 1))
assert cli and tag and captures, __doc__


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
    # Another lane's python (RAW decodes, analyses) counts when it is working: at least 10 % of a core over
    # one second. Light pollers (the rig's poll.py and warm.py) stay below that and are only recorded.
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


LOCK = pathlib.Path('C:/strehl-scratch/night/locks/host-quiet.lock')
held_since = None


def acquire():
    global held_since
    while held_since is None:
        try:
            fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, ('q13 %s\n' % time.strftime('%Y-%m-%d %H:%M:%S')).encode())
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

import atexit
atexit.register(release)


def wait_quiet():
    while True:
        bad = offenders()
        if not bad:
            return
        print('host busy, waiting 60 s:', '; '.join(bad), flush=True)
        time.sleep(60)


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
    return {'busy_processes': busy,
            'cpu_percent': round(sum(per) / len(per), 1), 'busiest_cores': sorted(per)[-4:],
            'mem_available_gb': round(psutil.virtual_memory().available / 2**30, 1)}


TRACE = re.compile(r'fold trace|s over .*ms each\)|^timing|^total|group|demot|GPU|gpu fold|fold *:', re.I)

for name, capture in captures:
    cache = SCRATCH / 'cache' / pathlib.Path(capture).name
    for fold in folds:
        for rep in range(reps):
            for arm in arms:
                if arm == 'cold':
                    if cache.exists():
                        for child in cache.iterdir():
                            if child.name != 'gpu':
                                shutil.rmtree(child) if child.is_dir() else child.unlink()
                elif arm == 'nojournal':
                    shutil.rmtree(cache / 'groups', ignore_errors=True)
                elif arm != 'warm':
                    raise SystemExit('unknown arm ' + arm)
                cache.mkdir(parents=True, exist_ok=True)
                seed = SCRATCH / 'gpu-seed'
                if not (cache / 'gpu').exists() and seed.exists():
                    shutil.copytree(seed, cache / 'gpu')
                env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
                env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_CACHE_DIR': str(cache),
                            'STREHL_FOLD_TRACE': '1', 'RAYON_NUM_THREADS': '32', 'STREHL_PYRAMID_WORKERS': '32'})
                if fold == 'cpu':
                    env['STREHL_GPU_FOLD'] = 'off'
                for kv in switches:
                    k, v = kv.split('=', 1)
                    env[k] = v
                run = '%s-%s-%s-r%d' % (name, fold, arm, rep)
                out = SCRATCH / 'out' / tag / run
                out.mkdir(parents=True, exist_ok=True)
                master, result = out / 'master.tiff', out / 'result.tiff'
                cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result),
                       '--linear-master', str(master)]
                if not smoke:
                    # Root scheduling: a window of at most 30 min (a run lasts up to 4.5), then 25 min free.
                    if held_since is not None and time.time() - held_since > 25 * 60:
                        release(25 * 60)
                    while not_before and time.strftime('%H:%M') < not_before:
                        time.sleep(30)
                    acquire()
                    wait_quiet()
                host = load()
                t0 = time.time()
                with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
                    log.write('capture: %s fold: %s arm: %s switches: %s cli: %s\n' % (capture, fold, arm,
                                                                                      ' '.join(switches), cli))
                    log.flush()
                    p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
                wall = time.time() - t0
                after = offenders()
                text = (out / 'log.txt').read_text(encoding='utf-8', errors='replace')
                trace = [l.rstrip() for l in text.splitlines() if TRACE.search(l)]
                rec = {'tag': tag, 'run': run, 'capture': capture, 'fold': fold, 'arm': arm, 'rep': rep,
                       'switches': switches, 'exit': p.returncode, 'wall_s': round(wall, 2), 'host_before': host,
                       'intruders_after': after, 'time': time.strftime('%Y-%m-%d %H:%M:%S')}
                with open(SCRATCH / 'runs.jsonl', 'a', encoding='utf-8') as f:
                    f.write(json.dumps(rec) + '\n')
                print('%s exit %d wall %.1f s cpu-before %.1f %% %s' % (run, p.returncode, wall, host['cpu_percent'],
                                                                      'INTRUDERS ' + str(after) if after else ''))
                for l in trace[:40]:
                    print('    ' + l[:200])
                sys.stdout.flush()
                if hash_masters and p.returncode == 0 and master.exists():
                    import hashlib
                    import tifffile
                    px = tifffile.imread(str(master))
                    rec['master_pixels_sha256'] = hashlib.sha256(px.tobytes()).hexdigest()
                    rec['master_shape'] = list(px.shape)
                    del px
                    with open(SCRATCH / 'hashes.jsonl', 'a', encoding='utf-8') as f:
                        f.write(json.dumps({'run': run, 'tag': tag, 'sha256': rec['master_pixels_sha256'], 'shape': rec['master_shape']}) + '\n')
                    print('    master pixels sha256', rec['master_pixels_sha256'])
                if (cache / 'gpu').exists():
                    shutil.rmtree(seed, ignore_errors=True)
                    shutil.copytree(cache / 'gpu', seed)
                master.unlink(missing_ok=True)
                result.unlink(missing_ok=True)
    if not keep_cache:
        shutil.rmtree(cache, ignore_errors=True)
release()
