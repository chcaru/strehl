"""Review of qf-glintring: renders and heavy jobs under the shared lock, one ticket a job.

    python -I run.py <batch file>
Batch lines:
    stack <tag> <subject> EXE=<name> [KEY=VALUE ...]
    run   <tag> <GB needed to start> <command> [args ...]
A ticket at the head that cannot start for want of memory is withdrawn after 90 s and put in again at the back.
A job is stopped (its own tree only) under 10 GB available, and after 15 minutes under the lock."""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

LANE = 'qf-review-glintring'
S = pathlib.Path('C:/strehl-scratch/impl/qf-review-glintring')
G = pathlib.Path('G:/strehl-work/qf-review-glintring')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
EXES = {'c26': 'C:/strehl-scratch/impl/qf-c26/package/c26/strehl-cli.exe', 'head': str(G / 'bin/strehl-head.exe')}
SUBJECTS = {'bfly': 'D:/StrehlCaptures/stack-1796648455445-2293'}
LIMIT = 15 * 60


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def note(line):
    with open(S / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write(line + '\n')
    print(line, flush=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).iterdir())]


def clean_env():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(S / 'local')
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    return env


def watched(cmd, env, log_path):
    pathlib.Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, 'w', encoding='utf-8', errors='replace') as log:
        log.write('cmd: %s\nenv: %s\navailable_gb %.1f\n' % (' '.join(map(str, cmd)), ' '.join('%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith('STREHL_')), free_gb()))
        log.flush()
        t0 = time.time()
        p = subprocess.Popen([str(c) for c in cmd], env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        ps, low, ws, priv, stopped = psutil.Process(p.pid), 1e9, 0, 0, ''
        while p.poll() is None:
            low = min(low, free_gb())
            tree = [ps]
            try:
                tree = [ps] + ps.children(recursive=True)
                m = [q.memory_info() for q in tree]
                ws, priv = max(ws, sum(x.rss for x in m)), max(priv, sum(getattr(x, 'private', 0) for x in m))
            except psutil.Error:
                pass
            if low < 10 or time.time() - t0 > LIMIT:
                stopped = 'STOPPED by the watchdog at %.1f GB available after %d s' % (free_gb(), time.time() - t0)
                for q in tree[::-1]:
                    try:
                        q.kill()
                    except psutil.Error:
                        pass
                break
            time.sleep(1)
        p.wait()
        log.write('\nexit %d %s lowest_available_gb %.1f peak_working_set_gb %.1f peak_private_gb %.1f\n' % (p.returncode, stopped, low, ws / 2 ** 30, priv / 2 ** 30))
    return p.returncode, stopped, round(low, 1), round(ws / 2 ** 30, 1), round(priv / 2 ** 30, 1)


def acquire(tag, need):
    while True:
        while sum(LANE in q.name for q in QUEUE.iterdir()) >= 2:      # two tickets at most
            time.sleep(7)
        t = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
        t.write_text('%s %s\n' % (LANE, tag))
        head = None
        try:
            while True:
                names = sorted(q.name for q in QUEUE.iterdir())
                first = bool(names) and names[0] == t.name and not QUIET.exists() and not LOCK.exists()
                if first and free_gb() >= need:
                    try:
                        LOCK.mkdir()
                        (LOCK / 'owner.txt').write_text('%s %s\n' % (LANE, tag))
                        return t
                    except FileExistsError:
                        pass
                elif first:
                    head = head or time.time()
                    if time.time() - head > 90:
                        break
                time.sleep(5)
        except BaseException:
            t.unlink(missing_ok=True)
            raise
        t.unlink(missing_ok=True)
        time.sleep(20)


def release(t):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()
    t.unlink(missing_ok=True)


def stack(tag, subject, kv):
    exe, cap = EXES[kv.pop('EXE')], SUBJECTS[subject]
    out, work = G / 'out' / tag, G / 'work' / tag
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
    mp = kv.pop('MAP', None)
    if mp:
        shutil.copyfile(mp, work / 'warpmap.txt')
        env['STREHL_WARPMAP'] = str(work / 'warpmap.txt')
    env.update(kv)
    before, master = listing(cap), out / 'master.tiff'
    rc, stopped, low, ws, priv = watched([exe, 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', str(work / 'result.tiff'), '--linear-master', str(master)],
                                         env, out / 'render.log')
    same = before == listing(cap)
    h = sha(master) if rc == 0 and not stopped else None
    info = dict(tag=tag, subject=subject, exe=exe, exe_sha256=sha(exe), set=kv, map=mp, exit=rc, stopped=stopped, master_sha256=h, input_unchanged=same,
                lowest_available_gb=low, peak_working_set_gb=ws, peak_private_gb=priv)
    note('%s %s exe %s %s exit %d master %s input-unchanged %s lowest-gb %s working-set-gb %s private-gb %s %s' % (
        tag, subject, info['exe_sha256'][:12], kv, rc, h, same, low, ws, priv, stopped))
    for x in ('result.depth.json', 'result.depth.tif'):
        if (work / x).exists():
            shutil.copyfile(work / x, out / x)
    if not mp:
        for m in (work / 'cache').rglob('*.warpmap.txt'):
            shutil.copyfile(m, out / m.name)
    shutil.rmtree(work, ignore_errors=True)
    if h and same:
        (out / 'run.json').write_text(json.dumps(info, indent=1))
    return bool(h and same)


def main(batch):
    for line in open(batch, encoding='utf-8'):
        a = line.split('#', 1)[0].split()
        if not a or (a[0] == 'stack' and (G / 'out' / a[1] / 'run.json').exists()):
            continue
        t = acquire(a[1], 27.0 if a[0] == 'stack' else float(a[2]))
        try:
            if a[0] == 'stack':
                ok = stack(a[1], a[2], dict(x.split('=', 1) for x in a[3:]))
            else:
                r = watched(a[3:], clean_env(), S / 'log' / (a[1] + '.log'))
                note('%s run exit %d %s lowest-gb %s working-set-gb %s private-gb %s' % (a[1], r[0], r[1], *r[2:]))
                ok = True
        finally:
            release(t)
        if not ok:
            note('batch ended at %s' % a[1])
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
