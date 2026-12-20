"""Candidate 21: the night session in units (the root's change of 2026-12-19 evening: short windows count).

    python -I night21b.py

Units, shortest first, each with its own done-file (c21\\units\\<unit>\\DONE.json); the runner resumes at the first
unit not done:
  smooth-capture, smooth-develop        the desktop, candidate 20 against 21 (smooth21.py), about 3 min each
  typical-cold, typical-warm            rule 51, night 11 product, candidate 20 against 21, GPU (timing21.py)
  smooth-ladder                         the desktop (smooth21.py), about 6 min
  pinned-cold, pinned-warm              rule 51, the 12-05 scarab, candidate 21 off against lift, GPU (timing21.py)
  c21-ggs-off-cpu, c21-ggs-lift-cpu, c21-ggs-lift-cpu-2, c21-ggs-off-cpu-2
                                        identity renders, four-shot CPU fold, lean limits (run21.py, one line each),
                                        about 16 min each
Already done and kept (seeded from their own stack.json, whole runs of 17:28 and 17:45): c21-ggs-lift-gpu-lean
(79f7d1b2..., the GPU lean lift reference) and c20-ggs-off-cpu (91beeb31...). gpu-identity is done (night\\).

An identity render stands alone: whole (exit 0, a master, not stopped, the capture unchanged, the stated build) it is
done whenever it ran. Its hash is checked at once: off must equal 91beeb31..., lift must equal the GPU lean lift
reference; if one differs the runner stops everything (exit 5). A timing or smoothness cell is all or nothing: a
cell cut by the owner is renamed <unit>-incomplete-<time> and redone whole later. No attempt limit.

Before each unit the runner waits, without the lock and writing nothing to the unit, until the quiet.flag exists,
the owner has been away 300 s with wow 0, and 27 GB are available. Then the unit takes the lock (run21.py and
timing21.py take it themselves, the smoothness driver per run through withlock18.sh). While a unit runs, the runner's own
watchdog reads the last input and Wow.exe every 2 s: at the owner's return (input in the last 60 s, or Wow.exe), at
03:00, or if the flag goes, it kills the unit's process tree by pid, removes this lane's lock and tickets, and marks
the unit incomplete. Stop lines: run21.py stops the four-shot CPU-fold renders under 5 GB and everything else under
10 GB; timing21.py stops under 10 GB. The runner ends when every unit is done, at 03:00, or when the flag goes.
"""
import ctypes
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time

import psutil

C = pathlib.Path(r'C:\strehl-scratch\impl\integration\c21')
SC = C / 'scripts'
UNITS_DIR = C / 'units'
LOG = C / 'night21b.log'
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
PY = [sys.executable, '-I']
T = PY + [str(SC / 'timing21.py')]
F = '--flag-is-mine'
C20 = r'C:\strehl-scratch\impl\integration\c20\package\strehl-cli.exe'
C21 = r'C:\strehl-scratch\impl\integration\c21b\package\strehl-cli.exe'
OFF_LEAN = '91beeb3103a076fb549d2b0f3f473ce363fc852b3fa45a41032c4818ce412235'
SEEDED = {'c21-ggs-lift-gpu-lean': C21, 'c20-ggs-off-cpu': C20}
CAPTURE = r'D:\StrehlCaptures\stack-1796516720085-650'
MAP = r'C:\strehl-scratch\impl\qf-restack\work\ggs\stack-1796516720085-650-2983e982cdb80a04.warpmap.txt'
LEAN = 'STREHL_OPTICAL_RESTORE=off STREHL_READ_AHEAD_MB=512 STREHL_DECODE_THREADS=2 STREHL_PYRAMID_WORKERS=1 STREHL_FOLD_TRACE=1'


def ident_line(tag, lift):
    return 'stack %s %s %s EXE=c21 STREHL_GPU_FOLD=off %s%s MAP_FROM=%s\n' % (
        tag, CAPTURE, C / 'work' / tag / 'out', 'STREHL_HIGHLIGHT_PINNED_HUE=lift ' if lift else '', LEAN, MAP)


UNITS = [
    ('smooth-capture', 'smooth:capture', PY + [str(SC / 'smooth21.py'), '{out}', F, 'capture']),
    ('smooth-develop', 'smooth:develop', PY + [str(SC / 'smooth21.py'), '{out}', F, 'develop']),
    ('smooth-ladder', 'smooth:ladder', PY + [str(SC / 'smooth21.py'), '{out}', F, 'ladder']),
    ('pinned-cold', 'timing', T + ['c21-pinned', '--repeats', '2', '--cold', F]),
    ('pinned-warm', 'timing', T + ['c21-pinned', '--repeats', '3', F]),
    ('c21-ggs-off-cpu', 'ident:off', None),
    ('c21-ggs-lift-cpu', 'ident:lift', None),
    ('c21-ggs-lift-cpu-2', 'ident:lift', None),
    ('c21-ggs-off-cpu-2', 'ident:off', None),
    # Last, after the proofs (the root's word): the typical stack at the product's limits, under the 5 GB line.
    ('typical-cold', 'timing', T + ['c21-typical', '--repeats', '2', '--cold', F]),
    ('typical-warm', 'timing', T + ['c21-typical', '--repeats', '3', F]),
]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]


def idle_s():
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0


def wow():
    return any((p.info.get('name') or '').lower() == 'wow.exe' for p in psutil.process_iter(['name']))


def log(line):
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(line, flush=True)


def probe():
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                          capture_output=True, text=True).stdout.strip()
    m = re.search(r'idle_s=([\d,]+)', line)
    w = re.search(r'wow=(\d+)', line)
    i = int(m.group(1).replace(',', '')) if m else 0
    return line, i, (int(w.group(1)) if w else 1), round(psutil.virtual_memory().available / 2 ** 30, 1)


def past_three():
    return '0300' <= time.strftime('%H%M') < '0600'


def wait_quiet():
    """The probe once every condition holds; None if the flag is gone or 03:00 has come."""
    last = 0.0
    while True:
        if not QUIET.exists() or past_three():
            return None
        line, i, w, avail = probe()
        if i >= 300 and w == 0 and avail >= 27.0 and not LOCK.exists():
            return dict(probe=line, available_gb=avail, at=time.strftime('%Y-%m-%d %H:%M:%S'))
        if time.time() - last > 600:
            log('waiting: %s available %.1f GB lock %s' % (line, avail, LOCK.exists()))
            last = time.time()
        time.sleep(20)


class Sampler:
    def __init__(self):
        self.stop = threading.Event()
        self.low = 1e9
        self.swap0 = psutil.swap_memory().used
        self.swap_max = self.swap0
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()

    def run(self):
        while not self.stop.is_set():
            self.low = min(self.low, psutil.virtual_memory().available / 2 ** 30)
            self.swap_max = max(self.swap_max, psutil.swap_memory().used)
            self.stop.wait(2)

    def result(self):
        self.stop.set()
        self.t.join(5)
        rise = (self.swap_max - self.swap0) / 2 ** 30
        return dict(lowest_available_gb=round(self.low, 1), pagefile_rise_gb=round(rise, 2), paged=rise > 0.5)


def mine(owner_text):
    # run21.py and timing21.py write 'integration c21 ...'; the smoothness driver's withlock18.sh 'integrate ...'.
    return owner_text.startswith(('integration c21', 'integrate '))


def release_mine():
    """This lane's lock and tickets only (the lock's owner.txt names this lane)."""
    try:
        if LOCK.exists() and mine((LOCK / 'owner.txt').read_text(encoding='utf-8', errors='replace')):
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()
            log('lock released')
    except OSError as e:
        log('lock not released: %s' % e)
    if QUEUE.exists():
        for pat in ('*-integration-c21*.txt', '*-integrate.txt'):
            for t in QUEUE.glob(pat):
                t.unlink(missing_ok=True)


def take_lock(unit):
    QUEUE.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            LOCK.mkdir()
            (LOCK / 'owner.txt').write_text('integration c21 %s %s\n' % (unit, time.strftime('%Y-%m-%d %H:%M:%S')))
            return
        except FileExistsError:
            time.sleep(10)


def kill_tree(p):
    try:
        ps = psutil.Process(p.pid)
        for q in (ps.children(recursive=True))[::-1] + [ps]:
            try:
                q.kill()
            except psutil.Error:
                pass
    except psutil.Error:
        pass
    # Desktops a smoothness cell started from this lane's copies (by path; nothing else).
    for q in psutil.process_iter(['pid', 'exe']):
        exe = (q.info.get('exe') or '').lower()
        if exe.startswith(str(C).lower()) or exe in (C20.lower(), C21.lower()):
            try:
                q.kill()
            except psutil.Error:
                pass


def run_unit(argv, env, log_path):
    """Runs a unit under the watchdog; returns (exit, why stopped or '')."""
    with open(log_path, 'a', encoding='utf-8') as f:
        p = subprocess.Popen(argv, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x00004000)
        why = ''
        while p.poll() is None:
            if idle_s() < 60:
                why = 'owner back (input %.0f s ago)' % idle_s()
            elif wow():
                why = 'owner back (Wow.exe)'
            elif not QUIET.exists():
                why = 'the quiet.flag was removed'
            elif past_three():
                why = '03:00'
            if why:
                kill_tree(p)
                break
            time.sleep(2)
        p.wait()
    return p.returncode, why


def ident_done(tag, kind, started_ts):
    """(done, master) from the render's own stack.json written after started_ts."""
    j = C / 'work' / tag / 'stack.json'
    if not j.exists() or j.stat().st_mtime < started_ts:
        return False, None
    d = json.loads(j.read_text(encoding='utf-8'))
    ok = (d.get('master_sha256') and d.get('exit') == 0 and not d.get('stopped') and d.get('input_unchanged')
          and os.path.normcase(d.get('exe_used', '')) == os.path.normcase(SEEDED.get(tag, C21)))
    return bool(ok), d.get('master_sha256')


def cell_complete(kind, out):
    try:
        if kind == 'timing':
            return bool(json.loads((out / 'summary.json').read_text()).get('complete'))
        if kind.startswith('smooth:'):
            cell = kind.split(':', 1)[1]
            s = json.loads((out / cell / 'summary.json').read_text())
            inner = s.get(cell) if isinstance(s.get(cell), dict) else s
            return s.get('complete') is not False and bool(inner.get('complete'))
    except (OSError, ValueError, AttributeError):
        return False
    return False


def lift_reference():
    return json.loads((UNITS_DIR / 'c21-ggs-lift-gpu-lean' / 'DONE.json').read_text())['master']


def seed():
    for tag in SEEDED:
        d = UNITS_DIR / tag
        if (d / 'DONE.json').exists():
            continue
        ok, master = ident_done(tag, None, 0)
        if not ok:
            log('seed %s: its stack.json is not a whole run; not seeded' % tag)
            continue
        d.mkdir(parents=True, exist_ok=True)
        s = json.loads((C / 'work' / tag / 'stack.json').read_text(encoding='utf-8'))
        (d / 'DONE.json').write_text(json.dumps(dict(unit=tag, master=master, seeded_from='work/%s/stack.json' % tag,
                                                     lowest_available_gb=s['lowest_available_gb'],
                                                     peak_private_gb=s['peak_private_gb']), indent=1))
        log('seed %s: done before, master %s' % (tag, master[:16]))


def main():
    if not QUIET.exists():
        print('no quiet.flag: runs only under the root\'s flag')
        return 3
    UNITS_DIR.mkdir(parents=True, exist_ok=True)
    seed()
    if not (UNITS_DIR / 'c21-ggs-lift-gpu-lean' / 'DONE.json').exists() or \
            not json.loads((UNITS_DIR / 'c20-ggs-off-cpu' / 'DONE.json').read_text())['master'] == OFF_LEAN:
        log('the seeded references are missing or wrong: stopped')
        return 4
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    log('start: units %s' % ' '.join(u[0] for u in UNITS))
    # A unit that fails by itself (not cut by the owner, the flag or the clock; for example a memory line) is held
    # for the root's decision and skipped for the rest of this run; the other units go on.
    held = set(x for a in sys.argv[1:] if a.startswith('hold=') for x in a[5:].split(','))
    while True:
        todo = [u for u in UNITS if not (UNITS_DIR / u[0] / 'DONE.json').exists()]
        if not todo:
            log('end: every unit done')
            return 0
        if all(u[0] in held for u in todo):
            log('end: every unit done but the held ones: %s' % ' '.join(u[0] for u in todo))
            return 6
        todo = [u for u in todo if u[0] not in held]
        name, kind, cmd = todo[0]
        before = wait_quiet()
        if before is None:
            log('end: %s before %s; left: %s' % ('03:00' if past_three() else 'the quiet.flag is gone', name,
                                                 ' '.join(u[0] for u in todo)))
            return 1
        out = UNITS_DIR / name
        if out.exists():
            out.rename(UNITS_DIR / ('%s-incomplete-%s' % (name, time.strftime('%Y%m%d-%H%M%S'))))
        out.mkdir(parents=True)
        penv = env
        if kind.startswith('ident:'):
            batch = out / 'batch.txt'
            batch.write_text(ident_line(name, kind == 'ident:lift'), encoding='utf-8')
            argv = PY + [str(SC / 'run21.py'), str(batch)]
            penv = dict(env, C21_UNDER_FLAG='1')
        else:
            argv = [a.replace('{out}', str(out)) for a in cmd]
            if kind == 'timing':
                argv = argv[:3] + ['--out', str(out)] + argv[3:]
                if name in ('typical-cold', 'typical-warm'):
                    penv = dict(env, C21_TIMING_LINE_GB='5')
        started, started_ts = time.strftime('%Y-%m-%d %H:%M:%S'), time.time()
        log('%s: start; %s' % (name, before['probe']))
        sampler = Sampler()
        # Every unit takes the lock itself: run21.py and timing21.py, and the smoothness driver per run through
        # withlock18.sh (the runner must not hold it: the driver would wait on it for ever).
        try:
            rc, why = run_unit(argv, penv, C / ('night21b-%s.log' % name))
        finally:
            memory = sampler.result()
            release_mine()
        after_line, i, w, avail = probe()
        cut = why  # what the runner's watchdog saw while the unit ran
        if not why and (i < 60 or w):
            # The unit's own watchdog (timing21.py on any input, run21.py at idle under 60) saw the owner first.
            why = 'owner back (stopped by the unit itself; %s)' % after_line
        meta = dict(unit=name, exit=rc, stopped=why, before=before,
                    after=dict(probe=after_line, available_gb=avail, at=time.strftime('%Y-%m-%d %H:%M:%S')),
                    started=started, memory=memory)
        if kind.startswith('ident:'):
            ok, master = ident_done(name, kind, started_ts)
            ok = ok and not cut  # a whole render is evidence by itself, whatever came after it
            if ok:
                meta['master'] = master
                want = OFF_LEAN if kind == 'ident:off' else lift_reference()
                (out / 'DONE.json').write_text(json.dumps(meta, indent=1))
                log('%s: done (exit %d), master %s; %s; %s' % (name, rc, master[:16], after_line, memory))
                if master != want:
                    log('IDENTITY FAILED: %s gives %s, expected %s: stopped for the root' % (name, master, want))
                    return 5
                log('%s: identity holds (%s)' % (name, want[:16]))
                continue
        elif cell_complete(kind, out) and not why and i >= 60 and w == 0:
            (out / 'DONE.json').write_text(json.dumps(meta, indent=1))
            log('%s: done (exit %d); %s; %s' % (name, rc, after_line, memory))
            continue
        meta['why'] = 'cut (%s) or not complete by its own record; redone whole later (rules 54, 55)' % (why or 'exit')
        (out / 'INCOMPLETE.json').write_text(json.dumps(meta, indent=1))
        log('%s: INCOMPLETE (exit %d, %s); %s; %s' % (name, rc, why or 'not complete', after_line, memory))
        tail = (C / ('night21b-%s.log' % name)).read_text(encoding='utf-8', errors='replace')[-4000:]
        stack_json = C / 'work' / name / 'stack.json'
        if stack_json.exists() and stack_json.stat().st_mtime >= started_ts:
            tail += json.loads(stack_json.read_text(encoding='utf-8')).get('stopped') or ''
        if not why and re.search(r'owner back|keyboard or mouse input|Wow\.exe|owner came', tail):
            log('%s: the unit stopped itself for the owner (its own log says so)' % name)
            continue
        if not why:
            # Not cut by the owner, the flag or the clock: a failure of the unit itself. Do not loop on it.
            log('%s failed by itself: held for the root; the other units go on' % name)
            held.add(name)


if __name__ == '__main__':
    sys.exit(main())
