"""qf-step34: the owner's Web and HDR exports of one arm's master, made the way the desktop makes them, through a
headless scratch desktop of candidate 22's package (never the installed Strehl), driven only by its control
interface (scripts/strehl-control.py). Adapted from qf-restack's `ggs-2026-12-20/scripts/p-render.py`.

    python -I export-drive.py <work dir> <catalogue dir> <run dir> <log name>

- LOCALAPPDATA and XDG_STATE_HOME = <work>/local (scratch); dead-end capture settings (127.0.0.1:9, a zero key,
  no rig can be reached); the catalogue is cat-build.py's (one run per arm, presets beside it with no
  destination); `launch --open-run <run dir>`.
- Develop: the open photograph's recipe with the GlitterWeevil preset's `adjustments` as its `global`, through
  `set_develop`, as Apply preset does for its controls (the fields changed are logged). The preset's Adaptive
  part is not applied: it needs the desktop's own analysis, which no control operation reaches.
- The whole desktop session runs under a queue ticket and gpu.lock, started with 12 GB available, idle_s >= 300
  and wow = 0. Export: refused unless the snapshot's export destination lies inside this lane's scratch; then
  `export_ticked_presets` (Web and HDR ticked in the copy); the watch ends under 10 GB available and the desktop
  is shut. Then `shutdown`; the desktop this
  script started is stopped by its pid only if it does not exit.
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time

import psutil

PKG = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22b\package')
EXE = PKG / 'Strehl.exe'
CTL = r'C:\strehl-scratch\impl\wt\qf-step34\scripts\strehl-control.py'
SCRATCH = pathlib.Path(r'C:\strehl-scratch\impl\qf-step34')
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
STOP_GB = 10.0

work, catdir, run = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
tag = sys.argv[4]
local = work / 'local'
session = work / ('session-%d' % int(time.time())) / 'ready.json'  # a fresh publication path for every launch
log_path = work / ('%s.log' % tag)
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
    log('call %s -> exit %d %s %s' % (json.dumps(command)[:300], rc, o.strip()[:300], e.strip()[:200]))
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
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def acquire():
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-qf-step34.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-step34 export %s\n' % tag)
    n = 0
    while True:
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists():
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        if n % 30 == 0:
            log('waiting for the queue: oldest %s lock %s' % (names[0] if names else None, LOCK.exists()))
        n += 1
        time.sleep(20)
    (LOCK / 'owner.txt').write_text('qf-step34 export %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    while True:
        i, w = idle()
        if i >= 300 and w == 0 and free_gb() >= 12 and not QUIET.exists():
            return ticket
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
    for p in tree()[::-1]:
        try:
            p.kill()
        except psutil.Error:
            pass
    log('desktop %s did not exit; stopped by its pid' % pid)


def inside(p, parent):
    a = os.path.normcase(os.path.realpath(str(p).replace('\\\\?\\', '')))
    b = os.path.normcase(os.path.realpath(str(parent)))
    return a == b or a.startswith(b.rstrip('\\/') + os.sep)


def main():
    for x in (work, catdir, run):
        if not inside(x, SCRATCH):
            raise SystemExit('REFUSED: %s outside the lane scratch' % x)
    for dd in (local, session.parent, work / 'out'):
        dd.mkdir(parents=True, exist_ok=True)
    (work / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
        'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')
    preset = next(p for p in json.loads((catdir / 'develop-presets.json').read_text(encoding='utf-8'))['presets']
                  if p['name'] == 'GlitterWeevil')
    master_before = (run / 'master.tiff').stat().st_mtime_ns, sha(run / 'master.tiff')
    before = set(p.name for p in run.iterdir())
    ticket = acquire()  # the whole desktop session runs under the lock (it holds a full-size photograph)
    rc, o, e = ctl('launch', '--open-run', str(run), '--grant', str(run.parent), '--output-dir', str(work / 'out'),
                   '--catalog', str(catdir / 'c.projects.json'), '--capture-settings', str(work / 'capture.json'),
                   timeout=180)
    log('launch exit %d %s %s' % (rc, o.strip()[:300], e.strip()[:300]))
    if rc != 0:
        release(ticket)
        return 2
    try:
        for _ in range(150):
            time.sleep(2)
            rev, s = snap()
            if s.get('photo_ready'):
                break
        log('open: ready %s photo %s' % (s.get('photo_ready'), json.dumps(s.get('photo'))[:300]))
        if not s.get('photo_ready'):
            return 2
        recipe = dict(s['development'])
        new = dict(recipe)
        # A preset's `adjustments` are the recipe's `global` (develop-presets.rs `apply_controls`). Its Adaptive part
        # needs the desktop's own analysis of the photograph (app-presets.rs `apply_saved_look`), which no control
        # operation reaches; it is left out, the same for every arm.
        new['global'] = preset['settings']['adjustments']
        changed = sorted(k for k in set(recipe) | set(new) if recipe.get(k) != new.get(k))
        log('recipe keys %s; preset keys %s; changed %s' % (sorted(recipe), sorted(preset['settings']), changed))
        if call({'operation': 'set_develop', 'recipe': new}) != 0:
            return 2
        time.sleep(3)
        rev, s = snap()
        got = s['development']
        log('after set_develop: adjustments %s adaptive %s backdrop %s' % (
            json.dumps(got.get('adjustments')), json.dumps(got.get('adaptive')), json.dumps(got.get('backdrop'))[:300]))
        (work / ('%s-recipe.json' % tag)).write_text(json.dumps(got, indent=1), encoding='utf-8')
        ec = s['export_capabilities']
        dest = ec.get('destination')
        st = ec['station']
        log('export: ticked %s destination %s' % ([t['name'] for t in st['ticked']], dest))
        if not dest or not inside(dest, SCRATCH):
            log('REFUSED: the export destination is not in scratch')
            return 2
        lowest, why = 1e9, ''
        if call({'operation': 'export_ticked_presets'}) != 0:
            return 2
        time.sleep(5)
        while True:
            fg = free_gb()
            lowest = min(lowest, fg)
            if fg < STOP_GB:
                why = 'available %.1f GB' % fg
                break
            rev, s = snap()
            if not s['export_capabilities']['station']['running']:
                break
            time.sleep(2)
        rev, s = snap()
        st = s['export_capabilities']['station']
        log('export done: stopped %r lowest %.1f GB result %s error %s' % (why, lowest, st.get('result'), st.get('error')))
    finally:
        shut()
        release(ticket)
    newf = sorted(set(p.name for p in run.iterdir()) - before)
    for f in newf:
        p = run / f
        log('new file %s %d bytes sha256 %s' % (f, p.stat().st_size, sha(p) if p.is_file() else '-'))
    same = master_before == ((run / 'master.tiff').stat().st_mtime_ns, sha(run / 'master.tiff'))
    log('master unchanged: %s' % same)
    return 0


if __name__ == '__main__':
    sys.exit(main())
