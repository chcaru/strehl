"""qf-clidevelop: the desktop's reference exports of one published picture (the green-gold scarab).

    python -I dref.py <work dir> <artist-copyright json> [<presets json>]

A headless scratch desktop from candidate 22's package (c22b\\package\\Strehl.exe; never the installed one),
driven only through the control interface. Everything is scratch: LOCALAPPDATA = <work>\\local, dead-end capture
settings (no rig, no host, no thermostat), a scratch catalogue holding only the scarab's current run (its folder
copied in from the library, read only), the owner's export presets copied with every destination moved into
<work>\\exports, and a scratch studio.json holding the artist and copyright lines read from the published file's
Exif (not from the owner's preferences). Steps: `select_stack 78` (the photograph opens; Develop seeds the ground
key), snapshot of the development, `export_ticked_presets`, wait, `shutdown`.

Under one queue ticket and the render lock, after an idle probe with wow=0. Writes result.json.
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import psutil

PKG = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22b\package')
EXE = PKG / 'Strehl.exe'
CTL = r'C:\strehl-scratch\impl\wt\qf-clidevelop\scripts\strehl-control.py'
RUN = pathlib.Path(os.environ['USERPROFILE']) / 'Pictures' / 'Strehl' / 'strehl-1797767951276-29528-0'
SETTINGS = pathlib.Path(r'C:\strehl-scratch\impl\qf-clidevelop\settings-copy')
MINCAT = r'C:\strehl-scratch\impl\wt\qf-clidevelop\experiments\quality-fixes-2026-12-18\qf-restack\scripts\mincatalog.py'
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
LANE = 'qf-clidevelop'
STACK = 78
MIN_GB = 27.0
STOP_GB = 10.0

work = pathlib.Path(sys.argv[1])
words = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8'))
presets_src = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else SETTINGS / 'export-presets.json'
local, exports, cat, copies = work / 'local', work / 'exports', work / 'cat', work / 'copies'
session = work / 'session' / 'ready.json'
log_path = work / 'dref.log'
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env['LOCALAPPDATA'] = str(local)
env['XDG_STATE_HOME'] = str(local)


def log(line):
    with open(log_path, 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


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
    log('call %s -> exit %d %s %s' % (json.dumps(command), rc, o.strip()[:400], e.strip()[:200]))
    return rc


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


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1), r.stdout.strip()


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def take_lock(what):
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-%s.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE))
    ticket.write_text('%s %s\n' % (LANE, what))
    while True:
        if QUIET.exists():
            log('quiet flag up; waiting')
            time.sleep(30)
            continue
        ahead = sorted(p.name for p in QUEUE.glob('*.txt') if p.name < ticket.name)
        if ahead:
            time.sleep(30)
            continue
        try:
            LOCK.mkdir()
            (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, what, time.strftime('%Y-%m-%d %H:%M:%S')))
            return ticket
        except FileExistsError:
            time.sleep(30)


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
    for p in tree()[::-1]:  # only the scratch desktop this script started, by its pid
        try:
            p.kill()
        except psutil.Error:
            pass
    log('desktop %s did not exit; stopped by its pid' % pid)


def prepare():
    for d in (local, exports, cat, copies, session.parent):
        d.mkdir(parents=True, exist_ok=True)
    dst = copies / RUN.name
    dst.mkdir()
    for p in sorted(RUN.iterdir()):
        if p.is_file():
            shutil.copy2(p, dst / p.name)
    same = {p.name: sha(p) == sha(dst / p.name) for p in RUN.iterdir() if p.is_file()}
    log('run folder copied, every file equal by SHA-256: %s' % all(same.values()))
    if not all(same.values()):
        raise SystemExit('copy not equal: %s' % same)
    r = subprocess.run([sys.executable, '-I', MINCAT, str(SETTINGS / 'projects.json'), str(copies),
                        str(cat / 'c.projects.json'), RUN.name], capture_output=True, text=True)
    log('mincatalog exit %d %s %s' % (r.returncode, r.stdout.strip()[:400], r.stderr.strip()[:300]))
    if r.returncode != 0:
        raise SystemExit(2)
    presets = json.loads(presets_src.read_text(encoding='utf-8'))
    presets['destinations'] = {k: str(exports) for k in presets.get('destinations', {})}
    presets['names'] = {}
    (cat / 'export-presets.json').write_text(json.dumps(presets, indent=2), encoding='utf-8')
    (cat / 'studio.json').write_text(json.dumps({'artist': words['artist'], 'copyright': words['copyright']}),
                                     encoding='utf-8')
    (work / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
        'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')
    return all(same.values())


def wait_quiet(limit_s, want):
    t0, lowest = time.time(), 1e9
    while time.time() - t0 < limit_s:
        fg = free_gb()
        lowest = min(lowest, fg)
        if fg < STOP_GB:
            return None, lowest, 'available %.1f GB under the line' % fg
        try:
            _, s = snap()
            if want(s):
                return s, lowest, ''
        except Exception as ex:  # a slow reply while the engine works
            log('snapshot failed: %s' % ex)
        time.sleep(2)
    return None, lowest, 'timed out after %d s' % limit_s


def main():
    if work.exists() and any(work.iterdir()):
        print('work folder not empty: %s' % work)
        return 2
    work.mkdir(parents=True, exist_ok=True)
    copied = prepare()
    run_before = listing(RUN)
    result = dict(exe=str(EXE), exe_sha256=sha(EXE), run=str(RUN), copied_equal=copied, presets=str(presets_src))
    ticket = take_lock('desktop reference exports')
    try:
        i, w, line = idle()
        fg = free_gb()
        log('start: %s available %.1f GB' % (line, fg))
        result['probe_start'] = line
        if w or i < 300 or fg < MIN_GB:
            log('not started: wow, idle under 300 s or memory under %.0f GB' % MIN_GB)
            return 3
        rc, o, e = ctl('launch', '--grant', str(copies), '--grant', str(exports), '--output-dir', str(work / 'out'),
                       '--catalog', str(cat / 'c.projects.json'), '--capture-settings', str(work / 'capture.json'),
                       timeout=180)
        log('launch exit %d %s %s' % (rc, o.strip()[:300], e.strip()[:200]))
        if rc != 0:
            return 2
        try:
            call({'operation': 'select_stack', 'id': STACK})
            s, low, why = wait_quiet(300, lambda s: s.get('photo_ready') and s.get('active_stack') == STACK)
            if s is None:
                log('not opened: %s' % why)
                return 2
            (work / 'snapshot-open.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
            result['development'] = s.get('development')
            result['relief'] = s.get('relief')
            result['station'] = (s.get('export_capabilities') or {}).get('station')
            log('open: backdrop %s' % json.dumps((s.get('development') or {}).get('backdrop')))
            t0 = time.time()
            if call({'operation': 'export_ticked_presets'}) != 0:
                return 2
            time.sleep(5)
            s, low, why = wait_quiet(
                420, lambda s: not ((s.get('export_capabilities') or {}).get('station') or {}).get('running'))
            result['export_wall_s'] = round(time.time() - t0, 1)
            result['lowest_available_gb'] = round(low, 1)
            if s is None:
                log('export not finished: %s' % why)
                result['stopped'] = why
            else:
                st = (s.get('export_capabilities') or {}).get('station') or {}
                result['station_after'] = {k: st.get(k) for k in ('result', 'error')}
                log('export: %s' % json.dumps(result['station_after'])[:400])
        finally:
            shut()
    finally:
        release(ticket)
        i, w, line = idle()
        result['probe_end'] = line
    result['library_run_unchanged'] = run_before == listing(RUN)
    result['files'] = {p.name: {'bytes': p.stat().st_size, 'sha256': sha(p)} for p in sorted(exports.iterdir())}
    (work / 'result.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    log('result: %s' % json.dumps(result['files']))
    return 0 if result['files'] else 4


if __name__ == '__main__':
    sys.exit(main())
