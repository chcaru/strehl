"""Review of lane qf-smallfixes: Q62, Q25 and the Q60 record's round trip in scratch desktops.

    python desk.py a <work dir>     headless desktop of this review's build: stack, edit, queue_stack (one lock turn)
    python desk.py b <work dir>     offscreen Library screenshots, this build and candidate 22 in turn, on copies of
                                    part a's catalog, with and without the other program's run-record cache

Adapted from the lane's deskq.py. Every desktop is started through scripts/strehl-control.py with LOCALAPPDATA =
<work>/local, a scratch catalog, output folder and dead-end capture settings (controller 127.0.0.1:9) in <work>; no
STREHL_* inherited; never the installed Strehl; never Computer Use. The capture is this review's scratch subset of the
dragonfly (planes 1 to 6). run.py gives the queue, lock, wow and memory rules.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

import run as myrun

HEAD = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-smallfixes\package\strehl-ui.exe')
C22 = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22b\package\Strehl.exe')
CTL = r'C:\strehl-scratch\impl\wt\qf-review-smallfixes\scripts\strehl-control.py'
CAPTURE = r'C:\strehl-scratch\impl\qf-review-smallfixes\q63\dfly-p1-6'
MAP = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-smallfixes\renders\work\q63-map\map.txt')

phase, work = sys.argv[1], pathlib.Path(sys.argv[2])
local, out, cat = work / 'local', work / 'out', work / 'cat'
session = work / 'session' / 'ready.json'
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env['LOCALAPPDATA'] = str(local)
env['XDG_STATE_HOME'] = str(local)
EXE = HEAD


def log(line):
    with open(work / 'desk.log', 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(line, flush=True)


def ctl(*args, timeout=120, exe=None):
    r = subprocess.run([sys.executable, '-I', CTL, '--exe', str(exe or EXE), '--session-file', str(session),
                        '--timeout', str(min(timeout, 300)), *args], capture_output=True, text=True, env=env,
                       timeout=timeout + 120)
    return r.returncode, r.stdout, r.stderr


def snap(name=None):
    rc, o, e = ctl('snapshot')
    if rc != 0:
        raise RuntimeError('snapshot exit %d %s %s' % (rc, o[-300:], e[-300:]))
    d = json.loads(o)['data']
    if name:
        (work / ('snapshot-%s.json' % name)).write_text(json.dumps(d['result'], indent=1), encoding='utf-8')
    return d['revision'], d['result']


def call(command):
    rev, _ = snap()
    req = work / ('request-%d.json' % int(time.time() * 1000))
    req.write_text(json.dumps({'expected_revision': rev, 'command': command}), encoding='utf-8')
    rc, o, e = ctl('call', '--request', str(req))
    log('call %s -> exit %d %s %s' % (json.dumps(command), rc, o.strip()[:400], e.strip()[:200]))
    return rc, o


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


def wait_idle(label, limit_s=600):
    t0, lowest, last = time.time(), 1e9, 0.0
    while True:
        fg = myrun.free_gb()
        lowest = min(lowest, fg)
        if fg < myrun.KILL_UNDER or myrun.QUIET.exists():
            log('STOPPING %s: available %.1f GB quiet %s' % (label, fg, myrun.QUIET.exists()))
            call({'operation': 'cancel_stack'})
            time.sleep(10)
            for p in tree()[1:][::-1]:
                try:
                    p.kill()
                except psutil.Error:
                    pass
            raise RuntimeError('stopped')
        if time.time() - last > 10:
            last = time.time()
            i, w, _ = myrun.idle()
            if w or i < 300:
                raise RuntimeError('wow started or the owner is using the machine (idle_s %d)' % i)
        if time.time() - t0 > 15:
            try:
                _, s = snap()
                if not busy(s):
                    log('%s idle after %.0f s, lowest available %.1f GB' % (label, time.time() - t0, lowest))
                    return s
            except Exception as ex:
                log('snapshot failed: %s' % ex)
        if time.time() - t0 > limit_s:
            raise RuntimeError('%s still busy after %d s' % (label, limit_s))
        time.sleep(2)


def edits_files():
    return {str(p): p.read_text(encoding='utf-8', errors='replace') for p in sorted(out.rglob('*.strehl-edits.json'))}


def stacks_in_catalog():
    found = []

    def walk(x):
        if isinstance(x, dict):
            kind = str(x.get('kind', '')).lower()
            if 'stack' in kind and isinstance(x.get('id'), int):
                found.append((x['id'], x.get('name') or x.get('title')))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for f in cat.glob('*.json'):
        try:
            walk(json.loads(f.read_text(encoding='utf-8')))
        except ValueError:
            pass
    return found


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


def capture_settings():
    (work / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
        'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')


def phase_a():
    if work.exists() and any(work.iterdir()):
        print('work folder not empty: %s' % work)
        return 2
    myrun.refuse_owner_area(work)
    for d in (local / 'strehl' / 'warpmaps', out, cat, session.parent):
        d.mkdir(parents=True, exist_ok=True)
    capture_settings()
    before = myrun.listing(CAPTURE)
    result = {'exe': str(EXE), 'exe_sha256': myrun.sha(EXE), 'capture': CAPTURE}
    ticket = myrun.acquire('desk-a')
    try:
        rc, o, e = ctl('launch', '--source', CAPTURE, '--grant', CAPTURE, '--output-dir', str(out), '--catalog',
                       str(cat / 'c.projects.json'), '--capture-settings', str(work / 'capture.json'), timeout=180)
        log('launch exit %d %s %s' % (rc, o.strip()[:300], e.strip()[:200]))
        if rc != 0:
            return 2
        t0 = time.time()
        while time.time() - t0 < 300:
            _, s = snap()
            if s.get('source_count') and not busy(s):
                break
            time.sleep(2)
        time.sleep(3)
        call({'operation': 'start_stack'})
        s = wait_idle('first render')
        snap('1-after-render')
        result['checks_first'] = (s.get('diagnostics') or {}).get('checks')
        result['edits_after_render'] = edits_files()
        rc, o = call({'operation': 'set_adjustments', 'adjustments': {'contrast': 37.0}})
        for _ in range(30):
            if any('"contrast": 37' in t or '"contrast":37' in t for t in edits_files().values()):
                break
            time.sleep(1)
        result['edits_after_edit'] = edits_files()
        snap('2-after-edit')
        ids = sorted({i for i, _ in stacks_in_catalog()})
        result['catalog_stacks'] = ids
        if len(ids) != 1:
            log('not exactly one stack id in the catalog; queue_stack not sent')
        else:
            rc, o = call({'operation': 'queue_stack', 'id': ids[0]})
            result['queue_reply'] = o.strip()[:600]
            time.sleep(2)
            _, s = snap('3-queued')
            result['activities_queued'] = s.get('activities')
            s = wait_idle('re-stack')
            snap('4-after-restack')
            result['checks_restack'] = (s.get('diagnostics') or {}).get('checks')
            result['edits_after_restack'] = edits_files()
        shut()
    except Exception as ex:
        log('FAILED: %r' % ex)
        result['failed'] = repr(ex)
        shut()
    finally:
        myrun.release(ticket)
        result['input_unchanged'] = before == myrun.listing(CAPTURE)
        result['masters'] = {str(m): myrun.sha(m) for m in sorted(out.rglob('master.tiff'))}
        (work / 'result-a.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
        log('result written; input unchanged %s; masters %s' % (result['input_unchanged'], result['masters']))
    return 0 if 'failed' not in result else 4


def cache_summary(path):
    if not path.exists():
        return None
    d = json.loads(path.read_text(encoding='utf-8'))
    rows = []
    for run_dir, entry in d.get('runs', []):
        rec = entry.get('record') or {}
        fig = rec.get('figures') or {}
        restore = [r for r in rec.get('rows', []) if 'estor' in r.get('title', '')]
        rows.append({'run': pathlib.Path(run_dir).name, 'computed': entry.get('computed'),
                     'record_version': entry.get('record_version'),
                     'restore_from': fig.get('restore_from'), 'restore_fit': fig.get('restore_fit'),
                     'restore_cutoff': fig.get('restore_cutoff'), 'restore_own': fig.get('restore_own'),
                     'restore_row': restore})
    return {'format': d.get('format'), 'runs': rows}


def shot(tag, exe, catalog_from, cache_from):
    """One offscreen Library screenshot on a fresh copy of the catalog (and of a cache file, if given)."""
    d = work / tag
    d.mkdir()
    catalog = d / 'c.projects.json'
    shutil.copyfile(catalog_from, catalog)
    cache = d / 'depth-signatures.json'
    if cache_from:
        shutil.copyfile(cache_from, cache)
    before = cache_summary(cache)
    t0 = time.time()
    # The Library's grid asks for no run record and an offscreen exit does not save the record cache, so the
    # record is asked for where a render's checks are shown: Develop on the first render (app-develop.rs), and
    # then the Stack station, each a separate offscreen run on the same copy. A record lands in the file only
    # if a run lived long enough for the throttled worker save; which runs wrote it is logged.
    run_dir = sorted(json.loads(catalog.read_text(encoding='utf-8'))['runs'],
                     key=lambda r: r['directory'])[0]['directory'].replace('\\\\?\\', '')
    rc = 0
    o = e = ''
    for route in ('develop', 'stack', 'develop'):
        if route != 'develop' or not (d / ('%s.png' % route)).exists():
            png = d / ('%s.png' % route)
        else:
            png = d / ('%s-2.png' % route)
        rc, o, e = ctl('screenshot', '--route', route, '--open-run', run_dir, '--catalog', str(catalog),
                       '--capture-settings', str(work / 'capture.json'), '--output-dir', str(d / 'out'), '--png',
                       str(png), '--size', '1440x940', timeout=150, exe=exe)
        log('%s %s screenshot exit %d, cache present %s' % (tag, route, rc, cache.exists()))
    log('%s screenshot exe %s exit %d in %.0f s: %s %s' % (tag, exe.name, rc, time.time() - t0, o.strip()[-300:],
                                                         e.strip()[-300:]))
    after = cache_summary(cache)
    return {'exe': str(exe), 'exit': rc, 'cache_before': before, 'cache_after': after,
            'files': sorted(p.name for p in d.iterdir())}


def phase_b():
    capture_settings()
    catalog = cat / 'c.projects.json'
    result = {}
    ticket = myrun.acquire('desk-b')
    try:
        # This build writes its records; candidate 22 reads them. Then the reverse.
        result['b1-head-fresh'] = shot('b1-head-fresh', HEAD, catalog, None)
        result['b2-c22-reads-head'] = shot('b2-c22-reads-head', C22, catalog, work / 'b1-head-fresh' /
                                           'depth-signatures.json')
        result['b3-c22-fresh'] = shot('b3-c22-fresh', C22, catalog, None)
        result['b4-head-reads-c22'] = shot('b4-head-reads-c22', HEAD, catalog, work / 'b3-c22-fresh' /
                                           'depth-signatures.json')
    except Exception as ex:
        log('FAILED: %r' % ex)
        result['failed'] = repr(ex)
    finally:
        myrun.release(ticket)
        (work / 'result-b.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
        log('phase b written')
    return 0 if 'failed' not in result else 4


if __name__ == '__main__':
    sys.exit(phase_a() if phase == 'a' else phase_b())
