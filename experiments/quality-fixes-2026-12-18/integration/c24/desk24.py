"""Candidate 24: Q53 (command-line Web and HDR exports equal to a scratch candidate-24 desktop's) and the rule 56
round trip of the run record (Q60's optional fields) between candidate 23 and candidate 24.

    python -I desk24.py q53 <work dir>
    python -I desk24.py r56 <work dir>      (after q53, on the same work dir: it reuses the copied run)

Adapted from the qf-clidevelop lane's dref.py and the qf-smallfixes review's desk.py. Everything is scratch:
LOCALAPPDATA = <work>\\local, dead-end capture settings (controller 127.0.0.1:9; no rig, host or thermostat), a
scratch catalogue holding only the green-gold scarab's current run (its folder copied in from the library, read
only; every file compared by SHA-256), the export presets of the owner's settings copy with every destination moved
to <work>\\exports, and a scratch studio.json with the artist and copyright lines. Never the installed Strehl; never
Computer Use; no STREHL_* inherited. Each phase holds one queue ticket and the lock (run24.acquire: idle 300 s or more,
wow 0, 27 GB available, no build of this lane running).

q53: a headless candidate-24 desktop opens the photograph (select_stack 78) and exports the ticked presets; then
candidate 24's strehl-cli develops the same master and edits with --preset Web and --preset HDR, the desktop file's
ModifyDate, and --seed-ground-key, and the files are compared byte for byte.

r56: three desktop sessions with a window (the Export station builds its view only when drawn), each started with
--route export on the copied run, driven through strehl-control.py (snapshot, shutdown):
  1. candidate 24 on a fresh catalogue copy: writes depth-signatures.json with its record;
  2. candidate 23 on a copy of 1's catalogue and record file: reads it, keeps running, saves;
  3. candidate 24 on a copy of 2's catalogue and record file: reads candidate 23's record.
Each record file is summarised before and after (runs, computed time, record version, the Q60 fields).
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

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import run24 as R  # noqa: E402

NEW = pathlib.Path(r'C:\strehl-scratch\impl\qf-c24\package\c24')
OLD = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\package')
CTL = r'C:\strehl-scratch\impl\wt\qf-c24\scripts\strehl-control.py'
RUN = pathlib.Path(os.environ['USERPROFILE']) / 'Pictures' / 'Strehl' / 'strehl-1797767951276-29528-0'
SETTINGS = pathlib.Path(r'C:\strehl-scratch\impl\qf-clidevelop\settings-copy')
MINCAT = r'C:\strehl-scratch\impl\wt\qf-c24\experiments\quality-fixes-2026-12-18\qf-restack\scripts\mincatalog.py'
STACK = 78
WORDS = {'artist': 'Chris Caruso', 'copyright': '(c) 2026 Chris Caruso'}  # as the Q53 lane's acceptance

phase, work = sys.argv[1], pathlib.Path(sys.argv[2])
local, exports, copies = work / 'local', work / 'exports', work / 'copies'
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env['LOCALAPPDATA'] = str(local)
env['XDG_STATE_HOME'] = str(local)
LOG = work / ('desk-%s.log' % phase)


def log(line):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


def ctl(exe, session, *args, timeout=120):
    r = subprocess.run([sys.executable, '-I', CTL, '--exe', str(exe), '--session-file', str(session),
                        '--timeout', str(min(timeout, 300)), *args], capture_output=True, text=True, env=env,
                       timeout=timeout + 120)
    return r.returncode, r.stdout, r.stderr


def snap(exe, session):
    rc, o, e = ctl(exe, session, 'snapshot')
    if rc != 0:
        raise RuntimeError('snapshot exit %d %s %s' % (rc, o[-300:], e[-300:]))
    d = json.loads(o)['data']
    return d['revision'], d['result']


def call(exe, session, command):
    rev, _ = snap(exe, session)
    req = session.parent / ('request-%d.json' % int(time.time() * 1000))
    req.write_text(json.dumps({'expected_revision': rev, 'command': command}), encoding='utf-8')
    rc, o, e = ctl(exe, session, 'call', '--request', str(req))
    log('call %s -> exit %d %s %s' % (json.dumps(command), rc, o.strip()[:400], e.strip()[:200]))
    return rc


def pid_of(session):
    try:
        return json.loads(session.read_text(encoding='utf-8'))['pid']
    except (OSError, ValueError, KeyError):
        return None


def shut(exe, session):
    pid = pid_of(session)
    rc, o, e = ctl(exe, session, 'shutdown', timeout=60)
    log('shutdown exit %d %s %s' % (rc, o.strip()[:200], e.strip()[:200]))
    for _ in range(90):
        if not pid or not psutil.pid_exists(pid):
            log('desktop %s gone' % pid)
            return True
        time.sleep(1)
    try:  # only the scratch desktop this script started, by its pid
        p = psutil.Process(pid)
        for q in ([p] + p.children(recursive=True))[::-1]:
            q.kill()
    except psutil.Error:
        pass
    log('desktop %s did not exit; stopped by its pid' % pid)
    return False


def guard():
    fg = R.free_gb()
    if fg < R.KILL_UNDER:
        raise RuntimeError('available %.1f GB under the line' % fg)
    if R.QUIET.exists():
        raise RuntimeError('quiet.flag appeared')
    i, w, _ = R.idle()
    if (w or i < 300) and not R.IN_USE:      # no timing and no window here: allowed beside the owner's work (root's sheet)
        raise RuntimeError('wow started or the owner is using the machine (idle_s %d)' % i)


def wait_for(exe, session, want, limit_s, label):
    t0, last = time.time(), 0.0
    while time.time() - t0 < limit_s:
        if time.time() - last > 10:
            last = time.time()
            guard()
        try:
            _, s = snap(exe, session)
            if want(s):
                log('%s after %.0f s' % (label, time.time() - t0))
                return s
        except RuntimeError as ex:
            log('snapshot failed: %s' % ex)
        time.sleep(2)
    raise RuntimeError('%s: timed out after %d s' % (label, limit_s))


def prepare():
    for d in (local, exports, copies):
        d.mkdir(parents=True, exist_ok=True)
    dst = copies / RUN.name
    dst.mkdir()
    for p in sorted(RUN.iterdir()):
        if p.is_file():
            shutil.copy2(p, dst / p.name)
    same = all(R.sha(p) == R.sha(dst / p.name) for p in RUN.iterdir() if p.is_file())
    log('run folder copied, every file equal by SHA-256: %s' % same)
    if not same:
        raise SystemExit('copy not equal')
    presets = json.loads((SETTINGS / 'export-presets.json').read_text(encoding='utf-8'))
    presets['destinations'] = {k: str(exports) for k in presets.get('destinations', {})}
    presets['names'] = {}
    (work / 'export-presets.json').write_text(json.dumps(presets, indent=2), encoding='utf-8')
    (work / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
        'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')


def catalog_dir(name):
    """A scratch catalogue folder: the minimal catalogue, the presets and studio.json beside it."""
    d = work / name
    d.mkdir()
    r = subprocess.run([sys.executable, '-I', MINCAT, str(SETTINGS / 'projects.json'), str(copies),
                        str(d / 'c.projects.json'), RUN.name], capture_output=True, text=True)
    log('mincatalog %s exit %d %s %s' % (name, r.returncode, r.stdout.strip()[:300], r.stderr.strip()[:300]))
    if r.returncode != 0:
        raise SystemExit(2)
    shutil.copyfile(work / 'export-presets.json', d / 'export-presets.json')
    (d / 'studio.json').write_text(json.dumps(WORDS), encoding='utf-8')
    return d


def modify_date(path):
    m = re.search(rb'(\d{4}):(\d\d):(\d\d) (\d\d):(\d\d):(\d\d)', path.read_bytes()[:1 << 20])
    return None if not m else '%s-%s-%sT%s:%s:%s' % tuple(x.decode() for x in m.groups())


def phase_q53():
    if work.exists() and any(work.iterdir()):
        print('work folder not empty: %s' % work)
        return 2
    work.mkdir(parents=True, exist_ok=True)
    prepare()
    cat = catalog_dir('cat-q53')
    run_before = R.listing(RUN)
    exe = NEW / 'Strehl.exe'
    session = work / 'session-q53' / 'ready.json'
    session.parent.mkdir()
    result = {'desktop': str(exe), 'desktop_sha256': R.sha(exe), 'cli': str(NEW / 'strehl-cli.exe'),
              'cli_sha256': R.sha(NEW / 'strehl-cli.exe')}
    ticket = R.acquire('q53')
    try:
        rc, o, e = ctl(exe, session, 'launch', '--grant', str(copies), '--grant', str(exports), '--output-dir',
                       str(work / 'out'), '--catalog', str(cat / 'c.projects.json'), '--capture-settings',
                       str(work / 'capture.json'), timeout=180)
        log('launch exit %d %s %s' % (rc, o.strip()[:300], e.strip()[:200]))
        if rc != 0:
            return 2
        try:
            call(exe, session, {'operation': 'select_stack', 'id': STACK})
            s = wait_for(exe, session, lambda s: s.get('photo_ready') and s.get('active_stack') == STACK, 300,
                         'photograph open')
            result['backdrop'] = (s.get('development') or {}).get('backdrop')
            t0 = time.time()
            call(exe, session, {'operation': 'export_ticked_presets'})
            time.sleep(5)
            s = wait_for(exe, session, lambda s: not ((s.get('export_capabilities') or {}).get('station') or {})
                         .get('running'), 600, 'export finished')
            result['export_wall_s'] = round(time.time() - t0, 1)
            st = (s.get('export_capabilities') or {}).get('station') or {}
            result['station_after'] = {k: st.get(k) for k in ('result', 'error')}
        finally:
            shut(exe, session)
        files = sorted(exports.glob('*.avif'))
        result['desktop_files'] = {p.name: {'bytes': p.stat().st_size, 'sha256': R.sha(p)} for p in files}
        run = copies / RUN.name
        cli_out = work / 'cli'
        cli_out.mkdir()
        result['cli'] = {}
        for preset in ('Web', 'HDR'):
            desk = [p for p in files if p.stem.endswith('-' + preset)]
            if len(desk) != 1:
                result['cli'][preset] = 'no single desktop file'
                continue
            date = modify_date(desk[0])
            out = cli_out / ('cli-%s.avif' % preset)
            cmd = [str(NEW / 'strehl-cli.exe'), 'develop', str(run / 'master.tiff'), '--recipe',
                   str(run / 'result.strehl-edits.json'), '--out', str(out), '--export-presets',
                   str(work / 'export-presets.json'), '--preset', preset, '--artist', WORDS['artist'],
                   '--copyright', WORDS['copyright'], '--date-time', date, '--seed-ground-key']
            guard()
            rc, stopped, lowest, peak, wall, load = R.run_watched(cmd, env, cli_out / ('cli-%s.log' % preset))
            entry = {'exit': rc, 'stopped': stopped, 'date_time': date, 'wall_s': round(wall, 1)}
            if out.exists():
                entry.update(bytes=out.stat().st_size, sha256=R.sha(out))
                entry['equal_to_desktop'] = entry['sha256'] == result['desktop_files'][desk[0].name]['sha256']
            result['cli'][preset] = entry
            log('cli %s: %s' % (preset, json.dumps(entry)))
    except Exception as ex:
        log('FAILED: %r' % ex)
        result['failed'] = repr(ex)
    finally:
        R.release(ticket)
    result['library_run_unchanged'] = run_before == R.listing(RUN)
    (work / 'result-q53.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    log('q53 result: %s' % json.dumps({k: result.get(k) for k in ('desktop_files', 'cli', 'failed')}))
    ok = all(isinstance(v, dict) and v.get('equal_to_desktop') for v in (result['cli'].values() if isinstance(result.get('cli'), dict) else [None]))
    return 0 if ok and len(result.get('cli', {})) == 2 else 4


def record_summary(path):
    if not path.exists():
        return None
    d = json.loads(path.read_text(encoding='utf-8'))
    rows = []
    for item in d.get('runs', []):
        run_dir, entry = item if isinstance(item, list) else (None, item)
        rec = (entry or {}).get('record') or {}
        fig = rec.get('figures') or {}
        rows.append({'run': pathlib.Path(str(run_dir)).name, 'computed': entry.get('computed'),
                     'record_version': entry.get('record_version'),
                     'q60': {k: fig.get(k) for k in fig if k.startswith('restore')},
                     'restore_rows': [r for r in rec.get('rows', []) if 'estor' in str(r.get('title', ''))]})
    return {'format': d.get('format'), 'keys': sorted(d.keys()), 'runs': rows, 'sha256': R.sha(path)}


def gui_session(tag, exe, cat, limit_s=300):
    """One desktop with a window, on the Export station of the copied run, until its record file holds the run."""
    session = work / ('session-%s' % tag) / 'ready.json'
    session.parent.mkdir()
    record = cat / 'depth-signatures.json'
    before = record_summary(record)
    # No --open-run: it opens the master (scene linear), which no run owns as its output, so Export asks for no
    # record. select_stack opens the run's photograph, as the Q53 session does.
    cmd = [str(exe), '--agent', '--agent-session-out', str(session), '--route', 'export',
           '--catalog', str(cat / 'c.projects.json'), '--output-dir', str(work / 'out'), '--agent-grant',
           str(copies), '--agent-grant', str(exports), '--capture-settings', str(work / 'capture.json')]
    log('%s start: %s' % (tag, ' '.join(cmd)))
    with open(session.parent / 'desktop.log', 'ab') as out:
        p = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
    info = {'exe': str(exe), 'exe_sha256': R.sha(exe), 'pid': p.pid, 'record_before': before}
    try:
        t0 = time.time()
        while not session.exists() and time.time() - t0 < 120:
            if p.poll() is not None:
                raise RuntimeError('%s exited with %s before publishing' % (tag, p.returncode))
            time.sleep(0.5)
        time.sleep(3)
        call(exe, session, {'operation': 'select_stack', 'id': STACK})
        s = wait_for(exe, session, lambda s: s.get('photo_ready') and s.get('active_stack') == STACK, limit_s,
                     '%s photograph open' % tag)
        info['route'] = s.get('route')
        info['photo_source'] = (s.get('photo') or {}).get('source')
        mtime0 = record.stat().st_mtime_ns if record.exists() else None
        t0, last = time.time(), 0.0
        while time.time() - t0 < limit_s:
            if time.time() - last > 10:
                last = time.time()
                guard()
            if record.exists() and record.stat().st_mtime_ns != mtime0:
                summary = record_summary(record)
                if summary and any(r['run'] == RUN.name for r in summary['runs']):
                    log('%s record file written after %.0f s' % (tag, time.time() - t0))
                    break
            time.sleep(2)
        else:
            log('%s: the record file was not (re)written within %d s' % (tag, limit_s))
        time.sleep(6)  # past the save throttle (SAVE_EVERY 5 s)
        _, s = snap(exe, session)
        info['route_end'] = s.get('route')
        info['error'] = s.get('error')
        info['notices'] = s.get('notices')
    finally:
        # A session with a window refuses shutdown (docs/desktop-control.md); it is stopped by its own pid after the
        # record file was saved (the cache saves on a 5 s throttle while running, by a rename).
        info['clean_exit'] = shut(exe, session)
        try:
            info['exit'] = p.wait(timeout=30)
        except subprocess.TimeoutExpired:
            info['exit'] = None
    info['record_after'] = record_summary(record)
    text = (session.parent / 'desktop.log').read_text(encoding='utf-8', errors='replace')
    info['log_lines_naming_the_record'] = [ln for ln in text.splitlines() if 'signature' in ln.lower()
                                           or 'run record' in ln.lower()][:20]
    return info


def phase_r56():
    if not (copies / RUN.name).exists():
        print('run q53 first (no copied run in %s)' % work)
        return 2
    run_before = R.listing(RUN)
    result = {}
    ticket = R.acquire('r56')
    try:
        a = catalog_dir('cat-r56-1-c24')
        result['1-c24-writes'] = gui_session('r56-1-c24', NEW / 'Strehl.exe', a)
        b = catalog_dir('cat-r56-2-c23')
        if (a / 'depth-signatures.json').exists():
            shutil.copyfile(a / 'depth-signatures.json', b / 'depth-signatures.json')
        result['2-c22-reads-c24'] = gui_session('r56-2-c23', OLD / 'Strehl.exe', b)
        c = catalog_dir('cat-r56-3-c24')
        if (b / 'depth-signatures.json').exists():
            shutil.copyfile(b / 'depth-signatures.json', c / 'depth-signatures.json')
        result['3-c23-reads-c23'] = gui_session('r56-3-c24', NEW / 'Strehl.exe', c)
    except Exception as ex:
        log('FAILED: %r' % ex)
        result['failed'] = repr(ex)
    finally:
        R.release(ticket)
    result['library_run_unchanged'] = run_before == R.listing(RUN)
    (work / 'result-r56.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    log('r56 written')
    return 0 if 'failed' not in result else 4


if __name__ == '__main__':
    sys.exit(phase_q53() if phase == 'q53' else phase_r56())
