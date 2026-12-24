"""Lane tb3-review-engine: heavy jobs under the shared lock, one at a time, with this lane's own programs and folders.

    python -B run.py stack <tag> base|hand [KEY=VALUE ...]     one whole device render of the 131-plane stack
    python -B run.py script <tag> <script.py> [argument ...]    a script that uses the card or much memory
The environment of a render is the designers' (engine-ports/render.py, `base_env`), with the memory rule of the lanes.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

LANE = 'tb3-review-engine'
G = pathlib.Path('G:/strehl-work/tb3-review-engine')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
CAPTURE = 'C:/strehl-scratch/impl/rig/caps/sternocera/stack-1798026419110-651'
MAP = 'C:/strehl-scratch/impl/qf-sternocera/stage-c/maps/A.txt'


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def say(line):
    line = time.strftime('%H:%M:%S ') + line
    print(line, flush=True)
    with open(G / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def clean_env(work):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update(LOCALAPPDATA=str(G / 'local'), STREHL_CACHE_DIR=str(work / 'cache'))
    return env


def watched(cmd, env, log, limit):
    with open(log, 'w', encoding='utf-8', errors='replace') as f:
        f.write('cmd: %s\nenv: %s\n' % (' '.join(map(str, cmd)), ' '.join('%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith('STREHL_'))))
        f.flush()
        p = psutil.Popen([str(c) for c in cmd], env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x00004000)
        peak, low, t0, why = 0, 999.0, time.time(), ''
        while p.poll() is None:
            try:
                peak = max(peak, sum(q.memory_info().rss for q in [p] + p.children(recursive=True)))
            except psutil.Error:
                pass
            low = min(low, free_gb())
            if low < 10 or time.time() - t0 > limit:
                why = 'STOPPED by the watchdog (%.1f GB free, %.0f s)' % (low, time.time() - t0)
                for q in ([p] + p.children(recursive=True))[::-1]:
                    q.kill()
                break
            time.sleep(0.5)
        p.wait()
        f.write('\nexit %d %s; working set at most %.1f GB, %.1f GB free at least, %.0f s\n' % (p.returncode, why, peak / 2 ** 30, low, time.time() - t0))
    return p.returncode, why, peak / 2 ** 30, low, time.time() - t0


def main():
    kind, tag = sys.argv[1:3]
    need = 34.0 if kind == 'stack' else 20.0
    ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
    held, head = False, None
    try:
        ticket.write_text('%s %s\n' % (LANE, tag))
        while True:
            first = min((t.name for t in QUEUE.glob('*.txt')), default=ticket.name)
            if first == ticket.name and not QUIET.exists() and not LOCK.exists():
                if free_gb() >= need:
                    try:
                        LOCK.mkdir()
                        held = True
                        break
                    except FileExistsError:
                        pass
                else:
                    head = head or time.time()
                    if time.time() - head > 100:         # at the head and cannot start: to the back of the queue
                        ticket.unlink()
                        ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
                        ticket.write_text('%s %s\n' % (LANE, tag))
                        head = None
            time.sleep(3)
        (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, tag, time.strftime('%Y-%m-%d %H:%M:%S')))
        work = G / 'work' / tag
        if work.exists():
            shutil.rmtree(work)
        (work / 'cache').mkdir(parents=True)
        env = clean_env(work)
        say('%s starts, %.1f GB free' % (tag, free_gb()))
        if kind == 'script':
            r = watched([sys.executable, '-B', *sys.argv[3:]], env, work / 'log.txt', 840)
            say('%s exit %d %s; %.1f GB at most; %.0f s' % (tag, r[0], r[1], r[2], r[4]))
        else:
            out = G / 'out' / tag
            out.mkdir(parents=True, exist_ok=True)
            env.update(STREHL_UI_PROGRESS='1', STREHL_GPU_FOLD='auto', STREHL_TEMPORAL_ENERGY='off', STREHL_DEPTH_MAP='on',
                       STREHL_ALIGN_TILES='infocus', STREHL_HIGHLIGHT_SHIFT='fallback', STREHL_TONE_GROUND='key',
                       STREHL_GROUND_REGION='robust', STREHL_PIXEL_SHIFT='remosaic', STREHL_PIXEL_SHIFT_ASSEMBLY='refused',
                       STREHL_RESTORE_GLINTS='carry', STREHL_HIGHLIGHT_REPORT=str(work / 'highlight-report.jsonl'),
                       STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
            shutil.copyfile(MAP, work / 'warpmap.txt')
            env['STREHL_WARPMAP'] = str(work / 'warpmap.txt')
            env.update(x.split('=', 1) for x in sys.argv[4:])
            exe = G / 'bin' / (sys.argv[3] + '.exe')
            before = sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in pathlib.Path(CAPTURE).rglob('*'))
            r = watched([exe, 'stack', CAPTURE, '--merge', 'pyramid', '--srgb', '--out', out / 'result.tiff', '--linear-master', out / 'master.tiff'],
                        env, work / 'log.txt', 840)
            after = sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in pathlib.Path(CAPTURE).rglob('*'))
            digest = sha(out / 'master.tiff') if r[0] == 0 and not r[1] else None
            (work / 'result.json').write_text(json.dumps(dict(tag=tag, exe=exe.name, exe_sha=sha(exe), set=sys.argv[4:], exit=r[0], master=digest), indent=1))
            say('%s %s exit %d %s; master %s; capture untouched %s; %.1f GB at most, %.1f free at least; %.0f s' % (
                tag, sys.argv[3], r[0], r[1], digest, before == after, r[2], r[3], r[4]))
    finally:
        if held:
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()
        ticket.unlink(missing_ok=True)


main()
