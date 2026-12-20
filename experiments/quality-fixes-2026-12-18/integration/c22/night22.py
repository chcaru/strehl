"""Candidate 22: the identity and timing session in units (as candidate 21's night21b.py; short windows count).

    python -I night22.py [hold=<unit>,...]

Candidate 22 = candidate 21 + lane qf-pinned-auto: STREHL_HIGHLIGHT_PINNED_HUE defaults to auto. Units, shortest
first, each with its own done-file (c22\\units\\<unit>\\DONE.json); the runner resumes at the first unit not done:
  GPU identities (run22.py, one line each; the round's render limits; alignment pinned to qf-restack's maps), each
  about 1 to 3 min, candidate 22 with the setting unset unless named:
    c22-dfly-unset 75458842, c22-gw-unset 20206763, c22-gs-unset af2f8af5, c22-ladder-unset 6816d8d2 (all equal to
    candidate 21; the ladder lifts 8 planes, checked from its highlights line), c22-ggs-unset 704a43aa (auto takes the lift path), c22-ggs-off 3e15e96f (off)
  desk-restack     the 12-05 scarab re-stacked by a scratch desktop of candidate 22 (desk22.py): 704a43aa
  smooth-capture, smooth-develop   candidate 21's desktop against 22's (smooth22.py), about 3 min each
  pinned-cold, pinned-warm         rule 51, 12-05 scarab, candidate 21 against 22, setting unset in both (timing22.py);
                                   masters: A 3e15e96f, B 704a43aa
  c22-ggs-unset-cpu, c22-ggs-unset-cpu-2, c22-ggs-off-cpu
                                   four-shot CPU fold, lean limits: unset 79f7d1b2 (twice), off 91beeb31; ~16 min each
  typical-cold, typical-warm       rule 51, night 11 product, candidate 21 against 22, unset; both masters cc01f466;
                                   last, under the 5 GB line (the root's word, as for candidate 21)

Every master is checked at once against its expected hash; a differing hash stops the runner (exit 5) for the root.
An identity render stands alone: whole, it is done whenever it ran. A timing or smoothness cell is all or nothing: a
cut cell is renamed <unit>-incomplete-<time> and redone whole later. No attempt limit.

Before each unit the runner waits, without the lock and writing nothing to the unit, until the quiet.flag exists, the
owner has been away 300 s with wow 0, and 27 GB are available. Each unit takes the lock itself. While a unit runs, the
runner's own watchdog reads the last input and Wow.exe every 2 s: at the owner's return (input in the last 60 s, or
Wow.exe), at 07:00 (the root's deadline), or if the flag goes, it kills the unit's process tree by pid (and any process started from this
lane's c22 folders or the two packages' CLIs), removes this lane's lock and tickets, and marks the unit incomplete.
Stop lines: run22.py 5 GB for the four-shot CPU-fold renders and 10 GB otherwise; timing22.py 10 GB, 5 GB for the two
typical cells; desk22.py DESK_LINE_GB (the root's line for the desktop render; DESK_LINE_GB in this environment).
A unit that fails by itself (not cut by the owner, the flag or the clock) is held for the root; the others go on.
"""
import ctypes
import json
import os
import pathlib
import re
import subprocess
import sys
import threading
import time

import psutil

C = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22')  # work, units and logs; the package is c22b's
SC = C / 'scripts'
UNITS_DIR = C / 'units'
LOG = C / 'night22.log'
LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
PY = [sys.executable, '-I']
T = PY + [str(SC / 'timing22.py')]
F = '--flag-is-mine'
C21 = r'C:\strehl-scratch\impl\integration\c21b\package\strehl-cli.exe'
C22 = r'C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe'
CAPS = {
    'ggs': (r'D:\StrehlCaptures\stack-1796516720085-650',
            r'C:\strehl-scratch\impl\qf-restack\work\ggs\stack-1796516720085-650-2983e982cdb80a04.warpmap.txt'),
    'dfly': (r'D:\StrehlCaptures\stack-1795713444768-14989',
             r'C:\strehl-scratch\impl\qf-restack\work\dfly\stack-1795713444768-14989-6ecc1f665f527de2.warpmap.txt'),
    'gs': (r'D:\StrehlCaptures\stack-1796268703331-23913',
           r'C:\strehl-scratch\impl\qf-restack\work\gs\stack-1796268703331-23913-61270763f2a1c311.warpmap.txt'),
    'gw': (r'D:\StrehlCaptures\stack-1795460665629-8651',
           r'C:\strehl-scratch\impl\qf-restack\work\gw\stack-1795460665629-8651-9a29f3e201abfb2b.warpmap.txt'),
    'ladder': (r'D:\StrehlCaptures\stack-1796555766941-2293',
               r'C:\strehl-scratch\impl\qf-restack\work\ggs-ladder\stack-1796555766941-2293-d2a3ae7afaa9c2a7.warpmap.txt'),
}
LEAN = 'STREHL_GPU_FOLD=off STREHL_OPTICAL_RESTORE=off STREHL_READ_AHEAD_MB=512 STREHL_DECODE_THREADS=2 ' \
       'STREHL_PYRAMID_WORKERS=1 STREHL_FOLD_TRACE=1'
H = dict(ggs_lift='704a43aa6ca5333775b399f5989e60e9fdccb371ff949db455d1c2cc7840c87f',
         ggs_off='3e15e96f0d2c5e6d79d5c07b36cfa605f80a7bec702decb789b8a73ba791643a',
         dfly='754588422a1482eb3f37b637b36a77a9d8e791e3b22342b0ddbbfee2314fe308',
         gw='20206763fa66fb21d84eb06bd781d75e99f85ab6de83ca27a2d3aa8a0341d506',
         gs='af2f8af5f54051326fec1794dfd5697a6154a0684bcd4ec39ccf941246edea74',
         ladder='6816d8d2b1a51015b9eeb83276962063adc306a6545692db6de5b915cd7e7a9e',
         typical='cc01f466981193a72beefe9b1bc8e2d6f895d75e03d54722d7f398509c23e678',
         lean_lift='79f7d1b2d8fd5d5475c275a95f96e55f778a1bba68ae448c1baa038bb7bb7265',
         lean_off='91beeb3103a076fb549d2b0f3f473ce363fc852b3fa45a41032c4818ce412235')


# The root's word of 2026-12-20 (threshold 1, the review's ruling): the 12-06 ladder lifts 8 planes, master unchanged.
LIFTED = {'c22-ladder-unset': 8}


def lifted_planes(tag):
    """(lifted, fused) from the render's highlights line 'STREHL_HIGHLIGHT_PINNED_HUE=auto: the lift path on N of M
    fused planes'; None when the line is absent (no fused planes)."""
    log_path = C / 'work' / tag / 'stack.log'
    if not log_path.exists():
        return None
    # The render writes the line once per fusion pass: first the preview pass (a few planes), last the main pass,
    # whose count is the one the root states (fixed 2026-12-20 02:31, after the first read took the preview's).
    ms = re.findall(r'=auto: the lift path on (\d+) of (\d+) fused planes',
                    log_path.read_text(encoding='utf-8', errors='replace'))
    return [int(ms[-1][0]), int(ms[-1][1])] if ms else None


def ident(tag, cap, extra=''):
    capture, mp = CAPS[cap]
    return 'stack %s %s %s EXE=c22 %sMAP_FROM=%s\n' % (tag, capture, C / 'work' / tag / 'out', extra, mp)


# (unit, kind, command or batch line, expected): kind ident (run22.py), desk, timing, smooth:<cell>.
UNITS = [
    ('c22-dfly-unset', 'ident', ident('c22-dfly-unset', 'dfly'), H['dfly']),
    ('c22-gw-unset', 'ident', ident('c22-gw-unset', 'gw'), H['gw']),
    ('c22-gs-unset', 'ident', ident('c22-gs-unset', 'gs'), H['gs']),
    ('c22-ladder-unset', 'ident', ident('c22-ladder-unset', 'ladder'), H['ladder']),
    ('c22-ggs-unset', 'ident', ident('c22-ggs-unset', 'ggs'), H['ggs_lift']),
    ('c22-ggs-off', 'ident', ident('c22-ggs-off', 'ggs', 'STREHL_HIGHLIGHT_PINNED_HUE=off '), H['ggs_off']),
    ('desk-restack', 'desk', PY + [str(SC / 'desk22.py'), '{out}', H['ggs_lift']], H['ggs_lift']),
    ('smooth-capture', 'smooth:capture', PY + [str(SC / 'smooth22.py'), '{out}', F, 'capture'], None),
    ('smooth-develop', 'smooth:develop', PY + [str(SC / 'smooth22.py'), '{out}', F, 'develop'], None),
    ('pinned-cold', 'timing', T + ['c22-pinned', '--repeats', '2', '--cold', F], {'A': H['ggs_off'], 'B': H['ggs_lift']}),
    ('pinned-warm', 'timing', T + ['c22-pinned', '--repeats', '3', F], {'A': H['ggs_off'], 'B': H['ggs_lift']}),
    ('c22-ggs-unset-cpu', 'ident', ident('c22-ggs-unset-cpu', 'ggs', LEAN + ' '), H['lean_lift']),
    ('c22-ggs-unset-cpu-2', 'ident', ident('c22-ggs-unset-cpu-2', 'ggs', LEAN + ' '), H['lean_lift']),
    ('c22-ggs-off-cpu', 'ident', ident('c22-ggs-off-cpu', 'ggs', LEAN + ' STREHL_HIGHLIGHT_PINNED_HUE=off '),
     H['lean_off']),
    # Last, after the proofs: the typical stack at the product's limits, under the 5 GB line.
    ('typical-cold', 'timing', T + ['c22-typical', '--repeats', '2', '--cold', F], {'A': H['typical'], 'B': H['typical']}),
    ('typical-warm', 'timing', T + ['c22-typical', '--repeats', '3', F], {'A': H['typical'], 'B': H['typical']}),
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
    return '0700' <= time.strftime('%H%M') < '1200'  # the root's deadline of 2026-12-20: 07:00


def wait_quiet():
    """The probe once every condition holds; None if the flag is gone or 07:00 has come."""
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
    # run22.py, timing22.py and desk22.py write 'integration c22 ...'; the smoothness driver's withlock18.sh
    # 'integrate ...'.
    return owner_text.startswith(('integration c22', 'integrate '))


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
        for pat in ('*-integration-c22*.txt', '*-integrate.txt'):
            for t in QUEUE.glob(pat):
                t.unlink(missing_ok=True)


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
    # Anything started from this lane's c22 folders (the package's desktop and CLI, the desktop copies) or candidate
    # 21's package CLI (the timing cells' A arm); by path, nothing else (the installed Strehl is elsewhere).
    for q in psutil.process_iter(['pid', 'exe']):
        exe = (q.info.get('exe') or '').lower()
        if exe.startswith(str(C).lower() + '\\') or exe == C21.lower():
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
                why = '07:00'
            if why:
                kill_tree(p)
                break
            time.sleep(2)
        p.wait()
    return p.returncode, why


def ident_done(tag, started_ts):
    """(done, master) from the render's own stack.json written after started_ts."""
    j = C / 'work' / tag / 'stack.json'
    if not j.exists() or j.stat().st_mtime < started_ts:
        return False, None
    d = json.loads(j.read_text(encoding='utf-8'))
    ok = (d.get('master_sha256') and d.get('exit') == 0 and not d.get('stopped') and d.get('input_unchanged')
          and os.path.normcase(d.get('exe_used', '')) == os.path.normcase(C22))
    return bool(ok), d.get('master_sha256')


def desk_done(out, started_ts):
    j = out / 'result.json'
    if not j.exists() or j.stat().st_mtime < started_ts:
        return False, None
    d = json.loads(j.read_text(encoding='utf-8'))
    ok = d.get('master_sha256') and not d.get('stopped') and d.get('input_unchanged')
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


def timing_masters(out):
    """{arm: set of masters} over the cell's timed and warm-up renders that exited 0."""
    m = {}
    for line in (out / 'timing.jsonl').read_text(encoding='utf-8').splitlines():
        r = json.loads(line)
        if 'tag' in r and r.get('exit') == 0:
            m.setdefault(r['arm'], set()).add(r.get('master_sha256') or '-')
    return m


def main():
    if not QUIET.exists():
        print('no quiet.flag: runs only under the root\'s flag')
        return 3
    for exe in (C21, C22):
        if not os.path.exists(exe):
            print('missing build', exe)
            return 2
    UNITS_DIR.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    log('start: units %s; DESK_LINE_GB %s' % (' '.join(u[0] for u in UNITS), os.environ.get('DESK_LINE_GB', '10')))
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
        name, kind, cmd, want = todo[0]
        before = wait_quiet()
        if before is None:
            log('end: %s before %s; left: %s' % ('07:00' if past_three() else 'the quiet.flag is gone', name,
                                                 ' '.join(u[0] for u in todo)))
            return 1
        out = UNITS_DIR / name
        if out.exists():
            out.rename(UNITS_DIR / ('%s-incomplete-%s' % (name, time.strftime('%Y%m%d-%H%M%S'))))
        out.mkdir(parents=True)
        penv = env
        if kind == 'ident':
            batch = out / 'batch.txt'
            batch.write_text(cmd, encoding='utf-8')
            argv = PY + [str(SC / 'run22.py'), str(batch)]
            penv = dict(env, C21_UNDER_FLAG='1')
        elif kind == 'desk':
            argv = [a.replace('{out}', str(out / 'w')) for a in cmd]
            penv = dict(env, DESK_LINE_GB=os.environ.get('DESK_LINE_GB', '10'))
        else:
            argv = [a.replace('{out}', str(out)) for a in cmd]
            if kind == 'timing':
                argv = argv[:3] + ['--out', str(out)] + argv[3:]
                if name in ('typical-cold', 'typical-warm'):
                    penv = dict(env, C21_TIMING_LINE_GB='5')
        started, started_ts = time.strftime('%Y-%m-%d %H:%M:%S'), time.time()
        log('%s: start; %s' % (name, before['probe']))
        sampler = Sampler()
        try:
            rc, why = run_unit(argv, penv, C / ('night22-%s.log' % name))
        finally:
            memory = sampler.result()
            release_mine()
        after_line, i, w, avail = probe()
        cut = why
        if not why and (i < 60 or w):
            why = 'owner back (stopped by the unit itself; %s)' % after_line
        meta = dict(unit=name, exit=rc, stopped=why, before=before,
                    after=dict(probe=after_line, available_gb=avail, at=time.strftime('%Y-%m-%d %H:%M:%S')),
                    started=started, memory=memory, expected=want)
        if kind in ('ident', 'desk'):
            ok, master = ident_done(name, started_ts) if kind == 'ident' else desk_done(out / 'w', started_ts)
            ok = ok and not cut  # a whole render is evidence by itself, whatever came after it
            if ok:
                meta['master'] = master
                meta['auto_lifted'] = lifted_planes(name) if kind == 'ident' else None
                (out / 'DONE.json').write_text(json.dumps(meta, indent=1))
                log('%s: done (exit %d), master %s; %s; %s' % (name, rc, master[:16], after_line, memory))
                if not master.startswith(want):
                    log('IDENTITY FAILED: %s gives %s, expected %s: stopped for the root' % (name, master, want))
                    return 5
                log('%s: identity holds (%s); auto lifted %s' % (name, want[:16], meta['auto_lifted']))
                if name in LIFTED and (meta['auto_lifted'] or [None])[0] != LIFTED[name]:
                    log('LIFT COUNT FAILED: %s lifted %s planes, expected %d: stopped for the root'
                        % (name, meta['auto_lifted'], LIFTED[name]))
                    return 5
                continue
        elif cell_complete(kind, out) and not why and i >= 60 and w == 0:
            (out / 'DONE.json').write_text(json.dumps(meta, indent=1))
            log('%s: done (exit %d); %s; %s' % (name, rc, after_line, memory))
            if kind == 'timing':
                got = timing_masters(out)
                bad = {a: sorted(v) for a, v in got.items() if any(not m.startswith(want[a]) for m in v)}
                log('%s: masters %s' % (name, {a: sorted(x[:16] for x in v) for a, v in got.items()}))
                if bad or set(got) != set(want):
                    log('IDENTITY FAILED: %s masters %s, expected %s: stopped for the root' % (name, got, want))
                    return 5
            continue
        meta['why'] = 'cut (%s) or not complete by its own record; redone whole later (rules 54, 55)' % (why or 'exit')
        (out / 'INCOMPLETE.json').write_text(json.dumps(meta, indent=1))
        log('%s: INCOMPLETE (exit %d, %s); %s; %s' % (name, rc, why or 'not complete', after_line, memory))
        tail = (C / ('night22-%s.log' % name)).read_text(encoding='utf-8', errors='replace')[-4000:]
        stack_json = C / 'work' / name / 'stack.json'
        if stack_json.exists() and stack_json.stat().st_mtime >= started_ts:
            tail += json.loads(stack_json.read_text(encoding='utf-8')).get('stopped') or ''
        if not why and re.search(r'owner back|keyboard or mouse input|Wow\.exe|owner came', tail):
            log('%s: the unit stopped itself for the owner (its own log says so)' % name)
            continue
        if not why:
            log('%s failed by itself: held for the root; the other units go on' % name)
            held.add(name)


if __name__ == '__main__':
    sys.exit(main())
