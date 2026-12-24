"""Lane qf-glintring: renders and heavy jobs under the render lock, one ticket a job.

    python -I run.py <batch file>

Batch lines (`#` starts a comment):
    stack <tag> <subject> [EXE=<name>] [KEY=VALUE ...]     a render of SUBJECTS[subject]
    run   <tag> <GB needed to start> <command> [args ...]  any other heavy job

From the qf-sternocera review's render.py. The environment is the desktop's for a four-shot capture with every setting
at its default (jobs.rs `render_command`), plus the round's memory limits. A subject with a map is placed by a copy of
that map; the others solve their own into a private cache. The cache is deleted after the run. Every STREHL_* that was
inherited is removed. LOCALAPPDATA is a scratch folder. The capture's listing is compared before and after.

Rules (binding sheet of 2026-12-23): a ticket in locks/queue, wait until it is the oldest with no gpu.lock and no
quiet.flag; start with 27 GB available; a watchdog stops the job's own tree under 10 GB; below normal priority.
A run in progress when the quiet flag appears may finish. A master already there with a recorded hash is not made again.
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

LANE = 'qf-glintring'
S = pathlib.Path('C:/strehl-scratch/impl/qf-glintring')
G = pathlib.Path('G:/strehl-work/qf-glintring')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
EXES = {'c25': 'C:/strehl-scratch/impl/qf-c25/package/c25/strehl-cli.exe', 'rim': 'G:/strehl-work/qf-glintring/bin/strehl-rim.exe'}
CAPS, OWN, MAPS = 'C:/strehl-scratch/impl/rig/caps/', 'D:/StrehlCaptures/', 'C:/strehl-scratch/impl/qf-restack/work/'
SUBJECTS = {
    'sternA': (CAPS + 'sternocera/stack-1798026419110-651', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/maps/A.txt'),
    'sternB': (CAPS + 'sternocera/stack-1798032169768-651', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/maps/B.txt'),
    'jav': (CAPS + 'javanica/stack-1797937805213-651', 'C:/strehl-scratch/impl/qf-javanicafinish/maps/p1-infocus.warpmap.txt'),
    'jav2': (CAPS + 'javanica/stack-1797942814101-651', None),
    'n11': (CAPS + 'night11/product/stack-1797591159745-115392', None),
    'dfly': (OWN + 'stack-1795713444768-14989', MAPS + 'dfly/stack-1795713444768-14989-6ecc1f665f527de2.warpmap.txt'),
    'ggs': (OWN + 'stack-1796516720085-650', MAPS + 'ggs/stack-1796516720085-650-2983e982cdb80a04.warpmap.txt'),
    'gs': (OWN + 'stack-1796268703331-23913', MAPS + 'gs/stack-1796268703331-23913-61270763f2a1c311.warpmap.txt'),
    'gw': (OWN + 'stack-1795460665629-8651', MAPS + 'gw/stack-1795460665629-8651-9a29f3e201abfb2b.warpmap.txt'),
}
READ_ONLY = [pathlib.Path(p) for p in ('D:/', 'E:/', 'F:/', os.environ['LOCALAPPDATA'], 'C:/Users/chris/Pictures', 'C:/strehl-scratch/impl/rig')]


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def note(line):
    with open(S / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).iterdir())]


def may_write(p):
    r = os.path.normcase(os.path.realpath(p))
    assert not any(r.startswith(os.path.normcase(os.path.realpath(x))) for x in READ_ONLY), p


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(S / 'local')
    return env


def watched(cmd, env, log_path):
    with open(log_path, 'w', encoding='utf-8', errors='replace') as log:
        log.write('cmd: %s\nenv: %s\nstart %s available_gb %.1f\n' % (' '.join(map(str, cmd)), ' '.join(
            '%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith('STREHL_')), time.strftime('%Y-%m-%d %H:%M:%S'), free_gb()))
        log.flush()
        p = subprocess.Popen([str(c) for c in cmd], env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        ps, low, peak, stopped = psutil.Process(p.pid), 1e9, 0, ''
        while p.poll() is None:
            low = min(low, free_gb())
            try:
                tree = [ps] + ps.children(recursive=True)
                peak = max(peak, sum(getattr(q.memory_info(), 'private', 0) for q in tree))
            except psutil.Error:
                pass
            if low < 10:
                stopped = 'STOPPED by the watchdog at %.1f GB available' % low
                for q in tree[::-1]:
                    try:
                        q.kill()
                    except psutil.Error:
                        pass
                break
            time.sleep(1)
        p.wait()
        log.write('\nexit %d %s lowest_available_gb %.1f peak_private_gb %.1f\n' % (p.returncode, stopped, low, peak / 2 ** 30))
    return p.returncode, stopped, low, peak / 2 ** 30


def acquire(tag, need):
    t = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
    t.write_text('%s %s\n' % (LANE, tag))
    try:
        while True:
            names = sorted(q.name for q in QUEUE.iterdir())
            if names and names[0] == t.name and not QUIET.exists() and not LOCK.exists() and free_gb() >= need:
                try:
                    LOCK.mkdir()
                    (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, tag, time.strftime('%Y-%m-%d %H:%M:%S')))
                    return t
                except FileExistsError:
                    pass
            time.sleep(5)
    except BaseException:
        t.unlink(missing_ok=True)
        raise


def release(t):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()
    t.unlink(missing_ok=True)


def stack(tag, subject, kv):
    exe = EXES[kv.pop('EXE', 'c25')]
    cap, mp = SUBJECTS[subject]
    out, work = G / 'out' / tag, G / 'work' / tag
    may_write(out)
    may_write(work)
    if (out / 'run.json').exists():
        note('%s is there already' % tag)
        return True
    shutil.rmtree(work, ignore_errors=True)
    (work / 'cache').mkdir(parents=True)
    out.mkdir(parents=True, exist_ok=True)
    env = clean_env()
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on',
        'STREHL_HIGHLIGHT_REPORT': str(work / 'highlight-report.jsonl'), 'STREHL_ALIGN_TILES': 'infocus',
        'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key', 'STREHL_GROUND_REGION': 'robust',
        'STREHL_CACHE_DIR': str(work / 'cache'), 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'})
    if mp:
        shutil.copyfile(mp, work / 'warpmap.txt')
        env['STREHL_WARPMAP'] = str(work / 'warpmap.txt')
    env.update(kv)
    before = listing(cap)
    master = out / 'master.tiff'
    rc, stopped, low, peak = watched([exe, 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', str(work / 'result.tiff'), '--linear-master',
                                      str(master)], env, out / 'render.log')
    same = before == listing(cap)
    h = sha(master) if rc == 0 and not stopped else None
    lines = [x.strip()[:260] for x in open(out / 'render.log', encoding='utf-8', errors='replace') if x.startswith(('glint layer', 'gpu fold'))]
    info = dict(tag=tag, subject=subject, capture=cap, map=mp, map_sha256=sha(mp) if mp else None, exe=exe, exe_sha256=sha(exe), set=kv, exit=rc,
                stopped=stopped, master_sha256=h, input_unchanged=same, lowest_available_gb=round(low, 1), peak_private_gb=round(peak, 1), lines=lines)
    note('%s %s %s exit %d master %s input-unchanged %s lowest-gb %.1f peak-gb %.1f %s' % (tag, subject, kv, rc, h, same, low, peak, stopped))
    for x in ('result.depth.json', 'result.depth.tif'):
        if (work / x).exists():
            shutil.copyfile(work / x, out / x)
    if not mp:
        for m in (work / 'cache').rglob('*.warpmap.txt'):
            shutil.copyfile(m, out / m.name)
    shutil.rmtree(work / 'cache', ignore_errors=True)
    (work / 'result.tiff').unlink(missing_ok=True)
    if h and same:
        (out / 'run.json').write_text(json.dumps(info, indent=1))
    return bool(h and same)


def main(batch):
    for line in open(batch, encoding='utf-8'):
        a = line.split('#', 1)[0].split()
        if not a:
            continue
        if a[0] == 'stack' and (G / 'out' / a[1] / 'run.json').exists():
            note('%s is there already' % a[1])
            continue
        t = acquire(a[1], 27.0 if a[0] == 'stack' else float(a[2]))
        try:
            if a[0] == 'stack':
                ok = stack(a[1], a[2], dict(x.split('=', 1) for x in a[3:]))
            else:
                rc, stopped, low, peak = watched(a[3:], dict(clean_env(), PYTHONDONTWRITEBYTECODE='1'), S / 'log' / (a[1] + '.log'))
                note('%s run exit %d %s lowest-gb %.1f peak-gb %.1f' % (a[1], rc, stopped, low, peak))
                ok = rc == 0 and not stopped
        finally:
            release(t)
        if not ok:
            note('batch ended at %s' % a[1])
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
