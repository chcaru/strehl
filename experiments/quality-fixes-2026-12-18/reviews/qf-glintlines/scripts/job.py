"""Heavy jobs of this review, one at a time under the shared lock.
  python -B job.py render <name> <exe path> [--keep X,Y,W,H[,T]] [--set A=B ...] [--stack beetle]
  python -B job.py run <name> <GB to start> -- <command ...>
"""
import hashlib, json, os, pathlib, shutil, subprocess, sys, time
import psutil
LANE = 'qf-review-glintlines'
G = pathlib.Path('G:/strehl-work/qf-review-glintlines')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
ENV = dict(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD='auto', STREHL_TEMPORAL_ENERGY='off', STREHL_DEPTH_MAP='on',
           STREHL_ALIGN_TILES='infocus', STREHL_HIGHLIGHT_SHIFT='fallback', STREHL_TONE_GROUND='key',
           STREHL_GROUND_REGION='robust', STREHL_PIXEL_SHIFT='remosaic', STREHL_PIXEL_SHIFT_ASSEMBLY='refused',
           STREHL_RESTORE_GLINTS='carry', STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048',
           STREHL_PYRAMID_WORKERS='2')


def note(s):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + s
    print(line, flush=True)
    with open(G / 'log/ledger.txt', 'a', encoding='utf8') as f:
        f.write(line + '\n')


def gb():
    return psutil.virtual_memory().available / 2**30


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def acquire(tag, need):
    ticket = None
    short = None
    try:
        while True:
            if ticket is None:
                ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
                ticket.write_text('%s %s\n' % (LANE, tag))
                short = None
            names = sorted(t.name for t in QUEUE.iterdir())
            if names and names[0] == ticket.name and not LOCK.exists() and not QUIET.exists():
                if gb() >= need:
                    tmp = LOCKS / ('.%s-%d' % (LANE, os.getpid()))
                    tmp.mkdir(exist_ok=True)
                    (tmp / 'owner.txt').write_text('%s %s pid %d %s\n' % (LANE, tag, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                    try:
                        tmp.rename(LOCK)
                        return ticket
                    except OSError:
                        shutil.rmtree(tmp, ignore_errors=True)
                short = short or time.time()
                if time.time() - short > 90:
                    ticket.unlink(missing_ok=True)
                    ticket = None
                    note('%s: %.1f GB available, %d needed; ticket to the back' % (tag, gb(), need))
                    time.sleep(20)
            else:
                short = None
            time.sleep(3)
    except BaseException:
        if ticket:
            ticket.unlink(missing_ok=True)
        raise


def release(ticket):
    try:
        if 'pid %d ' % os.getpid() in (LOCK / 'owner.txt').read_text():
            (LOCK / 'owner.txt').unlink()
            LOCK.rmdir()
    except OSError as e:
        note('lock: %s' % e)
    ticket.unlink(missing_ok=True)


def go(tag, need, cmd, env, log, cwd=None):
    t = acquire(tag, need)
    low = gb()
    ws = com = 0
    why = ''
    t0 = time.time()
    trace = []
    try:
        with open(log, 'w', encoding='utf8') as f:
            f.write('cmd: %s\nenv: %s\n' % (' '.join(map(str, cmd)), ' '.join('%s=%s' % k for k in sorted(env.items()) if k[0].startswith('STREHL'))))
            f.flush()
            p = subprocess.Popen(list(map(str, cmd)), env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000, cwd=cwd)
            q = psutil.Process(p.pid)
            while p.poll() is None:
                low = min(low, gb())
                try:
                    fam = [q] + q.children(recursive=True)
                    mi = [x.memory_info() for x in fam]
                    ws = max(ws, sum(m.peak_wset for m in mi))
                    com = max(com, sum(m.peak_pagefile for m in mi))
                    trace.append((round(time.time() - t0, 1), round(sum(m.wset for m in mi) / 2**30, 2), round(sum(m.pagefile for m in mi) / 2**30, 2), round(sum(m.private for m in mi) / 2**30, 2)))
                except psutil.Error:
                    pass
                why = 'STOPPED under 10 GB' if low < 10 else 'STOPPED after 15 minutes' if time.time() - t0 > 900 else ''
                if why:
                    for x in q.children(recursive=True):
                        x.kill()
                    p.kill()
                    p.wait()
                    break
                time.sleep(.25)
    finally:
        release(t)
    (G / 'log' / (tag + '.mem.json')).write_text(json.dumps(trace))
    r = dict(tag=tag, exit=p.returncode, stopped=why, seconds=round(time.time() - t0, 1), peak_ws=round(ws / 2**30, 2), peak_commit=round(com / 2**30, 2), low=round(low, 1))
    note(json.dumps(r))
    return r


def base_env(work):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_', 'BENCH_'))}
    return env | dict(LOCALAPPDATA=str(G / 'local'), STREHL_CACHE_DIR=str(work / 'cache'), TEMP=str(G / 'temp'), TMP=str(G / 'temp'))


def opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a else d


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'run':
        i = a.index('--')
        work = G / 'work' / a[1]
        work.mkdir(parents=True, exist_ok=True)
        env = base_env(work)
        env['STREHL_CACHE_DIR'] = str(G / 'cache-fold')
        r = go(a[1], float(a[2]), a[i + 1:], env, G / ('log/%s.log' % a[1]))
        sys.exit(0 if r['exit'] == 0 else 1)
    name, exe = a[1], a[2]
    cap, mapped = CAP[opt(a, '--stack', 'beetle')]
    work = G / 'work' / name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    out = G / 'out' / name
    out.mkdir(parents=True, exist_ok=True)
    env = base_env(work) | ENV | dict(STREHL_HIGHLIGHT_REPORT=str(work / 'hl.jsonl'), STREHL_WARPMAP=str(work / 'warpmap.txt'))
    for i, x in enumerate(a):
        if x == '--set':
            n, v = a[i + 1].split('=', 1)
            env[n] = v
    shutil.copyfile(mapped, work / 'warpmap.txt')
    cmd = [exe, 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', out / 'result.tiff', '--linear-master', out / 'master.tiff']
    if opt(a, '--keep'):
        cmd += ['--keep-window', opt(a, '--keep'), '--window-store', G / 'store']
    look = lambda: [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(cap).iterdir())]
    before = look()
    r = go(name, 40, cmd, env, G / ('log/%s.log' % name))
    r['input_unchanged'] = before == look()
    m = out / 'master.tiff'
    r['master'] = sha(m) if m.exists() else None
    (out / 'run.json').write_text(json.dumps(r, indent=1))
    note('%s master %s input unchanged %s' % (name, r['master'], r['input_unchanged']))
    sys.exit(0 if r['exit'] == 0 else 1)
