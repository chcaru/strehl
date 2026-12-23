"""The jewel beetle's rig night: the session driver. Everything goes through the test desktop's control interface.

    python jav.py found                 reads only: plugs, setting, hold check, listings, disk, processes, lens memory
    python jav.py launch [works|blocked]   the headless test desktop (the installed candidate's package, scratch folders);
                                        blocked: its cache folder is a file, so neither its checker nor a stack starts
    python jav.py shut | kill           ask it to close | end it by its pid (before it can stack a finished pass)
    python jav.py up-dark               camera on and connected, managed power off, the lamp's plug read off
    python jav.py dark NAME             eight four-shot groups, 6 and 25 s in turn, the lamp off before and after
    python jav.py leave-lens POSITION   the restore leaves the lens there, not where it was found (the root's word)
    python jav.py host                  the host's state as found, read through the desktop (kept once)
    python jav.py arm YYYY-mm-ddTHH:MM  start deadman.py detached (heartbeat limit 360 s; it rolls the plugs' timers)
    python jav.py prove-timer           the lamp's plug alone: setting a timer again does not interrupt it, and it is a one-off
    python jav.py up                    camera and lamp on, connected, managed power on
    python jav.py expose ISO SHUTTER_CODE F_CODE SHOTS
    python jav.py shots NAME POS[,POS..] [CODE[,CODE..]]   four-shot test groups, one run each (every position at every
                                        shutter), lamp and camera left on
    python jav.py hold-switch on|off|as-found   the host's tick for the Heating hold. Its state as found is written to
                                        heating-tick.json before it is first changed
    python jav.py calibrate | accept | whole-travel
    python jav.py stand | release       the Heating hold, through the product
    python jav.py plan START END STEP HIGHLIGHT_JSON|none
    python jav.py pass NAME YYYY-mm-ddTHH:MM   Start, watch to the end (stopped at that time), check the folder
    python jav.py recover               reconnect after a fault, frames in flight collected, lamp on
    python jav.py snap [PATH ...]       parts of the snapshot
    python jav.py end                   the restore, with read-backs
    python jav.py after                 listings against `found`
    python jav.py beat [MINUTES]        one heartbeat, or one every 20 s for that long (at most 40)

Env: JAV_BASE (scratch of this session), JAV_WORLD (rehearsal only, see world.py), JAV_EXE (the scratch copy of
Strehl.exe). The owner's Capture settings are passed to the desktop by path and never opened here. Prints no key, no
address and no thermostat target (only whether it equals what was found).
"""
import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import uuid

sys.dont_write_bytecode = True
import deadman as dm  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE, WORLD, OWNER = dm.BASE, dm.WORLD, dm.OWNER
EXE = pathlib.Path(os.environ.get('JAV_EXE', 'C:/strehl-scratch/impl/qf-sternocera/bin24/Strehl.exe'))
PACKAGE = pathlib.Path('C:/strehl-scratch/impl/qf-c24/package/c24/Strehl.exe')
SETTINGS = pathlib.Path(WORLD['settings']) if WORLD else OWNER / 'Strehl' / 'capture.json'
CAPS = SETTINGS.parents[1] / 'journal' if WORLD else pathlib.Path('C:/strehl-scratch/impl/rig/caps/javanica')
MEMORY = SETTINGS.with_name('capture-lens-memory.json')
SESSION = BASE / 'desk' / 'session.json'
CTL = [sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', str(EXE), '--session-file', str(SESSION),
       '--timeout', '60']
DONE = ('complete', 'stopped', 'fault', 'disconnected', 'idle', 'ready')


def beat(minutes='0'):
    end_ = time.time() + min(float(minutes), 40) * 60
    while time.time() < end_:
        dm.HEART.write_text(time.strftime('%H:%M:%S'))
        time.sleep(20)
    dm.HEART.write_text(time.strftime('%H:%M:%S'))


def say(*a):
    line = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a)
    with (BASE / 'jav.log').open('a', encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%d ') + line + '\n')
    print(line.encode('ascii', 'replace').decode(), flush=True)


def keep(name, value):
    p = BASE / (name + '.json')
    if p.exists():
        p = BASE / ('%s-%s.json' % (name, time.strftime('%H%M%S')))
    p.write_text(json.dumps(value, indent=1))
    return p


def kept(name):
    return json.loads((BASE / (name + '.json')).read_text())


def when(text):
    return time.mktime(time.strptime(text, '%Y-%m-%dT%H:%M'))


# ------------------------------------------------------------------ the desktop
def ctl(args, stdin=None):
    p = subprocess.run(CTL + args, capture_output=True, text=True, input=stdin, cwd=str(REPO))
    try:
        j = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        j = None
    return p.returncode, j, (p.stderr or p.stdout).strip()[-600:]


def find(d, key, depth=4):
    """The first dictionary under `d` that has `key`."""
    if isinstance(d, dict):
        if key in d:
            return d
        if depth:
            for v in d.values():
                r = find(v, key, depth - 1)
                if r is not None:
                    return r
    return None


def snapshot():
    for _ in range(5):
        rc, j, err = ctl(['snapshot'])
        if rc == 0 and j:
            return find(j, 'revision')['revision'], find(j, 'capture')['capture']
        time.sleep(1)
    raise RuntimeError('snapshot: %s' % err)


def capture():
    return snapshot()[1]


def state():
    """The host's state as the desktop last read it, only when the desktop says it is fresh."""
    for _ in range(40):
        c = capture()
        if c.get('online') and c.get('state'):
            return c['state']
        time.sleep(0.5)
    raise RuntimeError('the host is not answering the desktop: %s' % c.get('connection_error'))


def call(operation, **fields):
    for _ in range(6):
        rev, _c = snapshot()
        rc, j, err = ctl(['call', '--request', '-'],
                         json.dumps({'expected_revision': rev, 'command': {'operation': operation, **fields}}))
        if rc == 0:
            return j
        if 'evision' not in err:
            break
        time.sleep(0.3)
    raise RuntimeError('%s: %s' % (operation, err))


def cmd(op, tries=4, **fields):
    """One host command, with fresh revisions; sent again only when the answer is a changed revision."""
    e = None
    for _ in range(tries):
        s = state()
        call('capture_command', request={
            'id': uuid.uuid4().hex, 'camera_revision': s['camera_revision'], 'plan_revision': s['plan_revision'],
            'sequence_id': s['sequence_id'], 'command': dict(op=op, **fields)})
        t0 = time.time()
        while time.time() - t0 < 40:
            c = capture()
            if not c.get('pending') and not c.get('queued_requests'):
                break
            time.sleep(0.2)
        e = c.get('command_error')
        if not e:
            return c['state']
        if 'hanged' not in e and 'revision' not in e:
            break
        time.sleep(0.5)
    raise RuntimeError('%s refused: %s' % (op, e))


def wait(pred, limit, what=''):
    t0 = time.time()
    while time.time() - t0 < limit:
        beat()
        s = state()
        if pred(s):
            return s
        time.sleep(0.6)
    raise RuntimeError('timed out after %d s: %s; phase %s, %s' % (limit, what, s['phase'], s.get('message')))


def still(limit=120):
    return wait(lambda s: not s['busy'], limit, 'busy')


def power(s, role):
    return bool(((s.get('power') or {}).get(role) or {}).get('on'))


def brief(s):
    e = s.get('exposure') or {}
    return {'phase': s['phase'], 'busy': s['busy'], 'connected': s['connected'], 'position': s.get('position'),
            'iso': e.get('iso'), 'shutter': e.get('shutter'), 'f': e.get('f_number'), 'shots': s.get('shots_per_plane'),
            'camera_on': power(s, 'camera'), 'light_on': power(s, 'light'),
            'watts': ((s.get('power') or {}).get('light') or {}).get('watts'),
            'managed': (s.get('power') or {}).get('manage_stack'), 'completed': s.get('completed'),
            'total': s.get('total'), 'pending': (s.get('storage') or {}).get('pending_frames'),
            'message': (s.get('message') or '')[:150]}


def plan_of(s):
    p = s.get('plan') or {}
    ticks = {e.get('name'): e.get('enabled') for e in (s.get('holds') or {}).get('entries') or []}
    return {k: p.get(k) for k in ('start', 'end', 'step', 'settle_ms', 'approach', 'capture_timeout_s', 'subject',
                                  'highlight')} | {
        'start_set': s.get('start_set'), 'end_set': s.get('end_set'), 'error_correction': s.get('error_correction'),
        'max_retakes': (s.get('retakes') or {}).get('max'), 'managed': (s.get('power') or {}).get('manage_stack'),
        'heating_tick': ticks.get('Heating')}


def holds(s):
    return [{k: a.get(k) for k in ('name', 'state', 'standing', 'outcome', 'held_at_unix_ms', 'settle_until_unix_ms',
                                   'until_unix_ms', 'failure')} for a in (s.get('holds') or {}).get('active') or []
            if a.get('state') != 'released']


# ------------------------------------------------------------------ reads outside the desktop
def thermostat():
    """(mode, target): the installed program's own read. Never printed."""
    if WORLD:
        try:
            v = pathlib.Path(WORLD['thermostat']).read_text().strip()
        except FileNotFoundError:
            v = 'running'
        return ['held' if v == 'held' else 'running', None]
    spec = importlib.util.spec_from_file_location('heating_hold', dm.HOLDPROG)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for _ in range(3):
        p, why = m.read_pair()
        if p:
            return list(p)
        time.sleep(5)
    raise RuntimeError('the thermostat did not answer: %s' % why)


def same_setting(a, b):
    return a[0] == b[0] and (a[1] == b[1] or (None not in (a[1], b[1]) and abs(a[1] - b[1]) < 0.3))


def listing(root):
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d.lower() != 'warpmaps']
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                st = os.stat(p)
                out.append([os.path.relpath(p, root), st.st_size, st.st_mtime_ns])
            except OSError:
                pass
    return sorted(out)


def owner_listing():
    if WORLD:
        return {'settings': listing(SETTINGS.parent)}
    return {'settings': listing(OWNER / 'Strehl'), 'library': listing('C:/Users/chris/Pictures/Strehl')}


def d_names():
    """Folder names only, to tell a new one from an old one."""
    return [] if WORLD else sorted(e.name for e in os.scandir('D:/StrehlCaptures'))


def processes():
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^strehl' } | "
          "ForEach-Object { '{0} {1} {2}' -f $_.ProcessId, $_.Name, $(if ($_.CommandLine -match 'capture-receiver') "
          "{'receiver'} elseif ($_.CommandLine -match 'headless') {'headless'} else {'other'}) }")
    r = subprocess.run(['pwsh', '-NoProfile', '-Command', ps], capture_output=True, text=True)
    return [x for x in r.stdout.splitlines() if x.strip()]


def idle():
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                           'C:/strehl-scratch/impl/root/idle.ps1'], capture_output=True, text=True).stdout.strip()


def free(drive='C:/'):
    return round(shutil.disk_usage(drive).free / 1e9, 1)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def alive(pid):
    r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True)
    return str(pid) in r.stdout


def guarded():
    p = BASE / 'deadman.pid'
    if not (p.exists() and alive(int(p.read_text())) and 'FIRING' not in dm.LOG.read_text()):
        raise SystemExit('the dead-man is not armed')


def busy_plugs(on):
    """While the host itself asks the plugs, the dead-man leaves their timers alone (5 minutes at most). Taken away at the
    end of every command, also of one that fails."""
    p = BASE / 'plugs-busy'
    p.write_text('') if on else p.unlink(missing_ok=True)


# ------------------------------------------------------------------ the commands
def found():
    if (BASE / 'found.json').exists():
        raise SystemExit('found.json is there already: not read over')
    t = [thermostat()]
    f = {'at': time.time(), 'idle': idle(), 'plugs': {r: dm.plug(r) for r in ('camera', 'light')},
         'plug_settings': {r: dm.plug_settings(r) for r in ('camera', 'light')},
         'check': dm.hold_program('check'), 'processes': processes(), 'free_c': free(), 'free_d': free('D:/'),
         'owner': owner_listing(), 'd_names': d_names()}
    memory = None
    if MEMORY.exists():
        shutil.copy2(MEMORY, BASE / 'lens-memory-found.json')
        st = MEMORY.stat()
        memory = {'bytes': st.st_size, 'mtime': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.st_mtime)),
                  'kept_survey': json.loads(MEMORY.read_text()).get('kept_survey')}
    f['lens_memory'] = memory
    f['thermostat'] = t + [thermostat()]
    keep('found', f)
    say('found:', f['idle'], '| plugs', json.dumps({r: [p['output'], p['watts'], p['timer_duration']]
                                                      for r, p in f['plugs'].items()}),
        '| hold check', f['check'], '| setting read twice alike:', same_setting(*f['thermostat']),
        '| free C/D', f['free_c'], f['free_d'], '| lens memory', json.dumps(memory), '|', f['processes'])


def launch(cache='blocked'):
    assert sha(EXE) == sha(PACKAGE), 'the scratch copy is not the packaged candidate'
    local = BASE / ('local-' + {'works': 'works', 'blocked': 'blocked'}[cache])
    for d in ('desk', 'out', 'cache'):
        (BASE / d).mkdir(exist_ok=True)
    (local / 'strehl').mkdir(parents=True, exist_ok=True)
    if cache == 'blocked':
        (local / 'strehl' / 'warpmaps').write_text('a file on purpose: keeps the test desktop from stacking')
    SESSION.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'JAV_'))}
    env.update(LOCALAPPDATA=str(local), STREHL_CACHE_DIR=str(BASE / 'cache'), STREHL_DECODE_THREADS='4',
               STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
    r = subprocess.run(CTL + ['launch', '--capture', '--capture-settings', str(SETTINGS), '--output-dir', str(BASE / 'out'),
                              '--catalog', str(BASE / 'desk' / 'projects.json')], capture_output=True, text=True, env=env)
    say('launch exit', r.returncode, r.stderr[-300:], 'pid', json.loads(SESSION.read_text())['pid'])


def shut():
    pid = json.loads(SESSION.read_text())['pid']
    rc, _, _ = ctl(['shutdown'])
    for _ in range(45):
        if not alive(pid):
            return 'closed, exit of the request %s' % rc
        time.sleep(1)
    subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
    return 'not closed in 45 s: stopped by its pid; alive: %s' % alive(pid)


def kill():
    pid = json.loads(SESSION.read_text())['pid']
    ok = dm.close_desktop()
    say('desktop', pid, 'ended by its pid:', ok)
    beat()
    time.sleep(16)                              # no new desktop within 15 s of another's last call


def host():
    s = state()
    time.sleep(3)
    c = capture()
    if not (BASE / 'host-found.json').exists():
        keep('host-found', s)
        keep('plan-found', plan_of(s))
    r = c.get('receiver') or {}
    say('host', json.dumps(brief(s)), '| holds', json.dumps(holds(s)), '| plan', json.dumps(
        {k: v for k, v in plan_of(s).items() if k != 'subject'}), '| lens_restored', json.dumps(s.get('lens_restored')))
    say('receiver', json.dumps({k: v for k, v in r.items() if k in ('ok', 'folder', 'free_bytes', 'compress_raw')}),
        'keys', sorted(r), c.get('receiver_error'))


def arm(due):
    if when(due) <= time.time():
        raise SystemExit('that time is past')
    beat()
    p = subprocess.Popen([sys.executable, '-B', '-u', str(HERE / 'deadman.py'), 'watch', os.environ.get('JAV_STALE', '360'),
                          due], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(BASE / 'deadman.err', 'a'),
                         close_fds=True, creationflags=0x00000008 | 0x00000200)
    time.sleep(3)
    guarded()
    say('dead-man armed, pid', p.pid, 'deadline', due)


def prove_timer():
    """On the lamp's plug, before the camera is powered. The lamp is lit here directly, always with a timer."""
    guarded()
    (BASE / 'no-roll').write_text('')
    try:
        assert not dm.plug('light')['output'], 'the lamp is on already'
        s0 = dm.plug_settings('light')
        dm.plug_raw('light', 'Switch.Set', '?id=0&on=true&toggle_after=120')
        w = []
        for i in range(24):                 # 20 s lit; then the timer set again while the watts are read about twice a second
            if i == 12:
                again = dm.plug_raw('light', 'Switch.Set', '?id=0&on=true&toggle_after=40')
                t1 = time.time()
            p = dm.plug_raw('light', 'Switch.GetStatus', '?id=0')
            w.append([round(time.time() % 1000, 1), p['output'], p['apower']])
            time.sleep(1.5 if i < 11 else 0.3)
        p = dm.plug('light')
        t0 = time.time()
        while time.time() - t0 < 60 and dm.plug_raw('light', 'Switch.GetStatus', '?id=0')['output']:
            beat()
            time.sleep(1)
        fired = time.time() - t1
        q = dm.plug('light')
        s1 = dm.plug_settings('light')
        say('prove-timer:', json.dumps({
            'was_on at the second setting': again.get('was_on'), 'watts': w, 'timer read back': p['timer_duration'],
            'off after s': round(fired, 1), 'after': q, 'saved settings unchanged': s0 == s1}))
    finally:
        say('lamp plug off:', dm.off('light'))
        (BASE / 'no-roll').unlink(missing_ok=True)


def up():
    guarded()
    busy_plugs(True)
    s = state()
    if not power(s, 'camera'):
        cmd('power', device='camera', on=True)
    s = still(200)
    if not s['connected']:
        cmd('connect')
    s = wait(lambda a: a['connected'] and not a['busy'] and (a.get('exposure') or {}).get('iso'), 200, 'connect')
    if not (BASE / 'camera-found.json').exists():
        keep('camera-found', brief(s))
    if not power(s, 'light'):
        cmd('power', device='light', on=True)
        s = wait(lambda a: power(a, 'light') and not a['busy'], 60, 'lamp')
    if not (s.get('power') or {}).get('manage_stack'):
        cmd('power_plan', enabled=True)
        s = wait(lambda a: (a.get('power') or {}).get('manage_stack'), 30, 'managed power')
    busy_plugs(False)
    say('up', json.dumps(brief(s)), 'lens_restored', json.dumps(s.get('lens_restored')))


def up_dark():
    guarded()
    assert not dm.plug('light')['output'], 'the lamp is on'
    busy_plugs(True)
    if not power(state(), 'camera'):
        cmd('power', device='camera', on=True)
    s = still(200)
    if not s['connected']:
        cmd('connect')
    s = wait(lambda a: a['connected'] and not a['busy'] and (a.get('exposure') or {}).get('iso'), 200, 'connect')
    if not (BASE / 'camera-found.json').exists():
        keep('camera-found', brief(s))
    if (s.get('power') or {}).get('manage_stack'):          # with it on, a run lights the lamp by itself
        cmd('power_plan', enabled=False)
        s = wait(lambda a: not (a.get('power') or {}).get('manage_stack'), 30, 'managed power off')
    busy_plugs(False)
    say('up, dark', json.dumps(brief(s)), '| lamp plug on:', dm.plug('light')['output'])


def dark(name):
    guarded()
    s0 = still()
    assert not (s0.get('power') or {}).get('manage_stack') and not dm.plug('light')['output'], 'not dark'
    before, t0 = names_now(), time.time()
    cmd('capture_positions', positions=[s0['position']] * 8, kind='survey', keep_power_on=True,
        shutters=[3932170, 16384010] * 4)
    s = wait(lambda a: started(a, s0, t0) and not a['busy'] and a['phase'] in DONE
             and not (a.get('storage') or {}).get('pending_frames'), 960, name)
    new = newest(before)
    say('dark', name, 'took %.0f s' % (time.time() - t0), new, s['phase'], '| lamp plug on:', dm.plug('light')['output'])
    with (BASE / 'shots.jsonl').open('a') as f:
        f.write(json.dumps({'name': name, 'folders': new, 'started': t0, 'ended': time.time()}) + '\n')


def expose(iso, shutter, f, shots_):
    s = still()
    e = s.get('exposure') or {}
    if e.get('f_number') != int(f):
        cmd('aperture', f_number=int(f))
        still()
    if (e.get('iso'), e.get('shutter')) != (int(iso), int(shutter)):
        cmd('exposure', iso=int(iso), shutter=int(shutter))
        still()
    if s.get('shots_per_plane') != int(shots_):
        cmd('pixel_shift', shots=int(shots_))
    b = brief(still())
    say('exposure', json.dumps(b))
    assert [b['iso'], b['shutter'], b['f'], b['shots']] == [int(iso), int(shutter), int(f), int(shots_)], 'not as asked'


def names_now():
    return [sorted(os.listdir(CAPS)) if CAPS.exists() else [], d_names()]


def newest(before):
    """The run folders that appeared since `before`; where they landed answers the folder question."""
    now = names_now()
    return [str(CAPS / n) for n in now[0] if n not in before[0]] + \
           [str(pathlib.Path('D:/StrehlCaptures') / n) for n in now[1] if n not in before[1]]


def shots(name, positions, shutters=None):
    guarded()
    pos = [int(x) for x in positions.split(',')]
    codes = [int(x) for x in shutters.split(',')] if shutters else [None]
    assert all(1509 <= p <= 63487 for p in pos), 'outside the lens travel'
    for p in pos:
        for code in codes:
            before, s0 = names_now(), still()
            busy_plugs(True)
            t0 = time.time()
            cmd('capture_positions', positions=[p], kind='test', keep_power_on=True, **({'shutters': [code]} if code else {}))
            s = wait(lambda a: started(a, s0, t0) and not a['busy'] and a['phase'] in DONE
                     and not (a.get('storage') or {}).get('pending_frames'), 200, 'test group')
            busy_plugs(False)
            new = newest(before)
            with (BASE / 'shots.jsonl').open('a') as f:
                f.write(json.dumps({'name': name, 'position': p, 'shutter': code or brief(s)['shutter'], 'folders': new,
                                    'started': t0, 'ended': time.time(), 'watts': brief(s)['watts']}) + '\n')
            say('shots', name, p, code, 'took %.0f s' % (time.time() - t0), new, s['phase'], brief(s)['watts'])


def started(s, before, t0):
    """Whether the host took a run after `before`; an error once it plainly did not."""
    if s['sequence_id'] != before['sequence_id']:
        return True
    if time.time() - t0 > 12 and not s['busy'] and s['phase'] in DONE:
        raise RuntimeError('the host started no run: %s' % s.get('message'))
    return False


def hold_switch(word):
    p = BASE / 'heating-tick.json'
    if not p.exists():
        now = plan_of(state())['heating_tick']
        assert now is not None, 'the host lists no Heating hold'
        p.write_text(json.dumps({'as_found': now, 'read': time.strftime('%Y-%m-%d %H:%M:%S')}))
    was = kept('heating-tick')['as_found']
    want = {'on': True, 'off': False, 'as-found': was}[word]
    if plan_of(state())['heating_tick'] != want:
        cmd('hold_enable', name='Heating', enabled=want)
    s = wait(lambda a: plan_of(a)['heating_tick'] == want, 20, 'the tick')
    now = plan_of(s)['heating_tick']
    say('the Heating tick is', now, '| as found:', was, '| read back', time.strftime('%H:%M:%S'))
    return {'tick': now, 'as found': was}


def calibrate(op='calibrate'):
    guarded()
    call(op)
    t0, last, c = time.time(), None, {}
    while time.time() - t0 < 1500:
        beat()
        c = capture()
        t = (c.get('tools') or {}).get('calibration') or {}
        p = t.get('pass') or {}
        words = json.dumps([p.get('stage'), p.get('error'), p.get('stopped_in')])[:220]
        if words != last:
            say('calibration', words, json.dumps(holds(c.get('state') or {})))
            last = words
        if time.time() - t0 > 10 and p.get('stage') in ('done', 'failed') and not (c.get('state') or {}).get('busy'):
            break
        time.sleep(3)
    p = keep('calibration', {'tools': c.get('tools'), 'plan_view': c.get('plan_view'), 'state': c.get('state')})
    say('calibration ended after %.0f s, kept in' % (time.time() - t0), p.name)


def stand():
    guarded()
    cmd('hold_stand', names=['Heating'])
    s = wait(lambda a: any(h['state'] in ('held', 'settling', 'settled', 'kept') for h in holds(a)), 180, 'the stand')
    say('stand', json.dumps(holds(s)))


def release():
    """Give the heating back through the product; then the program's own check and the setting itself."""
    s = state()
    if holds(s):
        rc, _, err = ctl(['hold', 'release-now', '--name', 'Heating'])
        say('release-now exit', rc, err[-200:] if rc else '')
        try:
            wait(lambda a: not holds(a), 180, 'release')
        except RuntimeError as e:
            say('release through the product:', e)
    ok = dm.hold_program('check')
    if ok != 1:
        say('the program\'s own release: exit', dm.hold_program('release'))
        ok = dm.hold_program('check')
    eq = same_setting(thermostat(), kept('found')['thermostat'][0])
    say('heating given back: check', ok, '| the setting equals the one found:', eq)
    return ok == 1 and eq


def go(target):
    cmd('focus', target=target)
    return wait(lambda s: not s['busy'] and s.get('position') == target, 120, 'focus %d' % target)


def plan(a, b, step_, highlight, correction='on'):
    guarded()
    a, b, step_ = int(a), int(b), int(step_)
    assert 1509 < a < 63487 and 1509 < b < 63487
    p = state()['plan']
    cmd('settings', step=step_, settle_ms=p['settle_ms'], approach=p['approach'], capture_timeout_s=p['capture_timeout_s'])
    for target, first in ((a, True), (b, False)):
        go(target)
        cmd('mark', start=first)
    h = None if highlight == 'none' else json.loads(highlight)
    if h:
        n = (abs(b - a) + step_ - 1) // step_ + 1
        h = {'first_plane': 1, 'last_plane': n, 'shots': 4, 'react': True, **h}
    cmd('highlight', highlight=h)
    cmd('error_correction', enabled={'on': True, 'off': False}[correction])
    s = still()
    (BASE / 'want.json').write_text(json.dumps(wanted(s)))
    say('plan', json.dumps({k: v for k, v in plan_of(s).items() if k != 'subject'}), 'plan_error', s.get('plan_error'),
        '| exposure', json.dumps(wanted(s)[0]))


def wanted(s):
    b, p_ = brief(s), plan_of(s)
    return [[b[k] for k in ('iso', 'shutter', 'f', 'shots')],
            {k: p_[k] for k in ('start', 'end', 'step', 'highlight', 'error_correction', 'managed', 'heating_tick')}]


def check_run(folder):
    """Completeness from the run's own files."""
    folder = pathlib.Path(folder)
    m = json.loads((folder / 'manifest.json').read_text())
    res = json.loads((folder / 'result.json').read_text()) if (folder / 'result.json').exists() else {}
    files = [p for p in folder.rglob('*') if p.is_file()]
    raw = [p for p in files if p.suffix.lower() in ('.arw', '.straw')]
    return {'outcome': res.get('outcome'), 'kind': m.get('capture_kind'), 'files': len(files), 'raws': len(raw),
            'gb': round(sum(p.stat().st_size for p in files) / 1e9, 2), 'empty': sum(p.stat().st_size == 0 for p in raw)}


def run_pass(name, stop_at):
    guarded()
    due = when(stop_at)
    before = names_now()
    s0 = still()
    if free() < 150 and not WORLD:
        raise SystemExit('C: has %.0f GB free' % free())
    # A camera that was switched off wakes at other settings: Start only on what the last `plan` left.
    if wanted(s0) != kept('want'):
        raise SystemExit('the camera or the plan is not as planned: %s, wanted %s' % (wanted(s0), kept('want')))
    busy_plugs(True)
    cmd('start', keep_power_on=True)
    t0, last, stopped, s = time.time(), None, False, s0
    log = (BASE / ('pass-%s.jsonl' % name)).open('a', buffering=1)
    while time.time() < due + 900:
        beat()
        try:
            c = capture()
        except RuntimeError as e:
            log.write(json.dumps({'t': time.time(), 'error': str(e)[:200]}) + '\n')
            time.sleep(3)
            continue
        s = c.get('state') or s
        b = brief(s)
        log.write(json.dumps({'t': time.time(), 'online': c.get('online'), **b, 'holds': holds(s), 'free_c': free()}) + '\n')
        key = json.dumps([b['phase'], b['light_on'], b['camera_on'], [(h['state'], h['standing']) for h in holds(s)]])
        if key != last:
            say(name, key, 'completed', b['completed'], 'of', b['total'], b['message'])
            last = key
        done, total = b['completed'] or 0, b['total'] or 0
        busy_plugs(time.time() - t0 < 60 or (done > 0 and total - done <= 2))
        if started(s, s0, t0) and not s['busy'] and s['phase'] in DONE and time.time() - t0 > 5:
            break
        if not stopped and (time.time() > due or (free() < 101 and not WORLD)):
            say(name, 'STOPPED by the driver: time or disk')
            cmd('stop')
            stopped = True
        time.sleep(2 if WORLD else 4)
    busy_plugs(False)
    try:
        if s['phase'] != 'fault':
            s = wait(lambda a: not (a.get('storage') or {}).get('pending_frames'), 300, 'frames in flight')
    except RuntimeError as e:
        say(name, e)
    new = newest(before)
    say(name, 'ended', s['phase'], 'after %.1f min' % ((time.time() - t0) / 60), 'folders', new,
        'failure', json.dumps(s.get('failure'))[:300], json.dumps(brief(s)))
    for p in new:
        if (pathlib.Path(p) / 'manifest.json').exists():
            say(name, json.dumps(check_run(p)))


def recover():
    guarded()
    busy_plugs(True)
    s = state()
    say('recover: before', json.dumps(brief(s)))
    if s['phase'] == 'fault' or s.get('failure'):
        cmd('recover', acknowledge_uncertain=True)
    elif not s['connected']:
        cmd('connect')
    s = wait(lambda a: a['connected'] and not a['busy'], 240, 'reconnect')
    if not power(s, 'light'):
        cmd('power', device='light', on=True)
        s = wait(lambda a: power(a, 'light') and not a['busy'], 60, 'lamp')
    s = wait(lambda a: not (a.get('storage') or {}).get('pending_frames'), 300, 'frames in flight')
    busy_plugs(False)
    say('recover: after', json.dumps(brief(s)))


# ------------------------------------------------------------------ the restore
def step(name, fn):
    beat()
    try:
        r = fn()
        say('end:', name, json.dumps(r, default=str)[:500])
        return r
    except Exception as e:  # noqa: BLE001 - the restore goes on
        say('end: NOT DONE:', name, type(e).__name__, str(e)[:300])
        return None


def end():
    def stop():
        s = state()
        if s['busy'] or s['phase'] not in DONE:
            cmd('stop')
        return brief(wait(lambda a: not a['busy'], 200, 'stop'))

    def camera():
        c = kept('camera-found')
        if not state()['connected']:
            return 'camera not connected: left'
        expose(c['iso'], c['shutter'], c['f'], c['shots'])

    def host_plan():
        f, c = kept('plan-found'), kept('camera-found')
        cmd('settings', step=f['step'], settle_ms=f['settle_ms'], approach=f['approach'],
            capture_timeout_s=f['capture_timeout_s'])
        for k, first in (('start', True), ('end', False)):
            if f[k + '_set'] and state()['plan'][k] != f[k]:
                go(f[k])
                cmd('mark', start=first)
        cmd('subject', subject=f['subject'])
        cmd('highlight', highlight=f['highlight'])
        extra = {'max_retakes': f['max_retakes']} if f['max_retakes'] is not None else {}
        cmd('error_correction', enabled=bool(f['error_correction']), **extra)
        p = BASE / 'leave-lens'
        s = go(int(p.read_text()) if p.exists() else c['position'])
        now, b = plan_of(s), brief(s)
        return {'plan differs': {k: [f[k], now[k]] for k in f if f[k] != now[k] and k != 'managed'},
                'camera differs': {k: [c[k], b[k]] for k in ('iso', 'shutter', 'f', 'shots', 'position') if c[k] != b[k]}}

    def managed():
        want = bool(kept('plan-found')['managed'])
        if bool(state()['power'].get('manage_stack')) != want:
            cmd('power_plan', enabled=want)
            wait(lambda a: bool(a['power'].get('manage_stack')) == want, 20, 'managed power')
        return {'managed as found': True}

    def by_host(role):
        if power(state(), role):
            cmd('power', device=role, on=False)
            # The lamp: 30 s, then the direct cut below. The camera shuts itself down first and may need longer.
            wait(lambda a: not a['busy'] and not power(a, role), 30 if role == 'light' else 150, role + ' off')
        return 'off'

    def cut(role):
        before = dm.tried(role + ' plug before the cut', lambda: dm.plug(role)['output'])
        r = {'on before the direct cut': before, 'off at 0 W': dm.off(role)}
        p = dm.plug(role)
        return {**r, 'watts': p['watts'], 'timer left': p['timer_duration'],
                'saved settings as found': dm.plug_settings(role) == kept('found')['plug_settings'][role]}

    say('end: begins')
    step('capture stopped', stop)
    ok = step('heating given back', release)
    tick = step('Heating tick as found', lambda: hold_switch('as-found'))
    step('camera settings as found', camera)
    step('host plan and lens as found', host_plan)
    step('managed power as found', managed)      # the host takes this only while the camera is connected
    (BASE / 'no-roll').write_text('')
    time.sleep(6)
    step('lamp off by the host', lambda: by_host('light'))
    step('camera off by the host', lambda: by_host('camera'))
    a, b = step('lamp plug', lambda: cut('light')), step('camera plug', lambda: cut('camera'))
    step('desktop closed', shut)
    time.sleep(5 if WORLD else 45)
    t2 = step('setting read again', lambda: {'check': dm.hold_program('check'),
                                             'as found': same_setting(thermostat(), kept('found')['thermostat'][0])})
    a2, b2 = step('lamp plug again', lambda: cut('light')), step('camera plug again', lambda: cut('camera'))
    good = bool(ok and tick and tick['tick'] == tick['as found'] and t2 and t2['check'] == 1 and t2['as found'] and all(
        x and x['off at 0 W'] and not x['timer left'] and x['saved settings as found'] for x in (a, b, a2, b2)))
    if good:
        (BASE / 'disarm').touch()
    say('end:', 'RESTORED, dead-man disarmed' if good else 'NOT RESTORED: the dead-man stays armed',
        '| owner\'s receiver running:', any('receiver' in x for x in processes()))


def after():
    a, b = kept('found'), owner_listing()
    for k in b:
        x, y = {tuple(r) for r in a['owner'][k]}, {tuple(r) for r in b[k]}
        say('after', k, 'changed or new:', sorted(r[0] for r in y - x), '| gone:', sorted({r[0] for r in x} - {r[0] for r in y}))
    say('after: new on the capture drive', [n for n in d_names() if n not in a['d_names']], '| processes', processes(),
        '| free C/D', free(), free('D:/'))


def snap(*paths):
    c = capture()
    if not paths:
        print({k: type(v).__name__ for k, v in c.items()})
    for p in paths:
        v = c
        for k in p.split('.'):
            v = v[int(k)] if isinstance(v, list) else (v or {}).get(k)
        print(p, '=', json.dumps(v)[:3500])


if __name__ == '__main__':
    BASE.mkdir(parents=True, exist_ok=True)
    op_, args_ = sys.argv[1], sys.argv[2:]
    if op_ not in ('snap', 'found', 'after'):
        beat()
    try:
        {'found': found, 'launch': launch, 'shut': lambda: say('desktop', shut()), 'host': host, 'arm': arm,
         'prove-timer': prove_timer, 'up': up, 'expose': expose, 'shots': shots, 'hold-switch': hold_switch,
         'calibrate': calibrate, 'whole-travel': lambda: calibrate('search_whole_travel'),
         'accept': lambda: call('accept_calibration'), 'stand': stand, 'release': release, 'plan': plan, 'pass': run_pass,
         'recover': recover, 'end': end, 'after': after, 'snap': snap, 'beat': beat, 'kill': kill, 'up-dark': up_dark, 'dark': dark,
         'leave-lens': lambda p: (BASE / 'leave-lens').write_text(str(int(p))),
         'cmd': lambda o, j='{}': say(o, json.dumps(brief(cmd(o, **json.loads(j)))))}[op_](*args_)
    finally:
        if op_ not in ('snap', 'found', 'after', 'beat'):
            busy_plugs(False)
