"""Reviewer's runner: one heavy job at a time under the shared lock, one queue ticket per process.

    python -I lockrun.py <batch file>

Lines ('#' comments):
    render  <tag> <capture> EXE=<path> [MAP=<map file>] [KEY=VALUE | KEY=- ...]
    develop <out avif> <master> <recipe json> <preset> EXE=<path>
    scan    <log file> <python script> [args ...]
Renders go to runs\\<tag>, caches to work\\<tag> (fresh). The lock folder is made with its owner file already
inside (a rename), and lock and ticket are given back on every way out. Nothing starts while locks\\quiet.flag
exists: the flag is read again after the lock is taken.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

LANE = 'qf-review-flakeline'
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-review-flakeline')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
# The desktop's own settings (as every lane of this round renders) plus the round's memory limits.
BASE = dict(
    STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD='auto', STREHL_TEMPORAL_ENERGY='off', STREHL_DEPTH_MAP='on',
    STREHL_ALIGN_TILES='infocus', STREHL_ALIGN_CHOICE='infocus', STREHL_HIGHLIGHT_SHIFT='fallback',
    STREHL_TONE_GROUND='key', STREHL_GROUND_REGION='robust', STREHL_PIXEL_SHIFT='remosaic',
    STREHL_PIXEL_SHIFT_ASSEMBLY='refused', STREHL_RESTORE_GLINTS='carry', STREHL_DECODE_THREADS='4',
    STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
LAST_START = (16, 25)  # nothing heavy after 16:30


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def late():
    t = time.localtime()
    return (t.tm_hour, t.tm_min) >= LAST_START


def note(s):
    s = time.strftime('%Y-%m-%d %H:%M:%S ') + s
    print(s, flush=True)
    with open(SCR / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write(s + '\n')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


class Held:
    def __init__(self, what):
        self.what = what
        self.ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
        self.have = False

    def __enter__(self):
        self.ticket.write_text(self.what + '\n')
        try:
            while True:
                if late():
                    raise SystemExit('too late in the day for %s' % self.what)
                first = sorted(p.name for p in QUEUE.glob('*.txt'))[:1]
                if first == [self.ticket.name] and not QUIET.exists() and not LOCK.exists() and free_gb() >= 27:
                    tmp = LOCKS / ('gpu.lock.tmp-%d' % os.getpid())
                    shutil.rmtree(tmp, ignore_errors=True)
                    tmp.mkdir()
                    (tmp / 'owner.txt').write_text('%s %s pid %d %s\n' % (
                        LANE, self.what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                    try:
                        os.rename(tmp, LOCK)
                    except OSError:
                        shutil.rmtree(tmp, ignore_errors=True)
                    else:
                        self.have = True
                        if not QUIET.exists():
                            return self
                        shutil.rmtree(LOCK, ignore_errors=True)
                        self.have = False
                time.sleep(3)
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *a):
        if self.have:
            shutil.rmtree(LOCK, ignore_errors=True)
            self.have = False
        self.ticket.unlink(missing_ok=True)


def watch(cmd, env, log):
    low = start = free_gb()
    cpu = []
    t0 = time.time()
    p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                         creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    stopped = ''
    try:
        while p.poll() is None:
            low = min(low, free_gb())
            cpu.append(psutil.cpu_percent())
            if low < 10:
                p.kill()
                stopped = 'memory'
            time.sleep(1)
    finally:
        if p.poll() is None:
            p.kill()
    return p.returncode, stopped, start, low, time.time() - t0, sum(cpu) / max(1, len(cpu))


def clean_env():
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}


def render(tag, capture, over):
    out, work = SCR / 'runs' / tag, SCR / 'work' / tag
    if (out / 'master.tiff').exists():
        return note('%s exists, skipped' % tag)
    exe = over.pop('EXE')
    mp = over.pop('MAP', None)
    env = {**clean_env(), **BASE, **over}
    if mp:
        env['STREHL_ALIGN_CHOICE'] = '-'
    env = {k: v for k, v in env.items() if v != '-'}
    shutil.rmtree(work, ignore_errors=True)
    (work / 'cache').mkdir(parents=True)
    out.mkdir(parents=True, exist_ok=True)
    (SCR / 'local').mkdir(exist_ok=True)
    env.update(STREHL_CACHE_DIR=str(work / 'cache'), STREHL_HIGHLIGHT_REPORT=str(work / 'highlight-report.jsonl'),
               LOCALAPPDATA=str(SCR / 'local'))
    if mp:
        shutil.copyfile(mp, work / 'map.txt')
        env['STREHL_WARPMAP'] = str(work / 'map.txt')
    cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(out / 'master.tiff')]
    with Held('render ' + tag):
        with open(out / 'render.log', 'w', encoding='utf-8') as log:
            log.write('cmd: %s\nenv: %s\nexe sha256 %s\n' % (' '.join(cmd), ' '.join(
                sorted('%s=%s' % kv for kv in env.items() if kv[0].startswith('STREHL_'))), sha(exe)))
            log.flush()
            code, stopped, start, low, secs, cpu = watch(cmd, env, log)
    (out / 'result.tiff').unlink(missing_ok=True)
    ok = code == 0 and not stopped and (out / 'master.tiff').exists()
    note('%s exit %s %s start %.1f GB lowest %.1f GB host cpu %.0f %%, %.0f s; master %s' % (
        tag, code, stopped, start, low, cpu, secs, sha(out / 'master.tiff') if ok else 'NONE'))
    if mp:
        note('%s map after the render %s' % (tag, sha(work / 'map.txt')[:16]))


def develop(out, master, recipe, preset, over):
    if pathlib.Path(out).exists():
        return note('%s exists, skipped' % out)
    exe = over.pop('EXE')
    env = {**clean_env(), **over, 'LOCALAPPDATA': str(SCR / 'local'), 'STREHL_CACHE_DIR': str(SCR / 'work' / 'develop')}
    cmd = [exe, 'develop', master, '--recipe', recipe, '--export-presets', str(SCR / 'export-presets.json'),
           '--preset', preset, '--without-side-files', '--seed-ground-key', '--out', out]
    with Held('develop'):
        with open(out + '.log', 'w', encoding='utf-8') as log:
            log.write(' '.join(cmd) + '\n')
            log.flush()
            code, stopped, start, low, secs, cpu = watch(cmd, env, log)
    note('develop %s %s exit %s %s %s' % (out, preset, code, stopped, sha(out)[:16] if code == 0 else 'NONE'))


def scan(logname, *cmd):
    with Held('scan ' + pathlib.Path(logname).name):
        with open(SCR / 'logs' / logname, 'w', encoding='utf-8') as log:
            code, stopped, start, low, secs, cpu = watch([sys.executable, '-X', 'faulthandler', '-B', *cmd], dict(os.environ), log)
    note('scan %s exit %s %s %.0f s' % (logname, code, stopped, secs))


if __name__ == '__main__':
    done = set()
    while True:  # lines may be added to the batch file while it runs
        todo = [s for s in open(sys.argv[1], encoding='utf-8').read().splitlines()
                if s.split('#')[0].strip() and s not in done]
        if not todo:
            break
        s = todo[0]
        done.add(s)
        w = s.split('#')[0].split()
        kv = lambda q: dict(x.split('=', 1) for x in q)
        if w[0] == 'render':
            render(w[1], w[2], kv(w[3:]))
        elif w[0] == 'develop':
            develop(*w[1:5], kv(w[5:]))
        elif w[0] == 'scan':
            scan(*w[1:])
        else:
            note('unknown line ' + s)
    note('batch done %s' % sys.argv[1])
