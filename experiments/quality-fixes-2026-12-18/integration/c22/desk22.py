"""Candidate 22: a render started from the desktop itself (the proof that was missing for candidate 21).

    python -I desk22.py <work dir> [<expected master sha256 prefix>]

A headless scratch desktop from candidate 22's package (`c22b\\package\\Strehl.exe`; never the installed one), driven
only through scripts/strehl-control.py: LOCALAPPDATA = <work>\\local (the desktop's engine cache is always under
LOCALAPPDATA\\strehl\\warpmaps), a scratch catalog, output folder and dead-end capture settings in <work>; no STREHL_*
inherited (the desktop removes them before a render anyway). The 12-05 green-gold scarab is imported with
`launch --source` and stacked with `start_stack`, at the stack's own settings (the desktop's defaults). Its alignment
is pinned the way the integrator's CLI identities pin it: qf-restack's solved map for this capture is copied into
the scratch warp-map cache under its own name, so the render loads it as a cached sidecar (the log is checked).

Under the render lock (ticket, gpu.lock with an owner line); the caller (night22.py) has checked the flag, the owner
away and 27 GB. A watchdog here stops the render (cancel_stack, then the processes by pid) under DESK_LINE_GB
available (default 10; the root's line for this unit). The desktop is shut down through the control interface and
then checked gone (stopped by its pid if not). Writes <work>\\result.json: the new run folder, the master's SHA-256,
its log lines about the pinned hue and the warp map, the lowest available memory and the tree's peak private bytes.
Exit 0 when a master was written; 4 when it was stopped; 2 on a setup fault.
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

PKG = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22b\package')
EXE = PKG / 'Strehl.exe'
CTL = r'C:\strehl-scratch\impl\wt\integration\scripts\strehl-control.py'
CAPTURE = r'D:\StrehlCaptures\stack-1796516720085-650'
MAP = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack\work\ggs\stack-1796516720085-650-2983e982cdb80a04.warpmap.txt')
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE = LOCKS / 'gpu.lock', LOCKS / 'queue'
LINE_GB = float(os.environ.get('DESK_LINE_GB', '10'))

work = pathlib.Path(sys.argv[1])
want = sys.argv[2] if len(sys.argv) > 2 else ''
local, out, cat = work / 'local', work / 'out', work / 'cat'
log_path = work / 'desk22.log'


def log(line):
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(line, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


def listing(d):
    d = pathlib.Path(d)
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.rglob('*'))]


env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env['LOCALAPPDATA'] = str(local)
env['XDG_STATE_HOME'] = str(local)
session = work / 'session' / 'ready.json'


def ctl(*args, timeout=120):
    r = subprocess.run([sys.executable, '-I', CTL, '--exe', str(EXE), '--session-file', str(session),
                        '--timeout', str(min(timeout, 300)), *args], capture_output=True, text=True, env=env,
                       timeout=timeout + 120)
    return r.returncode, r.stdout, r.stderr


def snap():
    rc, o, e = ctl('snapshot')
    if rc != 0:
        raise RuntimeError('snapshot exit %d %s %s' % (rc, o[-300:], e[-300:]))
    d = json.loads(o)['data']
    return d['revision'], d['result']


def call(command):
    rev, _ = snap()
    req = work / ('request-%d.json' % int(time.time() * 1000))
    req.write_text(json.dumps({'expected_revision': rev, 'command': command}), encoding='utf-8')
    rc, o, e = ctl('call', '--request', str(req))
    log('call %s -> exit %d %s %s' % (json.dumps(command), rc, o.strip()[:300], e.strip()[:200]))
    return rc


def busy(s):
    b = s.get('busy') or {}
    acts = (s.get('activities') or {}).get('current') or []
    return any(bool(v) for v in b.values()) or bool(acts)


def desktop_pid():
    try:
        return json.loads(session.read_text(encoding='utf-8'))['pid']
    except (OSError, ValueError, KeyError):
        return None


def tree():
    pid = desktop_pid()
    if not pid:
        return []
    try:
        p = psutil.Process(pid)
        return [p] + p.children(recursive=True)
    except psutil.Error:
        return []


def take_lock():
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-integration-c22.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('integration c22 desk-restack\n')
    while True:
        try:
            LOCK.mkdir()
            (LOCK / 'owner.txt').write_text('integration c22 desk-restack %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
            return ticket
        except FileExistsError:
            time.sleep(10)


def release(ticket):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError as e:
        log('lock not removed: %s' % e)
    ticket.unlink(missing_ok=True)


def shut():
    pid = desktop_pid()
    rc, o, e = ctl('shutdown', timeout=60)
    log('shutdown exit %d %s %s' % (rc, o.strip()[:200], e.strip()[:200]))
    for _ in range(90):
        if not pid or not psutil.pid_exists(pid):
            log('desktop %s gone' % pid)
            return
        time.sleep(1)
    for p in tree()[::-1]:
        try:
            p.kill()
        except psutil.Error:
            pass
    log('desktop %s did not exit; stopped by its pid' % pid)


def main():
    if work.exists() and any(work.iterdir()):
        print('work folder not empty: %s' % work)
        return 2
    for d in (local / 'strehl' / 'warpmaps', out, cat, session.parent):
        d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(MAP, local / 'strehl' / 'warpmaps' / MAP.name)
    (work / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
        'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')
    before = listing(CAPTURE)
    result = dict(exe=str(EXE), exe_sha256=sha(EXE), capture=CAPTURE, map=str(MAP), map_sha256=sha(MAP),
                  line_gb=LINE_GB, expected=want)
    ticket = take_lock()
    lowest, peak, stopped = 1e9, 0, ''
    try:
        rc, o, e = ctl('launch', '--source', CAPTURE, '--grant', CAPTURE, '--output-dir', str(out), '--catalog',
                       str(cat / 'c.projects.json'), '--capture-settings', str(work / 'capture.json'), timeout=180)
        log('launch exit %d %s %s' % (rc, o.strip()[:300], e.strip()[:200]))
        if rc != 0:
            return 2
        t0 = time.time()
        while time.time() - t0 < 300:
            rev, s = snap()
            if s.get('source_count') and not busy(s):
                break
            time.sleep(2)
        log('imported: source_count %s settings %s' % (s.get('source_count'), json.dumps(s.get('settings'))[:600]))
        time.sleep(3)
        if call({'operation': 'start_stack'}) != 0:
            return 2
        t0 = time.time()
        while True:
            fg = psutil.virtual_memory().available / 2 ** 30
            lowest = min(lowest, fg)
            try:
                peak = max(peak, sum(getattr(p.memory_info(), 'private', 0) for p in tree()))
            except psutil.Error:
                pass
            if fg < LINE_GB:
                stopped = 'available %.1f GB under the %.0f GB line' % (fg, LINE_GB)
                log('STOPPING: ' + stopped)
                call({'operation': 'cancel_stack'})
                time.sleep(10)
                for p in tree()[1:][::-1]:
                    try:
                        p.kill()
                    except psutil.Error:
                        pass
                break
            if time.time() - t0 > 15:
                try:
                    rev, s = snap()
                    if not busy(s):
                        break
                except Exception as ex:  # a slow reply while the engine works
                    log('snapshot failed: %s' % ex)
            time.sleep(1)
        result['wall_s'] = round(time.time() - t0, 1)
        rev, s = snap()
        (work / 'snapshot-after.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
        result['history'] = (s.get('activities') or {}).get('history', [])[:1]
        result['checks'] = (s.get('diagnostics') or {}).get('checks')
        shut()
    finally:
        release(ticket)
    masters = sorted(out.rglob('master.tiff'))
    result.update(stopped=stopped, lowest_available_gb=round(lowest, 1), peak_private_gb=round(peak / 2 ** 30, 2),
                  input_unchanged=before == listing(CAPTURE), masters=[str(m) for m in masters])
    if masters and not stopped:
        m = masters[-1]
        result['master_sha256'] = sha(m)
        run = m.parent
        lines = []
        for f in sorted(run.glob('*.log')):
            for line in open(f, encoding='utf-8', errors='replace'):
                low = line.lower()
                if 'pinned' in low or 'lift path' in low or 'warpmap' in low or 'warp map' in low or 'sidecar' in low:
                    lines.append('%s: %s' % (f.name, line.strip()[:300]))
        result['log_lines'] = lines[:40]
        result['run'] = str(run)
        result['equal'] = bool(want) and result['master_sha256'].startswith(want)
    (work / 'result.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    log('result: master %s equal %s stopped %r lowest %.1f GB peak private %.1f GB' % (
        result.get('master_sha256'), result.get('equal'), stopped, lowest, peak / 2 ** 30))
    return 0 if result.get('master_sha256') else 4


if __name__ == '__main__':
    sys.exit(main())
