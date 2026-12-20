"""Lane qf-rigsessions, session 1 (2026-12-20): the short rig acceptance of candidates 21 and 22, with the hold.

    python s1.py found               reads only: host, plugs, thermostat, the hold program's check, owner listings
    python s1.py timer               the lamp plug's own off timer: on for 60 s and fires; on for 30 s then off
    python s1.py deadman watch STALE HH:MM | now     the PC-side dead-man (end state below)
    python s1.py launch              the test desktop: a byte-equal scratch copy of candidate 22, the owner's own
                                     Capture settings (it reads them itself), scratch LOCALAPPDATA, library, output
    python s1.py up                  camera on and connected through the host; its plug timer armed
    python s1.py arm ROLE SECONDS    (re)arm a plug's own off timer while it is on
    python s1.py marks A B           focus to A, mark start; focus to B, mark end (lens inside 56,200..62,100)
    python s1.py ticket | lock | unlock   the render queue and gpu.lock
    python s1.py start SUBJECT       the plan's Start from the test desktop (preflight: lock, memory, dead-man)
    python s1.py watch SECONDS       one look-loop (at most 160 s): phase, holds, plugs; arms timers of plugs the host lit
    python s1.py heat                thermostat read, check, state file (mode and target only)
    python s1.py end                 the normal end state, in the root's order
    python s1.py move                this session's new capture folder on D: to the lane's scratch
    python s1.py after               owner listings after, against found

The thermostat is written by one route only: the installed heating-hold.py, through the product's hold or this
script's `release`. Never prints a key, an address or a credential. The owner's capture.json, holds.json, the
hold-programs folder and the receiver's folder are never opened here (bench.py, imported by rigx, reads the host's
key at run time as every rig session did; nothing of it is printed).
Env: STREHL_RIG_SCR (scratch), STREHL_RIG_KEEP (captures), DESK_EXE, DESK_SESSION.
"""
import ctypes
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[3]
RN = REPO / 'experiments' / 'frontier-impl-2026-12-10' / 'rig-night'
sys.path.insert(0, str(RN))
BASE = pathlib.Path('C:/strehl-scratch/impl/qf-rigsessions/s1')
os.environ.setdefault('STREHL_RIG_SCR', str(BASE / 's'))
os.environ.setdefault('STREHL_RIG_KEEP', str(BASE / 'caps'))
os.environ.setdefault('DESK_EXE', str(BASE / 'bin' / 'Strehl.exe'))
os.environ.setdefault('DESK_SESSION', str(BASE / 's' / 'desk' / 'T.json'))
S = pathlib.Path(os.environ['STREHL_RIG_SCR'])
S.mkdir(parents=True, exist_ok=True)

import nl  # noqa: E402
from nl import night, rigx  # noqa: E402
import day2  # noqa: E402
import desk  # noqa: E402

OWNER = pathlib.Path(os.environ['LOCALAPPDATA']) if 'qf-rigsessions' not in os.environ['LOCALAPPDATA'] else None
assert OWNER is not None, 'LOCALAPPDATA is a scratch one: run from the owner session environment'
OWNER_SETTINGS = OWNER / 'Strehl' / 'capture.json'      # passed to the desktop by path; never opened here
HOLDPROG = OWNER / 'strehl' / 'hold-programs' / 'heating-hold.py'
HOLDSTATE = HOLDPROG.with_name('heating-hold.state.json')
INSTALLED = OWNER / 'Programs' / 'Strehl'
LOCAL = BASE / 'local'
CAPS = pathlib.Path('D:/StrehlCaptures')
LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LANE = 'qf-rigsessions'
FOUND = S / 'found.json'
ASFOUND = S / 'as-found.json'
CONNECTED = S / 'found-connected.json'
LOG = S / 's1.log'
SAFE = (56200, 62100)


def say(*a):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    with LOG.open('a', encoding='utf-8') as f:
        f.write(line + '\n')
    print(line, flush=True)


# ---------------------------------------------------------------- reads
def thermo(note):
    r = nl.tread(note)
    return {'local': r['local'], 'exit': r['exit'], 'mode': r['mode'], 'target_c': r['target_c']}


def hold_program(op):
    """The installed program, as the product runs it (token empty). Exit code only; nothing of its output printed
    but the first line's presence."""
    env = dict(os.environ, STREHL_HOLD_TOKEN='')
    p = subprocess.run([sys.executable, '-I', '-B', str(HOLDPROG), op, ''], env=env, capture_output=True, text=True,
                       timeout=120)
    return p.returncode


def heat():
    return {'thermostat': thermo('heat'), 'check': hold_program('check'), 'state_file': HOLDSTATE.exists()}


def plug_raw(role, method, params=''):
    ip = day2.BENCH_ROLES[role]['ip']
    with urllib.request.urlopen('http://%s/rpc/%s%s' % (ip, method, params), timeout=6) as r:
        return json.load(r)


def plug(role, op='read', toggle_after=None):
    """The plug directly, checked by device id. op: read, off, on (with toggle_after: on and the plug's own timer)."""
    info = plug_raw(role, 'Shelly.GetDeviceInfo')
    if info.get('id') != day2.BENCH_ROLES[role]['id']:
        raise RuntimeError('the %s plug answered with another device id: not switched' % role)
    if op == 'off':
        plug_raw(role, 'Switch.Set', '?id=0&on=false')
        time.sleep(1.5)
    elif op == 'on':
        plug_raw(role, 'Switch.Set', '?id=0&on=true' + ('&toggle_after=%d' % toggle_after if toggle_after else ''))
        time.sleep(1.5)
    st = plug_raw(role, 'Switch.GetStatus', '?id=0')
    out = {'role': role, 'op': op, 'output': st.get('output'), 'watts': st.get('apower'),
           'timer_started_at': st.get('timer_started_at'), 'timer_duration': st.get('timer_duration'),
           'unix': round(time.time(), 1)}
    nl.event('plug-s1', **out)
    return out


def plugs():
    return {r: {k: v for k, v in plug(r).items() if k in ('output', 'watts', 'timer_duration')} for r in ('camera', 'light')}


def holds_brief(s):
    h = s.get('holds') or {}
    return {'active': [{k: a.get(k) for k in ('name', 'state', 'outcome', 'standing', 'ended', 'held_at_unix_ms',
                                               'settle_until_unix_ms', 'settled_at_unix_ms', 'released_at_unix_ms',
                                               'until_unix_ms', 'failure')}
                       for a in h.get('active') or []],
            'alerts': [{k: a.get(k) for k in ('name', 'message', 'unknown', 'info')} for a in h.get('alerts') or []]}


def plan_of(s):
    p = s.get('plan') or {}
    return {'start': p.get('start'), 'end': p.get('end'), 'step': p.get('step'), 'start_set': s.get('start_set'),
            'end_set': s.get('end_set'), 'highlight': p.get('highlight'),
            'subject_ref': (p.get('subject') or {}).get('reference_focus'), 'error_correction': s.get('error_correction'),
            'retakes_max': (s.get('retakes') or {}).get('max'), 'manage_stack': (s.get('power') or {}).get('manage_stack')}


def brief(s):
    b = rigx.brief(s)
    return {k: b.get(k) for k in ('phase', 'connected', 'busy', 'position', 'shots', 'iso', 'shutter', 'f', 'start', 'end',
                                  'step', 'sequence_id', 'camera_on', 'light_on', 'manage')} | {
        'message': (s.get('message') or '')[:140].encode('ascii', 'replace').decode(),
        'pending': (s.get('storage') or {}).get('pending_frames')}


def processes():
    ps = ('Get-CimInstance Win32_Process | Where-Object { $_.Name -match "strehl" } | '
          'ForEach-Object { "{0}`t{1}`t{2}" -f $_.ProcessId, $_.Name, ($_.CommandLine -replace ".*\\.exe.?\\s*","").Substring(0, [Math]::Min(40, ($_.CommandLine -replace ".*\\.exe.?\\s*","").Length)) }')
    r = subprocess.run(['pwsh', '-NoProfile', '-Command', ps], capture_output=True, text=True, timeout=60)
    return [x for x in r.stdout.splitlines() if x.strip()]


def receiver_running():
    return [p for p in processes() if '--capture-receiver' in p]


def mem_avail_gb():
    class M(ctypes.Structure):
        _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong),
                    ('ullAvailPhys', ctypes.c_ulonglong), ('ullTotalPageFile', ctypes.c_ulonglong),
                    ('ullAvailPageFile', ctypes.c_ulonglong), ('ullTotalVirtual', ctypes.c_ulonglong),
                    ('ullAvailVirtual', ctypes.c_ulonglong), ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
    m = M()
    m.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return round(m.ullAvailPhys / 1e9, 1)


def idle_probe():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        'C:/strehl-scratch/impl/root/idle.ps1'], capture_output=True, text=True, timeout=60)
    return r.stdout.strip().replace('\n', ' ')


def listing(root, skip_dirs=()):
    rows = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d.lower() not in skip_dirs]
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                st = os.stat(p)
                rows.append('%s\t%d\t%d' % (os.path.relpath(p, root), st.st_size, st.st_mtime_ns))
            except OSError as e:
                rows.append('%s\tERR %s' % (os.path.relpath(p, root), e))
    return sorted(rows)


def d_listing():
    return sorted('%s\t%s\t%d' % (e.name, 'dir' if e.is_dir() else e.stat().st_size, e.stat().st_mtime_ns)
                  for e in os.scandir(CAPS))


def owner_state():
    """Names, sizes and times only. The hold-programs folder is listed by name, size and time like the rest."""
    return {'strehl_folder': listing(OWNER / 'Strehl', skip_dirs=('warpmaps',)),
            'warpmaps_count': sum(len(f) for _, _, f in os.walk(OWNER / 'Strehl' / 'warpmaps')),
            'library': listing(LIB), 'captures': d_listing()}


def free_gb(drive):
    return round(shutil.disk_usage(drive).free / 1e9, 1)


# ---------------------------------------------------------------- found
def found():
    if FOUND.exists():
        raise SystemExit('found.json exists: not overwritten')
    s = rigx.state()
    FOUND.write_text(json.dumps(s, indent=1))          # scratch only: holds addresses in some fields, never committed
    t1 = thermo('found 1')
    chk = hold_program('check')
    t2 = thermo('found 2')
    o = owner_state()
    (S / 'owner-before.json').write_text(json.dumps(o, indent=1))
    out = {'local': time.strftime('%Y-%m-%d %H:%M:%S'), 'unix': time.time(), 'host': brief(s), 'plan': plan_of(s),
           'lens_restored': s.get('lens_restored'), 'holds': holds_brief(s), 'plugs': plugs(),
           'thermostat': [t1, t2], 'check': chk, 'state_file': HOLDSTATE.exists(),
           'owner': {'strehl_files': len(o['strehl_folder']), 'warpmaps_files': o['warpmaps_count'],
                     'library_files': len(o['library']), 'library_bytes': sum(int(r.split('\t')[1]) for r in o['library']
                                                                             if r.split('\t')[1].isdigit()),
                     'captures_entries': len(o['captures'])},
           'free_gb': {'C': free_gb('C:/'), 'D': free_gb('D:/')}, 'mem_avail_gb': mem_avail_gb(), 'idle': idle_probe(),
           'quiet_flag': (LOCKS / 'quiet.flag').exists(), 'processes': processes()}
    ASFOUND.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


# ---------------------------------------------------------------- the plug timer
def timer():
    assert deadman_armed(), 'arm the dead-man first'
    r = {'before': plug('light')}
    assert not r['before']['output'], 'the lamp plug is on: not tested'
    nl.beat('timer a')
    r['a_on'] = plug('light', 'on', toggle_after=60)
    t0 = time.time()
    reads = []
    while time.time() - t0 < 75:
        time.sleep(5)
        nl.beat('timer a wait')
        p = plug('light')
        reads.append([round(time.time() - t0), p['output'], p['watts']])
        if not p['output'] and time.time() - t0 > 50:
            break
    r['a_reads'] = reads
    r['a_after'] = plug('light')
    if r['a_after']['output']:
        r['a_cut'] = plug('light', 'off')
        r['verdict'] = 'TIMER DID NOT FIRE'
        print(json.dumps(r, indent=1))
        return
    # b: a host-like off before the timer runs out must leave the plug off (the timer never turns a plug on)
    nl.beat('timer b')
    r['b_on'] = plug('light', 'on', toggle_after=30)
    r['b_off'] = plug('light', 'off')
    t0 = time.time()
    while time.time() - t0 < 40:
        time.sleep(5)
        nl.beat('timer b wait')
    r['b_after'] = plug('light')
    if r['b_after']['output']:
        r['b_cut'] = plug('light', 'off')
    r['verdict'] = ('timer fired, and a plug switched off before its timer stays off'
                    if not r['a_after']['output'] and not r['b_after']['output'] else 'FAILED')
    print(json.dumps(r, indent=1))


def arm(role, seconds):
    p = plug(role)
    if not p['output']:
        return {'role': role, 'skipped': 'plug is off: nothing to arm', 'read': p}
    return plug(role, 'on', toggle_after=int(seconds))


# ---------------------------------------------------------------- dead-man
def deadman_armed():
    p = S / 's1deadman.pid'
    return p.exists() and alive(int(p.read_text())) and 'armed' in (S / 's1deadman.log').read_text()


def alive(pid):
    if not pid:
        return False
    r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True)
    return str(pid) in r.stdout


def desk_pid():
    try:
        return json.loads(pathlib.Path(os.environ['DESK_SESSION']).read_text())['pid']
    except (OSError, ValueError, KeyError):
        return None


def stop_capture():
    """Stop a running capture at once, then wait for its downloads (at most 10 min)."""
    s = rigx.state()
    sent = False
    if s['phase'] in ('capturing', 'paused', 'settling', 'warming') or ((s.get('holds') or {}).get('active') and s['busy']):
        try:
            rigx.cmd('stop')
            sent = True
        except Exception as e:  # noqa: BLE001
            sent = repr(e)[:120]
    t0 = time.time()
    while time.time() - t0 < 600:
        s = rigx.state()
        if not s['busy'] and not (s.get('storage') or {}).get('pending_frames') and \
                s['phase'] not in ('capturing', 'paused', 'scanning'):
            break
        time.sleep(5)
    return {'stop_sent': sent, 'phase': s['phase'], 'waited_s': round(time.time() - t0)}


def close_desktop():
    pid = desk_pid()
    if not pid or not alive(pid):
        return {'desktop': 'not running', 'pid': pid}
    rc, j, o, e = desk.run(['shutdown'])
    for _ in range(45):
        if not alive(pid):
            return {'desktop': 'closed', 'pid': pid, 'exit': rc}
        time.sleep(1)
    subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
    time.sleep(2)
    return {'desktop': 'killed by pid (shutdown did not end it in 45 s)', 'pid': pid, 'alive': alive(pid)}


def release_confirmed(tries=15, every=20):
    """`release` through the installed program until it exits 0 and `check` reads 1. Nothing else writes."""
    rows = []
    for i in range(tries):
        rc = hold_program('release')
        ck = hold_program('check')
        rows.append([time.strftime('%H:%M:%S'), rc, ck])
        if rc == 0 and ck == 1:
            return {'released': True, 'calls': rows, 'state_file': HOLDSTATE.exists(), 'thermostat': thermo('released')}
        time.sleep(every)
    return {'released': False, 'calls': rows, 'state_file': HOLDSTATE.exists(), 'thermostat': thermo('not released')}


def lamp_off():
    out = {}
    try:
        s = rigx.state()
        if (s['power']['light'] or {}).get('on'):
            rigx.cmd('power', device='light', on=False)
            rigx.wait(lambda a: not a['busy'] and not (a['power']['light'] or {}).get('on'), 60)
            out['host'] = 'off'
    except Exception as e:  # noqa: BLE001
        out['host_failed'] = repr(e)[:160]
    p = plug('light')
    if p['output']:
        p = plug('light', 'off')
        out['cut_directly'] = True
    out['plug'] = {k: p[k] for k in ('output', 'watts')}
    return out


def camera_off():
    out = {}
    try:
        s = rigx.state()
        if s['connected'] and s['phase'] != 'fault' and (s['power']['camera'] or {}).get('on'):
            rigx.cmd('power', device='camera', on=False)
            rigx.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 150)
            out['host'] = 'off'
    except Exception as e:  # noqa: BLE001
        out['host_failed'] = repr(e)[:160]
    p = plug('camera')
    if p['output']:
        p = plug('camera', 'off')
        out['cut_directly'] = True
    out['plug'] = {k: p[k] for k in ('output', 'watts')}
    return out


def holds_read():
    return holds_brief(rigx.state())


def deadman_end(who):
    def step(name, fn):
        try:
            r = fn()
            say(who, 'OK', name, json.dumps(r, default=str)[:900] if r is not None else '')
            return r
        except Exception:  # noqa: BLE001
            say(who, 'FAILED', name, traceback.format_exc().replace('\n', ' | ')[-1200:])
            return None
    say(who, 'end state begins')
    step('capture stopped', stop_capture)
    step('desktop closed', close_desktop)
    step('heating released through the program', release_confirmed)
    step('lamp off', lamp_off)
    step('camera off', camera_off)
    step('final plugs', plugs)
    step('holds', holds_read)
    step('final thermostat', lambda: thermo('deadman final'))
    say(who, 'end state ends')


def age():
    for _ in range(3):
        if not nl.HEARTBEAT.exists():
            return float('inf')
        try:
            return time.time() - int(nl.HEARTBEAT.read_text().split()[0]) / 1000.0
        except (OSError, ValueError, IndexError):
            time.sleep(1)
    return 0.0


def deadman(args):
    global LOG
    LOG = S / 's1deadman.log'
    if args[0] == 'now':
        deadman_end('deadman-now')
        return
    stale = float(args[1])
    hh, mm = map(int, args[2].split(':'))
    t = time.localtime()
    due = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hh, mm, 0, 0, 0, -1))
    if due <= time.time():
        due += 86400
    (S / 's1deadman.pid').write_text(str(os.getpid()))
    say('armed: pid', os.getpid(), 'stale after', stale, 's; deadline', time.strftime('%Y-%m-%d %H:%M', time.localtime(due)))
    while True:
        a = age()
        if a > stale:
            say('FIRING: heartbeat age %.0f s' % a)
            break
        if time.time() >= due:
            say('FIRING: deadline')
            break
        time.sleep(5)
    deadman_end('deadman')


# ---------------------------------------------------------------- desktop
def sha(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def launch():
    exe = pathlib.Path(os.environ['DESK_EXE'])
    assert str(exe).lower().startswith('c:\\strehl-scratch\\impl\\qf-rigsessions'), exe
    assert sha(exe) == sha(INSTALLED / 'Strehl.exe'), 'scratch Strehl.exe differs from the installed candidate'
    assert sha(exe.with_name('strehl-cli.exe')) == sha(INSTALLED / 'strehl-cli.exe'), 'scratch strehl-cli.exe differs'
    assert deadman_armed(), 'arm the dead-man first'
    for d in (S / 'desk', S / 'out', LOCAL):
        d.mkdir(parents=True, exist_ok=True)
    sess = pathlib.Path(os.environ['DESK_SESSION'])
    sess.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    env['LOCALAPPDATA'] = str(LOCAL)
    env.update(STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
    r = subprocess.run([sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', str(exe),
                        '--session-file', str(sess), 'launch', '--capture', '--capture-settings', str(OWNER_SETTINGS),
                        '--output-dir', str(S / 'out'), '--catalog', str(S / 'desk' / 'projects-T.json')],
                       capture_output=True, text=True, env=env)
    say('launch exit', r.returncode, (r.stdout.strip().splitlines() or [''])[-1][:300], r.stderr[-300:],
        'pid', desk_pid(), 'exe sha256', sha(exe)[:8])


# ---------------------------------------------------------------- camera and plan
def up():
    assert deadman_armed(), 'the dead-man is not armed: the camera is not powered'
    nl.beat('up')
    s = rigx.state()
    say('up: before', json.dumps(brief(s)))
    if not (s['power']['camera'] or {}).get('on'):
        rigx.cmd('power', device='camera', on=True)
    time.sleep(2)
    s = rigx.wait(lambda a: not a['busy'], 180)
    nl.beat('up')
    if not s['connected']:
        rigx.cmd('connect')
        s = rigx.wait(lambda a: a['connected'] and not a['busy'], 180)
    s = rigx.wait(lambda a: a.get('connected') and not a['busy'] and (a.get('exposure') or {}).get('f_number'), 120)
    if not CONNECTED.exists():
        CONNECTED.write_text(json.dumps(s, indent=1))
    say('up: connected', json.dumps(brief(s)), 'lens_restored', json.dumps(s.get('lens_restored')))
    say('up: camera timer', json.dumps(arm('camera', 2700)))


def marks(a, b):
    a, b = int(a), int(b)
    assert SAFE[0] <= a <= SAFE[1] and SAFE[0] <= b <= SAFE[1], 'outside the safe range'
    for target, is_start in ((a, True), (b, False)):
        nl.beat('marks')
        rigx.settled()
        rigx.cmd('focus', target=target)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == target, 120)
        rigx.cmd('mark', start=is_start)
        rigx.idle()
    s = rigx.state()
    say('marks', json.dumps(plan_of(s)), 'position', s.get('position'))


# ---------------------------------------------------------------- queue and lock
def ticket():
    q = LOCKS / 'queue'
    name = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()) + '-' + LANE + '.txt'
    (q / name).write_text(LANE + ' rig session 1 render\n')
    say('ticket', name)


def queue_head():
    q = sorted(p.name for p in (LOCKS / 'queue').iterdir())
    return q[0] if q else None, q


def lock():
    head, q = queue_head()
    mine = [n for n in q if n.endswith('-' + LANE + '.txt')]
    if not mine:
        print('no ticket')
        return
    if head != mine[0] or (LOCKS / 'gpu.lock').exists():
        owner = (LOCKS / 'gpu.lock' / 'owner.txt')
        print('wait: head', head, 'position', q.index(mine[0]) + 1, 'of', len(q), 'lock held by',
              owner.read_text().strip()[:60] if owner.exists() else ('none' if not (LOCKS / 'gpu.lock').exists() else '?'))
        return
    try:
        (LOCKS / 'gpu.lock').mkdir()
    except FileExistsError:
        print('lock taken meanwhile')
        return
    (LOCKS / 'gpu.lock' / 'owner.txt').write_text(LANE + ' ' + time.strftime('%Y-%m-%d %H:%M:%S') + '\n')
    (LOCKS / 'queue' / mine[0]).unlink()
    say('LOCK TAKEN', 'mem', mem_avail_gb(), 'GB', idle_probe())


def waitlock():
    """At most 155 s: beat, and take the lock when this lane's ticket is first and the lock is free. One line out."""
    t0 = time.time()
    while time.time() - t0 < 110:
        nl.beat('queue')
        o = LOCKS / 'gpu.lock' / 'owner.txt'
        if o.exists() and o.read_text().startswith(LANE):
            print('LOCK OURS')
            return
        head, q = queue_head()
        mine = [n for n in q if n.endswith('-' + LANE + '.txt')]
        if mine and head == mine[0] and not (LOCKS / 'gpu.lock').exists():
            lock()
            continue
        time.sleep(30)
    head, q = queue_head()
    mine = [n for n in q if n.endswith('-' + LANE + '.txt')]
    owner = LOCKS / 'gpu.lock' / 'owner.txt'
    print(time.strftime('%H:%M:%S'), 'waiting: position', (q.index(mine[0]) + 1) if mine else None, 'of', len(q),
          'lock', owner.read_text().strip()[:50] if owner.exists() else 'free', 'mem', mem_avail_gb())


def unlock():
    o = LOCKS / 'gpu.lock' / 'owner.txt'
    if o.exists() and o.read_text().startswith(LANE):
        o.unlink()
        (LOCKS / 'gpu.lock').rmdir()
        say('LOCK RELEASED')
    else:
        print('not ours: left')


# ---------------------------------------------------------------- start and watch
def start(subject):
    o = LOCKS / 'gpu.lock' / 'owner.txt'
    assert o.exists() and o.read_text().startswith(LANE), 'the lock is not ours'
    assert deadman_armed(), 'the dead-man is not armed'
    m = mem_avail_gb()
    assert m >= 27, 'available memory %.1f GB under 27' % m
    assert not (LOCKS / 'quiet.flag').exists(), 'quiet flag'
    h = heat()
    assert h['check'] == 1 and not h['state_file'], h
    s = rigx.state()
    say('start: before', json.dumps(brief(s)), json.dumps(plan_of(s)), 'mem', m, json.dumps(h))
    rc, r, err = desk.op('start_capture', subject=subject)
    say('start_capture exit', rc, (json.dumps(r) if not isinstance(r, str) else r)[:1200], err[-400:])


def watch(seconds):
    t0 = time.time()
    last = None
    while time.time() - t0 < min(float(seconds), 160):
        nl.beat('watch')
        try:
            s = rigx.state()
            b = brief(s)
            hb = holds_brief(s)
            key = json.dumps([b['phase'], b['camera_on'], bool(b['light_on']), hb, b['message'][:18]])
            if key != last:
                say('watch', json.dumps(b), json.dumps(hb))
                last = key
            for role, on in (('camera', b['camera_on']), ('light', b['light_on'])):
                if on and b['phase'] not in ('idle', 'complete', 'stopped', 'fault', 'disconnected'):
                    p = plug(role)
                    if p['output'] and not p['timer_duration']:
                        say('timer armed', json.dumps(arm(role, 2700)))
        except Exception as e:  # noqa: BLE001
            say('watch ERR', repr(e)[:200])
        time.sleep(8)
    print('mem', mem_avail_gb(), 'desk alive', alive(desk_pid()))


# ---------------------------------------------------------------- end
def camera_as_found():
    s = rigx.state()
    if not s['connected']:
        return {'skipped': 'camera not connected', 'last_known': {k: brief(s)[k] for k in ('iso', 'shutter', 'f', 'shots')}}
    c = json.loads(CONNECTED.read_text())
    e = c.get('exposure') or {}
    rigx.set_aperture(e.get('f_number'))
    rigx.set_exposure(e.get('iso'), e.get('shutter'))
    rigx.set_shots(c.get('shots_per_plane') or 4)
    rigx.settled()
    lf = (json.loads(FOUND.read_text()).get('lens_restored') or {}).get('to') or c.get('position')
    if lf:
        rigx.cmd('focus', target=lf)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == lf, 200)
    s = rigx.state()
    e2 = s.get('exposure') or {}
    return {'iso': e2.get('iso'), 'shutter': e2.get('shutter'), 'f_number': e2.get('f_number'),
            'shots': s.get('shots_per_plane'), 'position': s.get('position'),
            'equal': (e2.get('iso'), e2.get('shutter'), e2.get('f_number'), s.get('shots_per_plane'), s.get('position'))
            == (e.get('iso'), e.get('shutter'), e.get('f_number'), c.get('shots_per_plane'), lf)}


def end():
    def step(name, fn):
        try:
            r = fn()
            say('end', 'OK', name, json.dumps(r, default=str)[:900] if r is not None else '')
            return r
        except Exception:  # noqa: BLE001
            say('end', 'FAILED', name, traceback.format_exc().replace('\n', ' | ')[-1200:])
            return None
    nl.beat('end')
    step('capture stopped', stop_capture)
    nl.beat('end')
    step('release confirmed', release_confirmed)
    t1 = step('thermostat 1', lambda: thermo('end 1'))
    nl.beat('end')
    time.sleep(60)
    nl.beat('end')
    t2 = step('thermostat 2 (60 s later)', lambda: thermo('end 2'))
    f = json.loads(ASFOUND.read_text())['thermostat'][0]
    say('end', 'thermostat equal to found:', bool(t1 and t2) and all(
        (t['mode'], t['target_c']) == (f['mode'], f['target_c']) for t in (t1, t2)))
    step('camera as found', camera_as_found)
    nl.beat('end')
    step('lamp off', lamp_off)
    step('camera off', camera_off)
    step('both plugs', plugs)
    step('holds', holds_read)


def move():
    before = set(x.split('\t')[0] for x in json.loads((S / 'owner-before.json').read_text())['captures'])
    t_found = json.loads(ASFOUND.read_text())['unix']
    s = rigx.state()
    assert not s['busy'] and s['phase'] not in ('capturing', 'paused') and not (s.get('storage') or {}).get('pending_frames')
    assert not alive(desk_pid()), 'close the test desktop first'
    dest = pathlib.Path(os.environ['STREHL_RIG_KEEP'])
    dest.mkdir(parents=True, exist_ok=True)
    for e in sorted(os.scandir(CAPS), key=lambda x: x.name):
        if e.name in before:
            continue
        p = pathlib.Path(e.path)
        man = p / 'manifest.json'
        started = json.loads(man.read_text())['started_unix_ms'] / 1000 if man.exists() else None
        if not e.is_dir() or started is None or started < t_found - 5:
            say('move LEFT (not this session\'s run):', e.name, started)
            continue
        files = [f for f in p.rglob('*') if f.is_file()]
        n, b = len(files), sum(f.stat().st_size for f in files)
        shutil.move(str(p), str(dest / e.name))
        files2 = [f for f in (dest / e.name).rglob('*') if f.is_file()]
        say('move', e.name, 'files', n, '->', len(files2), 'bytes', b, '->', sum(f.stat().st_size for f in files2),
            'gone from D:', not p.exists())


def after():
    a = owner_state()
    (S / 'owner-after.json').write_text(json.dumps(a, indent=1))
    b = json.loads((S / 'owner-before.json').read_text())
    out = {}
    for k in ('strehl_folder', 'library', 'captures'):
        out[k] = {'only_before': sorted(set(b[k]) - set(a[k])), 'only_after': sorted(set(a[k]) - set(b[k]))}
    out['warpmaps_count'] = [b['warpmaps_count'], a['warpmaps_count']]
    out['receiver'] = receiver_running()
    out['processes'] = processes()
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    op, a = sys.argv[1], sys.argv[2:]
    {'found': found, 'timer': timer, 'launch': launch, 'up': up, 'ticket': ticket, 'lock': lock, 'unlock': unlock,
     'waitlock': waitlock, 'end': end, 'move': move, 'after': after}.get(op, lambda: None)()
    if op == 'deadman':
        deadman(a)
    elif op == 'arm':
        print(json.dumps(arm(a[0], a[1])))
    elif op == 'marks':
        marks(a[0], a[1])
    elif op == 'start':
        start(' '.join(a))
    elif op == 'watch':
        watch(a[0])
    elif op == 'heat':
        print(json.dumps(heat()))
    elif op == 'beat':
        nl.beat(' '.join(a) or 'manual')
