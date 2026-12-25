"""The haze rule from size 1: runs jobs one after the other under the shared render lock, several short ones in one hold. A copy of
qf-hazefloor/scripts/lane.py; changed: names and paths.

    python -B lane.py <batch file>

Batch lines:
    stack <tag> <exe: mine|c25> <capture> [need=<GB to start>] [cache=<name>] [map=<file>] [KEY=VALUE ...]
    dev   <tag> <master> <recipe> <Web|HDR> <out.avif> [KEY=VALUE ...]
    run   <tag> <GB needed>[:<seconds at the most>] <command ...>

`cache` names a folder under scratch/cache that is kept; without it the run gets a fresh one. A line that fails ends
the batch, except when its tag starts with `may-`."""
import hashlib, json, os, pathlib, shutil, subprocess, sys, time      # noqa: E401
import psutil

LANE = 'qf-hazefine'
S = pathlib.Path('C:/strehl-scratch/impl') / LANE
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
UNTIL = os.environ.get('LANE_UNTIL', '2100-01-01 00:00')      # nothing starts after this
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
EXE = {'mine': str(S / 'bin' / 'strehl.exe'),                 # the build under check; its commit is in the record
       'c25': 'C:/strehl-scratch/impl/qf-c25/package/c25/strehl-cli.exe'}
RUNS = pathlib.Path('G:/strehl-work/qf-hazefine/runs')
ENV = dict(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD='on', STREHL_TEMPORAL_ENERGY='off', STREHL_DEPTH_MAP='on',
           STREHL_ALIGN_TILES='infocus', STREHL_HIGHLIGHT_SHIFT='fallback', STREHL_TONE_GROUND='key', STREHL_GROUND_REGION='robust',
           STREHL_PIXEL_SHIFT='remosaic', STREHL_PIXEL_SHIFT_ASSEMBLY='refused', STREHL_RESTORE_GLINTS='carry',
           STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2', STREHL_FOLD_TRACE='1')


def note(s):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + s
    print(line, flush=True)
    with open(S / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def gb():
    return psutil.virtual_memory().available / 2 ** 30


def acquire(tag, need):
    while True:      # a ticket that cannot start steps behind the next that can
        if ticket := wait(tag, need):
            return ticket
        note('%s: at the head without %g GB (%.1f available): the ticket goes to the back' % (tag, need, gb()))


def wait(tag, need):
    ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
    ticket.write_text('%s %s\n' % (LANE, tag))
    subprocess.run([sys.executable, '-I', '-B', str(pathlib.Path(__file__).with_name('guard.py')), 'start', str(os.getpid()), str(ticket), str(LOCK)], check=True)
    short = None
    try:
        while True:
            if time.strftime('%Y-%m-%d %H:%M') >= UNTIL:
                raise SystemExit('not started: %s, past %s' % (tag, UNTIL))
            names = sorted(t.name for t in QUEUE.iterdir())
            if len(names) > 1 and names[0] == ticket.name and not LOCK.exists() and gb() < need:
                short = short or time.time()
                if time.time() - short > 60:
                    ticket.unlink(missing_ok=True)
                    return None
            else:
                short = None
            if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists() and gb() >= need:
                tmp = LOCKS / ('.%s-%d' % (LANE, os.getpid()))
                tmp.mkdir(exist_ok=True)
                (tmp / 'owner.txt').write_text('%s %s pid %d %s\n' % (LANE, tag, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                try:
                    tmp.rename(LOCK)
                    return ticket
                except OSError:
                    shutil.rmtree(tmp, ignore_errors=True)
            time.sleep(5)
    except BaseException:
        ticket.unlink(missing_ok=True)
        raise


def release(ticket):
    try:
        own = (LOCK / 'owner.txt').read_text()
        if own.startswith(LANE) and 'pid %d ' % os.getpid() in own:
            (LOCK / 'owner.txt').unlink()
            LOCK.rmdir()
    except OSError as e:
        note('lock: %s' % e)
    ticket.unlink(missing_ok=True)


def watched(cmd, env, log):
    with open(log, 'w', encoding='utf-8') as f:
        f.write('cmd: %s\nenv: %s\nstart %s\n' % (' '.join(map(str, cmd)), ' '.join('%s=%s' % k for k in sorted(env.items())
                if k[0].startswith(('STREHL', 'RAYON'))), time.strftime('%Y-%m-%d %H:%M:%S')))
        f.flush()
        p = subprocess.Popen([str(c) for c in cmd], env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
        low, why, peak = gb(), '', 0
        try:
            while p.poll() is None:
                low = min(low, gb())
                try:
                    peak = max(peak, psutil.Process(p.pid).memory_info().peak_pagefile)
                except psutil.Error:
                    pass
                if low < 10:
                    why = 'STOPPED: %.1f GB available' % low
                    break
                if QUIET.exists():
                    why = 'STOPPED: the quiet flag came up'
                    break
                time.sleep(1)
        finally:
            if p.poll() is None:
                for q in psutil.Process(p.pid).children(recursive=True) + [psutil.Process(p.pid)]:
                    q.kill()
                p.wait()
        f.write('\nexit %d %s lowest-available-gb %.1f peak-private-gb %.2f end %s\n' % (p.returncode, why, low, peak / 2 ** 30, time.strftime('%Y-%m-%d %H:%M:%S')))
    return p.returncode, why, low


def base():
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    e['LOCALAPPDATA'] = str(S / 'local')
    e['TEMP'] = e['TMP'] = 'G:/strehl-work/qf-hazefine/tmp'
    return e


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).iterdir())]


def stack(tag, exe, cap, *kv):
    kv = dict(x.split('=', 1) for x in kv)
    out = RUNS / tag
    out.mkdir(parents=True, exist_ok=True)
    kv.pop('need', None)
    keep = kv.pop('cache', None)
    cache = S / 'cache' / (keep or 'fresh-' + tag)
    if not keep:
        shutil.rmtree(cache, ignore_errors=True)
    cache.mkdir(parents=True, exist_ok=True)
    env = base() | ENV | dict(STREHL_CACHE_DIR=str(cache), STREHL_HIGHLIGHT_REPORT=str(out / 'highlight-report.jsonl'))
    if m := kv.pop('map', None):
        shutil.copyfile(m, out / 'warpmap.txt')
        env['STREHL_WARPMAP'] = str(out / 'warpmap.txt')
    env |= kv
    env = {k: v for k, v in env.items() if v != '-'}      # KEY=- takes the variable out
    before = listing(cap)
    (out / 'master.tiff').unlink(missing_ok=True)
    rc, why, low = watched([EXE[exe], 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', out / 'result.tiff', '--linear-master', out / 'master.tiff'],
                           env, out / 'render.log')
    (out / 'result.tiff').unlink(missing_ok=True)
    h = sha(out / 'master.tiff') if (out / 'master.tiff').exists() else None
    for m in cache.glob('*.warpmap.txt'):
        shutil.copyfile(m, out / ('solved-' + m.name))
    hot = [x.strip() for x in open(out / 'render.log', encoding='utf-8', errors='replace') if x.startswith(('coarse evidence', 'gpu fold', 'hot', 'site hits       :')) or 'relative evidence keeps' in x or 'gpu memory' in x]
    note('%s stack exe %s %s cache %s set %s exit %d %s master %s input unchanged %s low %.1f GB | %s' % (
        tag, exe, sha(EXE[exe])[:16], keep or 'fresh', kv, rc, why, h, before == listing(cap), low, ' | '.join(hot)[:900]))
    if not keep:
        shutil.rmtree(cache, ignore_errors=True)
    return rc == 0


def dev(tag, master, recipe, preset, out, *kv):
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    log = S / 'work' / (tag + '.log')
    rc, why, low = watched([EXE['mine'], 'develop', master, '--recipe', recipe, '--seed-ground-key', '--without-side-files', '--out', out,
                            '--export-presets', S / 'owner' / 'export-presets.json', '--preset', preset], base() | dict(x.split('=', 1) for x in kv), log)
    key = [x.strip() for x in open(log, encoding='utf-8', errors='replace') if 'ground' in x.lower() and x[:3] not in ('cmd', 'env')]
    note('%s develop %s exit %d %s sha256 %s | %s' % (tag, preset, rc, why, sha(out)[:16] if out.exists() else None, ' | '.join(key)[:600]))
    return rc == 0


def run(tag, need, *cmd):
    rc, why, low = watched(cmd, base(), S / 'work' / (tag + '.log'))
    note('%s run exit %d %s low %.1f GB' % (tag, rc, why, low))
    return rc == 0


if __name__ == '__main__':
    for d in ('work', 'cache', 'local', 'owner'):
        (S / d).mkdir(parents=True, exist_ok=True)
    ticket, since = None, 0
    for line in open(sys.argv[1], encoding='utf-8'):
        a = line.split('#', 1)[0].split()
        if not a:
            continue
        need, longest = {'stack': (27, 240), 'dev': (14, 90)}.get(a[0]) or [float(v) for v in (a[2] + ':840').split(':')[:2]]
        need = max([need, *(float(v[5:]) for v in a if a[0] == 'stack' and v.startswith('need='))])
        # several short jobs in one hold, of 15 minutes at the most
        if ticket and (time.time() - since + longest > 890 or QUIET.exists() or gb() < need):
            release(ticket)
            ticket = None
        if not ticket:
            ticket, since = acquire(a[1], need), time.time()
        try:
            ok = dict(stack=stack, dev=dev, run=run)[a[0]](*a[1:])
        except BaseException:
            release(ticket)
            raise
        if not ok and not a[1].startswith('may-'):
            release(ticket)
            note('batch ends: %s failed' % a[1])
            sys.exit(1)
    if ticket:
        release(ticket)
    note('batch done ' + sys.argv[1])
