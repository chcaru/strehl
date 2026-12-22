"""qf-review-specks: renders under the round's lock, with the review's own build.

    python -I render.py align   <tag> <capture>
    python -I render.py stack   <tag> <capture> <map> [KEY=VALUE ...]
    python -I render.py own     <tag> <capture> [KEY=VALUE ...]      the render solves its own map in its private cache
    python -I render.py develop <tag> <master> <recipe json> <out> <preset>
    python -I render.py run     <tag> [KEY=VALUE ...] <program> <argument> ...    any other heavy program, log in logs/<tag>.log

Every job: private STREHL_CACHE_DIR, STREHL_WARPMAP inside this lane's scratch (`own` leaves it out, as the desktop
does: the engine refuses a named map that does not exist yet), a listing of the capture before and after, the watchdog's
memory lines, and a yield to any other lane's ticket. Several jobs: separate them with a lone `--`."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

SCR = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-specks')
EXE = pathlib.Path(os.environ.get('REVIEW_EXE', str(SCR / 'bin' / 'strehl-review.exe')))
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
LANE = 'qf-review-specks'


def say(s):
    s = time.strftime('%Y-%m-%d %H:%M:%S ') + s
    print(s, flush=True)
    open(SCR / 'ledger.txt', 'a', encoding='utf-8').write(s + '\n')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def free():
    return psutil.virtual_memory().available / 2 ** 30


def listing(d):
    d = pathlib.Path(d)
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in (sorted(d.iterdir()) if d.is_dir() else [d])]


def acquire(tag):
    t = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
    t.write_text('%s %s\n' % (LANE, tag))
    n = gave = 0
    while True:
        # The oldest ticket goes first. The beetle's rig and finish lanes go before this one: when one of them waits with a
        # younger ticket, this ticket takes that one's stamp, which sorts directly behind it (two lanes cannot then wait
        # for each other).
        j = [p.name for p in QUEUE.iterdir() if 'qf-javanica' in p.name and p.name > t.name]
        if j and gave < 1:                       # once a job: a lane that queues without a pause would hold this one for good
            gave += 1
            n2 = QUEUE / ('%s-%s-%d.txt' % (max(j).split('-')[0], LANE, os.getpid()))
            n2.write_text('%s %s\n' % (LANE, tag))
            t.unlink(missing_ok=True)
            t = n2
        others = [p.name for p in QUEUE.iterdir() if p.name < t.name]
        if not others and not LOCK.exists() and not QUIET.exists() and free() >= 27 \
                and shutil.disk_usage('C:/').free / 1e9 > 112:
            try:
                LOCK.mkdir()
                (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, tag, time.strftime('%Y-%m-%d %H:%M:%S')))
                return t
            except FileExistsError:
                pass
        if n % 60 == 0:
            say('%s waits: others %s lock %s available %.1f GB' % (tag, others, LOCK.exists(), free()))
        n += 1
        time.sleep(5)


def release(t):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()
    t.unlink(missing_ok=True)


def env_of(work, kv):
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    e.update({
        # the desktop's own settings, as the lane under review resolved them
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on',
        'STREHL_HIGHLIGHT_REPORT': str(work / 'highlight-report.jsonl'), 'STREHL_ALIGN_TILES': 'infocus',
        'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key', 'STREHL_GROUND_REGION': 'robust',
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
        'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2',
        'STREHL_CACHE_DIR': str(work / 'cache'), 'LOCALAPPDATA': str(SCR / 'local')})
    e.update(kv)
    return e


def run(cmd, env, log):
    with open(log, 'w', encoding='utf-8', errors='replace') as f:
        f.write('cmd: %s\nenv: %s\n' % (' '.join(map(str, cmd)), ' '.join('%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith('STREHL_'))))
        f.flush()
        p = subprocess.Popen([str(c) for c in cmd], env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
        low = free()
        while p.poll() is None:
            low = min(low, free())
            if free() < 10:
                p.kill()
                f.write('\nSTOPPED: under 10 GB available\n')
            time.sleep(1)
        f.write('\nexit %d lowest_available_gb %.1f\n' % (p.returncode, low))
    return p.returncode, low


def locked(a):
    tag, rest, e = a[1], a[2:], dict(os.environ)
    while '=' in rest[0] and not rest[0].lower().startswith('c:'):
        k, v = rest.pop(0).split('=', 1)
        e[k] = v
    t = acquire(tag)
    try:
        t0 = time.time()
        say('%s start: run' % tag)
        rc, low = run(rest, e, SCR / 'logs' / (tag + '.log'))
    finally:
        release(t)
    say('%s exit %d, %.0f s, lowest available %.1f GB' % (tag, rc, time.time() - t0, low))
    return rc


def job(a):
    if a[0] == 'run':
        return locked(a)
    kind, tag, src = a[:3]
    work = SCR / 'runs' / tag
    if work.exists():
        shutil.rmtree(work)
    (work / 'cache').mkdir(parents=True)
    (SCR / 'local').mkdir(exist_ok=True)
    before = listing(src)
    wmap = work / 'warpmap.txt'
    if kind == 'align':
        cmd = [EXE, 'align', src, '--out', wmap]
        env = env_of(work, dict(x.split('=', 1) for x in a[3:]) | {'STREHL_WARPMAP': str(wmap)})
    elif kind in ('stack', 'own'):
        kv = dict(x.split('=', 1) for x in a[4 if kind == 'stack' else 3:])
        if kind == 'stack':
            shutil.copyfile(a[3], wmap)
            kv['STREHL_WARPMAP'] = str(wmap)
        exe = kv.pop('EXE', EXE)                 # another program for a control
        env = env_of(work, kv)
        cmd = [exe, 'stack', src, '--merge', 'pyramid', '--srgb', '--out', work / 'result.tiff', '--linear-master', work / 'master.tiff']
    else:
        recipe, out, preset = a[3:6]
        env = env_of(work, {})
        cmd = [r'C:\strehl-scratch\impl\integration\c23\package\strehl-cli.exe', 'develop', src, '--recipe', recipe, '--seed-ground-key',
               '--without-side-files', '--export-presets', SCR / 'local' / 'export-presets.json', '--preset', preset, '--out', out]
    t = acquire(tag)
    try:
        t0 = time.time()
        say('%s start: %s' % (tag, kind))
        rc, low = run(cmd, env, work / 'run.log')
    finally:
        release(t)
    same = before == listing(src)
    prod = {}
    for p in (work / 'master.tiff', wmap):
        if p.exists():
            prod[p.name] = sha(p)
    if kind == 'own':
        for p in sorted((work / 'cache').glob('*.warpmap.txt')):
            prod[p.name] = sha(p)
            shutil.copyfile(p, work / p.name)
    if kind == 'develop' and pathlib.Path(out).exists():
        prod[str(out)] = sha(out)
    say('%s exit %d, %.0f s, input unchanged %s, lowest available %.1f GB, %s' % (tag, rc, time.time() - t0, same, low, {k: v[:16] for k, v in prod.items()}))
    json.dump(dict(cmd=[str(c) for c in cmd], env={k: v for k, v in env.items() if k.startswith('STREHL_')}, exe=sha(cmd[0]), exit=rc, input_unchanged=same, products=prod),
              open(work / 'run.json', 'w'), indent=1)
    shutil.rmtree(work / 'cache', ignore_errors=True)
    if not same:
        raise SystemExit('INPUT CHANGED')
    return rc


if __name__ == '__main__':
    jobs, cur = [], []
    for x in sys.argv[1:]:
        if x == '--':
            jobs.append(cur)
            cur = []
        else:
            cur.append(x)
    jobs.append(cur)
    for j in jobs:
        if job(j):
            sys.exit(1)
