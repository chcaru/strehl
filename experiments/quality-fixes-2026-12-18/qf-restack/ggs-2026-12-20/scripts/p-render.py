"""qf-restack, green-gold scarab, the prediction P (the root's decision A of 2026-12-20).

    python -I p-render.py <work dir>

A headless scratch desktop from candidate 22's package (c22b\\package\\Strehl.exe; never the installed one), driven
only through the control interface, re-stacks stack 78 the way the live run will: a scratch catalogue made from
this lane's scratch copy of the owner's catalogue (state-before4) holding only the 12-05 run of the green-gold
scarab, with that run folder copied into the work folder; `select_stack 78` (the photograph opens and the ground
key is seeded), then the idle Start (`start_stack`). No warp map is placed: the desktop solves its own alignment,
as the installed desktop will (the owner's cache holds no map under the key candidate 22 looks for).
LOCALAPPDATA = <work>\\local; its engine cache holds only a hand-written cutoff store with ONE record, the butterfly
capture of 2026-12-06's fit as the desktop renders of 12-19 logged it (green 0.876 at focus 22 667, 63 tiles,
relative residual 0.0021, "measured"; the qf-restack record and its evidence/replacement-gs cutoff lines). The gear
fields are the A7CR seeds' (optical-cutoffs.rs SEEDS), which the 12-05 stack matched. The review of 12-19 rendered
the green scarab with a private store holding the hand-written 0.876 and reproduced the desktop's master
b387097f bit for bit (qf-review-restack b13, GSfit2). Dead-end capture settings (no rig).

Under the render lock, taken out of turn under the root's quiet flag naming this lane; owner away and 27 GB at the
start; stops under 5 GB (the root's line). If the owner returns, the step in hand finishes. Writes result.json.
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
CTL = r'C:\strehl-scratch\impl\wt\integration\scripts\strehl-control.py'
CAPTURE = pathlib.Path(r'D:\StrehlCaptures\stack-1796516720085-650')
RUN = pathlib.Path(r'C:\Users\chris\Pictures\Strehl\strehl-1796517716087-30520-0')
CATCOPY = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack\live\state-before4\projects.json')
MINCAT = r'C:\strehl-scratch\impl\qf-restack\scripts\mincatalog.py'
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
LINE_GB = 5.0
STACK = 78
STORE = {'schema': 'strehl.optical-cutoffs.v1', 'fits': [{
    'camera': 'ILCE-7CR', 'lens_type3': 33094, 'lens_model': 'FE 100mm F2.8 Macro GM OSS + 2X Teleconverter',
    'f_number': 5.6, 'model': 'diffraction', 'focus': 22667.0, 'green': 0.876, 'residual': 0.0021, 'tiles': 63,
    'capture': 'stack-1796590004308-2293', 'origin': 'measured', 'build': '0.1.0-alpha.6',
    'recorded_unix_ms': 1796600000000}]}

work = pathlib.Path(sys.argv[1])
local, out, cat, copies = work / 'local', work / 'out', work / 'cat', work / 'copies'
session = work / 'session' / 'ready.json'
log_path = work / 'p.log'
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


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def take_lock():
    if 'qf-restack' not in QUIET.read_text(encoding='utf-8'):
        raise SystemExit('the quiet flag does not name qf-restack')
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-qf-restack.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-restack P render (out of turn under the quiet flag)\n')
    while True:
        try:
            LOCK.mkdir()
            (LOCK / 'owner.txt').write_text('qf-restack P %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
            return ticket
        except FileExistsError:
            log('lock held by another; waiting')
            time.sleep(15)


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
    for p in tree()[::-1]:  # the scratch desktop this script started, by its pid
        try:
            p.kill()
        except psutil.Error:
            pass
    log('desktop %s did not exit; stopped by its pid' % pid)


def main():
    if work.exists() and any(work.iterdir()):
        print('work folder not empty: %s' % work)
        return 2
    for d in (local / 'strehl' / 'warpmaps', out, cat, copies, session.parent):
        d.mkdir(parents=True, exist_ok=True)
    (local / 'strehl' / 'warpmaps' / 'optical-cutoffs.json').write_text(json.dumps(STORE, indent=2), encoding='utf-8')
    # The run folder, copied (read from the library; nothing written there).
    dst = copies / RUN.name
    dst.mkdir()
    for p in sorted(RUN.iterdir()):
        if p.is_file():
            shutil.copy2(p, dst / p.name)
    copied_ok = all(sha(p) == sha(dst / p.name) for p in RUN.iterdir() if p.is_file() and p.stat().st_size < 3e6)
    log('run folder copied: %s (small files verified %s)' % ([p.name for p in dst.iterdir()], copied_ok))
    r = subprocess.run([sys.executable, '-I', MINCAT, str(CATCOPY), str(copies), str(cat / 'c.projects.json'),
                        RUN.name], capture_output=True, text=True)
    log('mincatalog exit %d %s %s' % (r.returncode, r.stdout.strip()[:400], r.stderr.strip()[:300]))
    if r.returncode != 0:
        return 2
    (work / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
        'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')
    before = listing(CAPTURE)
    run_before = listing(RUN)
    result = dict(exe=str(EXE), exe_sha256=sha(EXE), capture=str(CAPTURE), store=STORE, line_gb=LINE_GB)
    ticket = take_lock()
    lowest, peak, stopped, owner_back = 1e9, 0, '', ''
    try:
        i, w = idle()
        fg = free_gb()
        log('start: idle_s %d wow %d available %.1f GB' % (i, w, fg))
        if i < 300 or w or fg < 27:
            log('not started: owner not away or memory under 27 GB')
            return 3
        rc, o, e = ctl('launch', '--grant', str(CAPTURE), '--grant', str(copies), '--output-dir', str(out),
                       '--catalog', str(cat / 'c.projects.json'), '--capture-settings', str(work / 'capture.json'),
                       timeout=180)
        log('launch exit %d %s %s' % (rc, o.strip()[:300], e.strip()[:200]))
        if rc != 0:
            return 2
        call({'operation': 'select_stack', 'id': STACK})
        for _ in range(150):
            time.sleep(2)
            rev, s = snap()
            if s.get('photo_ready') and s.get('active_stack') == STACK:
                break
        (work / 'snapshot-open.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
        log('open: active %s ready %s photo %s backdrop %s settings %s' % (
            s.get('active_stack'), s.get('photo_ready'), json.dumps(s.get('photo'))[:200],
            json.dumps((s.get('development') or {}).get('backdrop')), json.dumps(s.get('settings'))[:500]))
        if not (s.get('photo_ready') and s.get('active_stack') == STACK):
            shut()
            return 2
        if call({'operation': 'start_stack'}) != 0:
            shut()
            return 2
        t0, last_idle = time.time(), 0
        while True:
            fg = free_gb()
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
            if time.time() - last_idle > 15:
                last_idle = time.time()
                i, w = idle()
                if (i < 60 or w) and not owner_back:
                    owner_back = 'idle_s %d wow %d at %s' % (i, w, time.strftime('%H:%M:%S'))
                    log('owner back (%s): the step in hand finishes' % owner_back)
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
    result.update(stopped=stopped, owner_back=owner_back, lowest_available_gb=round(lowest, 1),
                  peak_private_gb=round(peak / 2 ** 30, 2), capture_unchanged=before == listing(CAPTURE),
                  library_run_unchanged=run_before == listing(RUN), masters=[str(m) for m in masters])
    if masters and not stopped:
        m = masters[-1]
        result['master_sha256'] = sha(m)
        lines = []
        for f in sorted(m.parent.glob('*.log')):
            for line in open(f, encoding='utf-8', errors='replace'):
                low = line.lower()
                if ('optical-restore' in low or 'cutoffs r/g/b' in low or 'pinned' in low or 'warp map' in low
                        or 'warpmap' in low or 'sidecar' in low):
                    lines.append('%s: %s' % (f.name, line.strip()[:400]))
        result['log_lines'] = lines[:40]
        result['run'] = str(m.parent)
        result['equal_704a43aa'] = result['master_sha256'].startswith('704a43aa')
    (work / 'result.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    log('result: master %s stopped %r owner_back %r lowest %.1f GB peak private %.1f GB' % (
        result.get('master_sha256'), stopped, owner_back, lowest, peak / 2 ** 30))
    return 0 if result.get('master_sha256') else 4


if __name__ == '__main__':
    sys.exit(main())
