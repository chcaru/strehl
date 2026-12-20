"""qf-veilseam, step 2 (rule 57): export today's master and the cured masters through the product's own develop and
export, candidate 22's package (never the installed programs).

    python -I desk.py <desk dir> <run name> [<run name> ...]      run names: today, cured-plain, cured

<desk dir> holds runs\\<name>\\master.tiff (make_masters.py), cat\\ (build_catalog.py: the scratch catalogue with
the owner's develop and export presets beside it), and gets local\\ (scratch LOCALAPPDATA), out\\, session\\,
capture.json (a dead-end Capture settings file, no rig), desk.log and <name>-result.json.

Per run, in turn under the render lock (a ticket in the queue; the lock taken when it is free and no older live
ticket waits; quiet flag absent; owner not at the PC: idle_s >= 300 and wow = 0; 27 GB available to start; the desktop
stopped by its own pid if available memory falls under 10 GB):
  1. if missing, result.tiff by `strehl-cli develop master.tiff --out result.tiff` (the default recipe; the
     desktop's preview of the run) and render.log (a copy of today's stack.log)
  2. a headless desktop, `launch --open-run` the run, wait for the photograph
  3. today only: the owner's "GlitterWeevil" develop preset as the interface allows it: `set_adjustments` with its
     adjustments, then `adaptive_develop` strength 1.0, intent balance (the interface measures the adaptive look
     on the photograph; it does not take stored parameters). The resulting recipe is saved (today-recipe.json).
     cured runs: today's edits file is copied into the run folder before launch; after opening, the snapshot's
     recipe must equal today's, field by field, or the run stops (no export with a different recipe)
  4. the export destination must lie under <desk dir>; then `export-ticked` (the owner's ticked presets, Web and
     HDR) and wait until the batch is done; the new files are listed with size and SHA-256
  5. shutdown through the interface; the lock and ticket released
The capture folder listing (names, sizes, times) is compared before and after.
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
EXE, CLI = PKG / 'Strehl.exe', PKG / 'strehl-cli.exe'
CTL = r'C:\strehl-scratch\impl\wt\qf-veilseam\scripts\strehl-control.py'
CAPTURE = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392')
TODAY_LOG = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-depthwin\work\Coff\stack.log')
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
LANE = 'qf-veilseam'
STOP_GB, START_GB = 10.0, 27.0
STALE_S = 3 * 3600
GW = {'exposure': 0.0, 'contrast': 20.0, 'highlights': 30.0, 'shadows': 0.0, 'whites': 0.0, 'blacks': 0.0,
      'vibrance': 50.0, 'saturation': 10.0, 'temperature': 0.0, 'tint': 0.0}

desk = pathlib.Path(sys.argv[1])
names = sys.argv[2:]
runs, cat, local, out = desk / 'runs', desk / 'cat', desk / 'local', desk / 'out'
session = desk / 'session' / 'ready.json'
log_path = desk / 'desk.log'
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
    req = desk / 'requests' / ('request-%d.json' % int(time.time() * 1000))
    req.parent.mkdir(exist_ok=True)
    req.write_text(json.dumps({'expected_revision': rev, 'command': command}), encoding='utf-8')
    rc, o, e = ctl('call', '--request', str(req))
    log('call %s -> exit %d %s %s' % (json.dumps(command)[:200], rc, o.strip()[:300], e.strip()[:200]))
    return rc


def busy(s):
    b = s.get('busy') or {}
    acts = (s.get('activities') or {}).get('current') or []
    return any(bool(v) for v in b.values()) or bool(acts) or bool((s.get('adaptive') or {}).get('analyzing'))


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


def take_turn(what):
    QUEUE.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime('%Y%m%dT%H%M%S', time.gmtime()) + '%06dZ' % (int(time.time() * 1e6) % 1000000)
    ticket = QUEUE / ('%s-%s.txt' % (stamp, LANE))
    ticket.write_text('%s %s\n' % (LANE, what), encoding='utf-8')
    log('ticket %s' % ticket.name)
    said = ''
    while True:
        older = [t for t in QUEUE.iterdir() if t.name < ticket.name
                 and time.time() - t.stat().st_mtime < STALE_S]
        i, w = idle()
        fg = free_gb()
        why = []
        if LOCK.exists():
            why.append('lock held')
        if older:
            why.append('older tickets %s' % [t.name for t in older])
        if QUIET.exists():
            why.append('quiet flag')
        if i < 300 or w:
            why.append('owner at the PC (idle_s %d wow %d)' % (i, w))
        if fg < START_GB:
            why.append('available %.1f GB' % fg)
        if not why:
            try:
                LOCK.mkdir()
            except FileExistsError:
                continue
            (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, what, time.strftime('%Y-%m-%d %H:%M:%S')))
            log('lock taken for %s (idle_s %d wow %d available %.1f GB)' % (what, i, w, fg))
            return ticket
        s = '; '.join(why)
        if s != said:
            log('waiting: ' + s)
            said = s
        time.sleep(20)


def release(ticket):
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError as e:
        log('lock not removed: %s' % e)
    ticket.unlink(missing_ok=True)
    log('lock and ticket released')


def shut():
    pid = desktop_pid()
    rc, o, e = ctl('shutdown', timeout=60)
    log('shutdown exit %d %s %s' % (rc, o.strip()[:200], e.strip()[:200]))
    for _ in range(90):
        if not pid or not psutil.pid_exists(pid):
            log('desktop %s gone' % pid)
            return
        time.sleep(1)
    for p in tree()[::-1]:  # the desktop this script started, by its pid
        try:
            p.kill()
        except psutil.Error:
            pass
    log('desktop %s did not exit; stopped by its pid' % pid)


def watch(t_max, what, done):
    """Poll until done(snapshot) or t_max seconds; stop under STOP_GB. Returns (snapshot, lowest GB, stopped)."""
    lowest, t0, s = 1e9, time.time(), None
    while time.time() - t0 < t_max:
        fg = free_gb()
        lowest = min(lowest, fg)
        if fg < STOP_GB:
            log('STOPPING %s: available %.1f GB' % (what, fg))
            for p in tree()[::-1]:
                try:
                    p.kill()
                except psutil.Error:
                    pass
            return s, lowest, True
        try:
            _, s = snap()
            if done(s):
                return s, lowest, False
        except Exception as ex:  # a slow reply while it works
            log('snapshot failed: %s' % ex)
        time.sleep(2)
    log('%s: not done in %d s' % (what, t_max))
    return s, lowest, True


def files_under(d):
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in pathlib.Path(d).rglob('*.avif')}


def one(name):
    global session
    session = desk / 'session' / ('%s-%d.json' % (name, int(time.time())))  # a fresh publication per launch
    folder = runs / name
    res = {'run': name, 'master_sha256': sha(folder / 'master.tiff'), 'exe': str(EXE), 'exe_sha256': sha(EXE)}
    if name != 'today':
        src = runs / 'today' / 'result.strehl-edits.json'
        if not src.exists():
            log('today has no saved edits file; %s not exported' % name)
            return 2
        shutil.copyfile(src, folder / 'result.strehl-edits.json')
        res['edits_copied_from_today_sha256'] = sha(folder / 'result.strehl-edits.json')
    ticket = take_turn('export %s' % name)
    try:
        if not (folder / 'result.tiff').exists():
            r = subprocess.run([str(CLI), 'develop', str(folder / 'master.tiff'), '--out', str(folder / 'result.tiff')],
                               capture_output=True, text=True, env=env)
            log('cli develop result.tiff exit %d %s %s' % (r.returncode, r.stdout.strip()[-300:], r.stderr.strip()[-300:]))
            if r.returncode != 0:
                return 2
        if not (folder / 'render.log').exists():
            shutil.copyfile(TODAY_LOG, folder / 'render.log')
        before_av = files_under(desk)
        rc, o, e = ctl('launch', '--open-run', str(folder), '--grant', str(runs), '--output-dir', str(out),
                       '--catalog', str(cat / 'projects.json'), '--capture-settings', str(desk / 'capture.json'),
                       timeout=180)
        log('launch exit %d %s %s' % (rc, o.strip()[:300], e.strip()[:200]))
        if rc != 0:
            return 2
        s, low, stop = watch(300, 'open', lambda s: bool(s.get('photo_ready')))
        if stop or not s:
            # Why it did not open (stage C, 2026-12-20: v6's first open never reported photo_ready).
            snap_keys = {k: (v if isinstance(v, (str, int, float, bool)) or v is None else type(v).__name__)
                         for k, v in (s or {}).items()}
            log('open not ready; last snapshot: %s' % json.dumps(snap_keys)[:1500])
            shut()
            return 2
        res['photo'] = s.get('photo')
        if name == 'today' and not (desk / 'today-recipe.json').exists():
            call({'operation': 'set_adjustments', 'adjustments': GW})
            time.sleep(3)
            call({'operation': 'adaptive_develop', 'strength': 1.0, 'intent': 'balance'})
            time.sleep(3)
            s, low2, stop = watch(600, 'adaptive', lambda s: not busy(s) and bool((s.get('adaptive') or {}).get('spatial')))
            if stop:
                shut()
                return 2
            time.sleep(8)  # let the edit save settle
            _, s = snap()
            (desk / 'today-recipe.json').write_text(json.dumps(s.get('development'), indent=1), encoding='utf-8')
            res['adaptive'] = {k: v for k, v in (s.get('adaptive') or {}).items() if k != 'analysis'}
        else:
            today_recipe = json.loads((desk / 'today-recipe.json').read_text(encoding='utf-8'))
            same = s.get('development') == today_recipe
            res['recipe_equal_to_today'] = same
            if not same:
                a, b = s.get('development') or {}, today_recipe
                res['recipe_diff_keys'] = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
                log('recipe differs from today in %s: not exported' % res['recipe_diff_keys'])
                shut()
                return 2
        caps = s.get('export_capabilities') or {}
        dest = str(caps.get('destination') or '')
        res['destination'] = dest
        res['ticked'] = (caps.get('station') or {}).get('ticked')
        if str(desk).lower() not in dest.lower():
            log('destination %r is not under the desk folder: not exported' % dest)
            shut()
            return 2
        rc, o, e = ctl('export-ticked', timeout=120)
        log('export-ticked exit %d %s %s' % (rc, o.strip()[:400], e.strip()[:200]))
        if rc != 0:
            shut()
            return 2
        # A queued batch is not running yet: wait for both new files to exist and the desktop to be idle again
        # (the first run of 05:18 shut the desktop down 6 s after the queue reply, before the batch had started).
        t_ex = time.time()

        def done(s):
            new = [p for p in files_under(desk) if p not in before_av]
            return (time.time() - t_ex > 20 and not busy(s) and len(new) >= 2
                    and all(os.path.getsize(p) > 0 for p in new))
        s, low3, stop = watch(2400, 'export', done)
        time.sleep(5)
        res['last_export'] = (s or {}).get('export')
        res['lowest_available_gb'] = round(min(low, low3), 1)
        new = {p: v for p, v in files_under(desk).items() if p not in before_av}
        res['exports'] = [{'path': p, 'bytes': v[0], 'sha256': sha(p)} for p, v in sorted(new.items())]
        log('exports %s' % [(x['path'], x['bytes']) for x in res['exports']])
        shut()
    finally:
        release(ticket)
        (desk / ('%s-result.json' % name)).write_text(json.dumps(res, indent=1), encoding='utf-8')
    return 0


def main():
    for d in (local, out, session.parent):
        d.mkdir(parents=True, exist_ok=True)
    if not (desk / 'capture.json').exists():
        (desk / 'capture.json').write_text(json.dumps({
            'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
            'receiver_config': str(desk / 'receiver.json')}), encoding='utf-8')
    cap_before = listing(CAPTURE)
    rc = 0
    for n in names:
        r = one(n)
        log('%s finished with %d' % (n, r))
        rc = rc or r
        if r:
            break
    log('capture listing unchanged: %s' % (cap_before == listing(CAPTURE)))
    return rc


if __name__ == '__main__':
    sys.exit(main())
