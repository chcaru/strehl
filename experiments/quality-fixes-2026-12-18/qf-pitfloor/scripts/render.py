"""Whole-stack device renders of lane qf-pitfloor under the shared lock, and any other command under it.

    python -B render.py <cell> [<cell> ...]                       cells below
    python -B render.py cmd <name> <GB> <program> [<argument> ...]    one command under the lock, log G:/strehl-work/qf-pitfloor/log/<name>.txt

Rules: a ticket for each job, at the head of the queue, no quiet flag, the memory asked for; stopped under 10 GB or after 15 minutes; captures only read; scratch
LOCALAPPDATA; a fresh cache; an own copy of the map. The settings are those of qf-c27/run27.py. No timing.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

LANE = 'qf-pitfloor'
S, G = pathlib.Path('C:/strehl-scratch/impl') / LANE, pathlib.Path('G:/strehl-work') / LANE
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
ENV = dict(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD='auto', STREHL_TEMPORAL_ENERGY='off', STREHL_DEPTH_MAP='on',
           STREHL_ALIGN_TILES='infocus', STREHL_HIGHLIGHT_SHIFT='fallback', STREHL_TONE_GROUND='key', STREHL_GROUND_REGION='robust',
           STREHL_PIXEL_SHIFT='remosaic', STREHL_PIXEL_SHIFT_ASSEMBLY='refused', STREHL_RESTORE_GLINTS='carry',
           STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
# {animal: [capture folder, warp map]}, kept out of the repository
CAP = json.load(open(G / 'captures.json')) if (G / 'captures.json').exists() else {}
FLOOR = dict(STREHL_GLINT_LAYER_RING='layer', STREHL_PYRAMID_COARSE_EVIDENCE='relative-contrast', STREHL_SITE_HITS='reject')
RECT = {'cy': '2304,1536,1024,896;1024,1152,896,896', 'be': '2560,1920,768,896'}
# cell: animal, program, switches, dump ('planes', 'finish' or nothing)
CELLS = {'cy-dump': ('cy', 'dump', {}, 'planes'), 'be-dump': ('be', 'dump', {}, 'planes'),
         'cy-floor': ('cy', 'dump', FLOOR, 'finish'), 'be-floor': ('be', 'dump', FLOOR, 'finish'),
         'cy-nolayer': ('cy', 'dump', dict(STREHL_GLINT_LAYER='off'), None), 'cy-norestore': ('cy', 'dump', dict(STREHL_OPTICAL_RESTORE='off'), None),
         # the haze rule's three settings and nothing else, for the ground (ground.py); these keep the finished picture, result.tiff
         'be-off': ('be', 'fold-dump', {}, None), 'be-relative': ('be', 'fold-dump', dict(STREHL_PYRAMID_COARSE_EVIDENCE='relative'), None),
         'be-contrast': ('be', 'fold-dump', dict(STREHL_PYRAMID_COARSE_EVIDENCE='relative-contrast'), None),
         'cy-plain': ('cy', 'fold-dump', {}, None), 'be-plain': ('be', 'fold-dump', {}, None),
         'cy-bare': ('cy', 'dump', dict(STREHL_GLINT_LAYER='off', STREHL_OPTICAL_RESTORE='off', STREHL_CARRY_RGB='raw'), None)}


def note(s):
    s = time.strftime('%Y-%m-%d %H:%M:%S ') + s
    print(s, flush=True)
    with open(S / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write(s + '\n')


def gb():
    return psutil.virtual_memory().available / 2 ** 30


def acquire(tag, need):
    ticket = short = None
    try:
        while True:
            if ticket is None:
                ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
                ticket.write_text('%s %s\n' % (LANE, tag))
                subprocess.run([sys.executable, '-I', '-B', str(pathlib.Path(__file__).with_name('guard.py')), 'start', str(os.getpid()), str(ticket), str(LOCK)], check=True)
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
            else:
                short = None
            time.sleep(5)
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


def job(tag, need, cmd, env, log):
    ticket = acquire(tag, need)
    low, why, t0 = gb(), '', time.time()
    try:
        with open(log, 'w', encoding='utf-8') as f:
            f.write('cmd: %s\nenv: %s\n' % (' '.join(map(str, cmd)), ' '.join('%s=%s' % k for k in sorted(env.items()) if k[0].startswith('STREHL'))))
            f.flush()
            p = subprocess.Popen(list(map(str, cmd)), env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
            while p.poll() is None:
                low = min(low, gb())
                why = 'STOPPED under 10 GB' if low < 10 else 'STOPPED after 15 minutes' if time.time() - t0 > 900 else ''
                if why:
                    for q in psutil.Process(p.pid).children(recursive=True):          # what it started ends with it
                        q.kill()
                    p.kill()
                    p.wait()
                    break
                time.sleep(.5)
            f.write('\nexit %s %s lowest available GB %.1f\n' % (p.returncode, why, low))
    finally:
        release(ticket)
    note('%s exit %s %s low %.1f' % (tag, p.returncode, why, low))
    return p.returncode


def clean():
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))} | dict(LOCALAPPDATA=str(S / 'local'))


def render(cell, exe=None, limit=None):
    animal, prog, extra, dump = CELLS[cell]
    cap, mapped = CAP[animal]
    exe = exe or S / 'bin' / ('strehl-%s.exe' % prog)
    out, work = G / 'masters' / cell, G / 'work' / cell
    for d in (work, G / 'dump' / cell):
        shutil.rmtree(d, ignore_errors=True)
    for d in (out, work, S / 'local'):
        d.mkdir(parents=True, exist_ok=True)
    before = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(cap).iterdir())]
    shutil.copyfile(mapped, work / 'warpmap.txt')
    env = clean() | ENV | extra | dict(STREHL_CACHE_DIR=str(work / 'cache'), STREHL_WARPMAP=str(work / 'warpmap.txt'), STREHL_HIGHLIGHT_REPORT=str(work / 'highlight-report.jsonl'))
    if dump:
        env |= dict(STREHL_HAZE_DUMP=str(G / 'dump' / cell), STREHL_HAZE_RECTS=RECT[animal], STREHL_HAZE_PLANES='on' if dump == 'planes' else 'off')
    cmd = [exe, 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', out / 'result.tiff', '--linear-master', out / 'master.tiff']
    rc = job(cell, 27, cmd, env, out / 'render.log')
    if cell not in ('be-off', 'be-relative', 'be-contrast'):
        (out / 'result.tiff').unlink(missing_ok=True)
    shutil.rmtree(work, ignore_errors=True)
    same = before == [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(cap).iterdir())]
    note('%s: capture unchanged %s' % (cell, same))
    return rc


if __name__ == '__main__':
    (G / 'log').mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == 'cmd':
        sys.exit(job(sys.argv[2], float(sys.argv[3]), sys.argv[4:], clean() | {k: v for k, v in os.environ.items() if k == 'PYTHONPATH'}, G / 'log' / (sys.argv[2] + '.txt')))
    for c in sys.argv[1:]:
        if render(c):
            sys.exit(note('stops at ' + c) or 1)
