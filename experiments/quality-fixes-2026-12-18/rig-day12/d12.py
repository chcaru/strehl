"""Lane rig-day12 (2026-12-18): the rig pass for log entry Q7 (lane qf-survey's fix), two calibration passes.

    python d12.py found                 as found, reads only: host, plugs, thermostat (read), owner files, D:, Pi
    python d12.py settings              scratch Capture settings for the test desktop (the key read at run time,
                                        never printed; no holds file, no lens memory)
    python d12.py launch                the test desktop from the scratch copy of this branch's build
    python d12.py up                    camera on and connected through the host, lamp lit (managed power untouched)
    python d12.py cal TAG               one calibration pass from 62,000, read every 3 s until done or failed
    python d12.py journal TAG FOLDER    a survey run's journal against the pass's plan
    python d12.py move TAG              this session's new folders on D: to caps/day12/TAG
    python d12.py restore               the end state, read back (as-left.json)
    python d12.py deadman watch STALE HH:MM | now
    python d12.py log                   transitions logger until STOP-D12LOG

The thermostat is only read (never written). No hold program exists for the test desktop. Never prints a key, an
address or a credential. Env: STREHL_RIG_SCR (scratch), STREHL_RIG_KEEP (captures), DESK_EXE, DESK_SESSION.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import traceback

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
RN = REPO / 'experiments' / 'frontier-impl-2026-12-10' / 'rig-night'
sys.path.insert(0, str(RN))
os.environ.setdefault('STREHL_RIG_SCR', 'C:/strehl-scratch/impl/rig-day12/s')
os.environ.setdefault('STREHL_RIG_KEEP', 'C:/strehl-scratch/impl/rig/caps/day12')
S = pathlib.Path(os.environ['STREHL_RIG_SCR'])
os.environ.setdefault('DESK_EXE', 'C:/strehl-scratch/impl/rig-day12/bin/Strehl.exe')
os.environ.setdefault('DESK_SESSION', str(S / 'desk' / 'T.json'))

import nl  # noqa: E402
from nl import night, rigx  # noqa: E402
import desk  # noqa: E402
import scratchguard as G  # noqa: E402

OWNER = pathlib.Path(os.environ['LOCALAPPDATA'])
KEEP = pathlib.Path(os.environ['STREHL_RIG_KEEP'])
CAPS = pathlib.Path('D:/StrehlCaptures')
FOUND = S / 'found.json'
ASFOUND = S / 'as-found.json'
CONNECTED = S / 'found-connected.json'
SETTINGS = S / 'settings' / 'capture.json'
LOCAL = pathlib.Path('C:/strehl-scratch/impl/rig-day12/local')
LOG = S / 'd12.log'
D_FLOOR_GB = 12.0
CAL_FROM = 62000


def say(*a):
    line = time.strftime('%Y-%m-%d %H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    with LOG.open('a', encoding='utf-8') as f:
        f.write(line + '\n')
    print(line, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def stat(p):
    st = os.stat(p)
    return {'size': st.st_size, 'mtime_ns': st.st_mtime_ns}


def owner_files():
    """The hand-over's byte-equal files. capture.json and holds.json hold keys: size and time only (the round's
    rule), never opened here. The other three by SHA-256."""
    out = {}
    for rel in ('Strehl/capture.json', 'Strehl/holds.json'):
        p = OWNER / rel
        out[rel] = stat(p) if p.exists() else None
    for rel in ('Strehl/capture-lens-memory.json', 'strehl/warpmaps/optical-cutoffs.json',
                'strehl/warpmaps/optical-restore-choices.json'):
        p = OWNER / rel
        out[rel] = dict(stat(p), sha256=sha(p)) if p.exists() else None
    hf = OWNER / 'Strehl' / 'holds'
    out['Strehl/holds (records folder, names)'] = sorted(x.name for x in hf.iterdir()) if hf.is_dir() else None
    out['Strehl/logs exists'] = (OWNER / 'Strehl' / 'logs').exists()
    return out


def owner_listing():
    """Names, sizes and times under the owner's Strehl folder, hold-programs left out (not opened)."""
    root = OWNER / 'Strehl'
    rows = []
    for dp, dns, fns in os.walk(root):
        rel = os.path.relpath(dp, root)
        if rel == '.':
            dns[:] = [d for d in dns if d.lower() != 'hold-programs']
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                st = os.stat(p)
                rows.append('%s\t%d\t%d' % (os.path.relpath(p, root), st.st_size, st.st_mtime_ns))
            except OSError as e:
                rows.append('%s\tERR %s' % (os.path.relpath(p, root), e))
    return sorted(rows)


def d_listing():
    rows = []
    for e in os.scandir(CAPS):
        st = e.stat()
        rows.append('%s\t%s\t%d' % (e.name, 'dir' if e.is_dir() else st.st_size, st.st_mtime_ns))
    return sorted(rows)


def free_gb(drive):
    return shutil.disk_usage(drive).free / 1e9


def heating_entry(s):
    for e in (s.get('holds') or {}).get('entries') or []:
        if e.get('name') == 'Heating':
            return {k: e.get(k) for k in ('enabled', 'on', 'route', 'on_fail', 'desktop_connected')}
    return None


def holds_brief(s):
    h = s.get('holds') or {}
    return {'active': [{k: a.get(k) for k in ('name', 'state', 'outcome', 'standing', 'ended', 'dismissed', 'failure')}
                       for a in h.get('active') or []],
            'alerts': [{k: a.get(k) for k in ('name', 'message', 'unknown', 'info')} for a in h.get('alerts') or []],
            'reminders': h.get('reminders'), 'desktop_requests': len(h.get('desktop_requests') or [])}


def plan_of(s):
    p = s.get('plan') or {}
    return {'start': p.get('start'), 'end': p.get('end'), 'step': p.get('step'), 'settle_ms': p.get('settle_ms'),
            'approach': p.get('approach'), 'capture_timeout_s': p.get('capture_timeout_s'),
            'highlight': p.get('highlight'), 'subject_ref': (p.get('subject') or {}).get('reference_focus'),
            'error_correction': s.get('error_correction'), 'retakes_max': (s.get('retakes') or {}).get('max'),
            'manage_stack': (s.get('power') or {}).get('manage_stack'), 'roi': s.get('roi'),
            'start_set': s.get('start_set'), 'end_set': s.get('end_set'),
            'schedule_stage': ((s.get('schedule') or {}).get('job') or {}).get('stage'),
            'program_settings': (s.get('program') or {}).get('settings'), 'lens_travel': s.get('lens_travel')}


def processes():
    ps = ('Get-CimInstance Win32_Process | Where-Object { $_.Name -match "strehl|python|cargo" } | '
          'ForEach-Object { "{0}`t{1}`t{2}`t{3}" -f $_.ProcessId, $_.ParentProcessId, $_.Name, $_.ExecutablePath }')
    r = subprocess.run(['pwsh', '-NoProfile', '-Command', ps], capture_output=True, text=True, timeout=60)
    return [x for x in r.stdout.splitlines() if x.strip()]


def pi_holds_hash():
    import pi
    rc, o, e = pi.run('import hashlib\nprint(hashlib.sha256(open("/etc/strehl-capture/holds.json","rb").read()).hexdigest())')
    if rc != 0:
        rc, o, e = pi.run('import hashlib\nprint(hashlib.sha256(open("/etc/strehl-capture/holds.json","rb").read()).hexdigest())',
                          root=True)
    return o.strip() if rc == 0 else 'unreadable (exit %s)' % rc


def pi_look():
    import pi
    rc, o, e = pi.run(pi.LOOK)
    try:
        j = json.loads(o.strip().splitlines()[-1])
        return {k: j.get(k) for k in ('unit', 'strehl-capture-headless', 'strehl-sony-ptp', 'uptime_s')}
    except (ValueError, IndexError):
        return {'exit': rc}


def plugs():
    import day2
    return {r: {k: v for k, v in day2.plug(r).items() if k in ('output', 'watts')} for r in ('camera', 'light')}


# ---------------------------------------------------------------- found
def found():
    if FOUND.exists():
        raise SystemExit('found.json exists: not overwritten')
    s = rigx.state()
    FOUND.write_text(json.dumps(s, indent=1))
    rc, r = night.heater('read')
    (S / 'd-before.tsv').write_text('\n'.join(d_listing()) + '\n')
    (S / 'owner-before.tsv').write_text('\n'.join(owner_listing()) + '\n')
    out = {'local': time.strftime('%Y-%m-%d %H:%M:%S'), 'unix': time.time(),
           'host': rigx.brief(s), 'plan': plan_of(s), 'lens_restored': s.get('lens_restored'),
           'heating_entry': heating_entry(s), 'holds': holds_brief(s), 'plugs': plugs(),
           'thermostat': {k: (r or {}).get(k) for k in ('selected_mode', 'target_c', 'equipment_state', 'indoor_c')},
           'owner_files': owner_files(), 'owner_listing_files': len(owner_listing()),
           'd_entries': len(d_listing()), 'd_free_gb': round(free_gb('D:/'), 2), 'c_free_gb': round(free_gb('C:/'), 2),
           'pi_holds_sha256': pi_holds_hash(), 'pi': pi_look(), 'processes': processes(),
           'quiet_flag': pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag').exists()}
    ASFOUND.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


# ---------------------------------------------------------------- settings and launch
def settings():
    """The test desktop's Capture settings: the host's address and pairing key and the receiver's config path are
    read from the owner's capture.json at run time (not copied, not printed). No holds.json and no lens memory beside
    it: the desktop runs no hold program and remembers no width."""
    src = json.loads((OWNER / 'Strehl' / 'capture.json').read_text(encoding='utf-8-sig'))
    rc = src.get('receiver_config') or str(OWNER / 'StrehlCaptureReceiver' / 'receiver.json')
    out = {'controller': src['controller'], 'pairing_key': src['pairing_key'], 'lan': src.get('lan') or '10.0.0.0/24',
           'receiver_config': rc}
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    for n in ('holds.json', 'capture-lens-memory.json'):
        assert not (SETTINGS.parent / n).exists(), n
    SETTINGS.write_text(json.dumps(out))
    print('settings written:', SETTINGS, 'fields', sorted(out), 'receiver config is the owner\'s default path:',
          pathlib.Path(rc) == OWNER / 'StrehlCaptureReceiver' / 'receiver.json',
          'folder now holds', sorted(x.name for x in SETTINGS.parent.iterdir()))


def launch():
    sess = pathlib.Path(os.environ['DESK_SESSION'])
    try:
        G.check('scratch folder', S)
        G.check('scratch Capture settings', SETTINGS, kind='file')
        for d in (S / 'desk', S / 'out', LOCAL):
            d.mkdir(parents=True, exist_ok=True)
            G.check('scratch folder', d)
        exe = G.check_exe(os.environ['DESK_EXE'])
    except G.Refused as e:
        print(e)
        sys.exit(2)
    assert not (SETTINGS.parent / 'holds.json').exists()
    sess.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    env['LOCALAPPDATA'] = str(LOCAL)
    r = subprocess.run([sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', str(exe),
                        '--session-file', str(sess), 'launch', '--capture', '--capture-settings', str(SETTINGS),
                        '--output-dir', str(S / 'out'), '--catalog', str(S / 'desk' / 'projects-T.json')],
                       capture_output=True, text=True, env=env)
    say('launch exit', r.returncode, (r.stdout.strip().splitlines() or [''])[-1][:300], r.stderr[-300:])


def desk_pid():
    p = pathlib.Path(os.environ['DESK_SESSION'])
    try:
        return json.loads(p.read_text())['pid']
    except (OSError, ValueError, KeyError):
        return None


def alive(pid):
    if not pid:
        return False
    r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid, '/NH'], capture_output=True, text=True)
    return str(pid) in r.stdout


# ---------------------------------------------------------------- up
def deadman_armed():
    p = S / 'd12deadman.pid'
    return p.exists() and alive(int(p.read_text())) and 'armed' in (S / 'd12deadman.log').read_text()


def up():
    assert deadman_armed(), 'the dead-man is not armed: the camera is not powered'
    nl.beat('up')
    s = rigx.state()
    say('up: before', json.dumps(rigx.brief(s)))
    if not (s['power']['camera'] or {}).get('on'):
        rigx.cmd('power', device='camera', on=True)
        say('up: camera power on asked')
    time.sleep(2)
    s = rigx.wait(lambda a: not a['busy'], 180)
    nl.beat('up')
    if not s['connected']:
        rigx.cmd('connect')
        s = rigx.wait(lambda a: a['connected'] and not a['busy'], 180)
    s = rigx.wait(lambda a: a.get('connected') and not a['busy'] and (a.get('exposure') or {}).get('f_number'), 120)
    if not CONNECTED.exists():
        CONNECTED.write_text(json.dumps(s, indent=1))
    say('up: connected', json.dumps(rigx.brief(s)), 'lens_restored', json.dumps(s.get('lens_restored')),
        'shots', s.get('shots_per_plane'))
    nl.beat('up')
    rigx.set_light(True)
    time.sleep(3)
    say('up: lamp', json.dumps(plugs()))


# ---------------------------------------------------------------- part 3 guards
def owner_desktop_running():
    """A Strehl process from the installed folder other than the receiver recorded as found: the owner's desktop.
    Returns the offending rows (pid, path); empty when none."""
    receiver = {p.split('\t')[0] for p in json.loads(ASFOUND.read_text())['processes']
                if p.split('\t')[2].lower() == 'strehl.exe' and 'programs' in p.lower()}
    installed = str(OWNER / 'Programs' / 'Strehl').lower()
    out = []
    for p in processes():
        f = p.split('\t')
        if len(f) >= 4 and f[2].lower() == 'strehl.exe' and f[3].lower().startswith(installed) and f[0] not in receiver:
            out.append(f[0])
    return out


def idle_s():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        'C:/strehl-scratch/impl/root/idle.ps1'], capture_output=True, text=True, timeout=60)
    for tok in r.stdout.split():
        if tok.startswith('idle_s='):
            return int(tok.split('=')[1].replace(',', ''))
    return None


def guard_pass():
    s = rigx.state()
    he = heating_entry(s)
    own = owner_desktop_running()
    idl = idle_s()
    say('guard: owner desktop processes', own, 'heating entry', json.dumps(he), 'idle_s', idl)
    assert not own, 'the owner\'s desktop is running: no pass'
    assert he and he['desktop_connected'] is False, 'a desktop that runs Heating is connected: no pass'
    assert idl is None or idl >= 60, 'the owner is at the PC: no pass'


def copy_runs(tag, before):
    """Copies the journal and manifest of this session's new runs on D: (the arms are deleted by the product after
    their check), small files only."""
    for e in os.scandir(CAPS):
        if e.name in before or not e.is_dir():
            continue
        dst = S / 'runs' / tag / e.name
        dst.mkdir(parents=True, exist_ok=True)
        for n in ('events.jsonl', 'manifest.json', 'result.json'):
            try:
                shutil.copy2(os.path.join(e.path, n), dst / n)
            except OSError:
                pass


# ---------------------------------------------------------------- one pass
def snap():
    return desk.capture(desk.snapshot())


def compact(c):
    cal = (c.get('tools') or {}).get('calibration') or {}
    p = cal.get('pass') or {}
    pv = (c.get('plan_view') or {}).get('calibration') or {}
    return {'tool_stage': cal.get('stage'), 'stage': p.get('stage'), 'error': p.get('error'),
            'gives_up_s': cal.get('gives_up_seconds'), 'doing': pv.get('doing'),
            'sweep_curve_width': p.get('sweep_curve_width'), 'survey_plan': p.get('survey_plan'),
            'survey_progress': p.get('survey_progress'), 'survey_kept': cal.get('survey_kept')}


def host_brief(hs):
    return {'phase': hs.get('phase'), 'busy': hs.get('busy'), 'seq': hs.get('sequence_id'),
            'completed': hs.get('completed'), 'total': hs.get('total'), 'pos': hs.get('position'),
            'msg': (hs.get('message') or '')[:120],
            'pending': (hs.get('storage') or {}).get('pending_frames'),
            'light': (hs['power'].get('light') or {}).get('on'), 'camera': (hs['power'].get('camera') or {}).get('on')}


def cal(tag, lens=CAL_FROM):
    """LENS: the lens is moved there first; `-` leaves it where the last pass left it (the run sheet's step 4:
    the pass's sweep seed is the lens position, and the lens memory is looked up in the seed's bin)."""
    hb = nl.Heart()  # noqa: F841
    guard_pass()
    out = S / ('cal-%s.jsonl' % tag)
    dfree = free_gb('D:/')
    assert dfree > D_FLOOR_GB + 12, 'D: has %.1f GB free: not starting' % dfree
    s = rigx.state()
    he = heating_entry(s)
    assert he and he['desktop_connected'] is False, ('a desktop that runs Heating is connected: not starting', he)
    assert s['connected'] and not s['busy'], 'camera not connected and ready'
    assert (s['power']['light'] or {}).get('on'), 'the lamp is not on'
    assert desk.capture(desk.snapshot()), 'test desktop not answering'
    pl = plugs()
    assert pl['light']['output'] and (pl['light']['watts'] or 0) > 100, ('lamp plug', pl)
    before = set(x.split('\t')[0] for x in d_listing())
    (S / ('d-before-%s.txt' % tag)).write_text('\n'.join(sorted(before)) + '\n')
    s = rigx.settled()
    if lens != '-':
        lens = int(lens)
        rigx.cmd('focus', target=lens)
        s = rigx.wait(lambda q: not q['busy'] and q.get('position') == lens, 200)
    mem = SETTINGS.parent / 'capture-lens-memory.json'
    say(tag, 'exposure at start', json.dumps({k: (s.get('exposure') or {}).get(k) for k in ('iso', 'shutter', 'f_number')}),
        'shots', s.get('shots_per_plane'), 'lens memory', mem.read_text().replace('\n', ' ') if mem.exists() else None)
    r = nl.tread('before ' + tag)
    say(tag, 'start: lens', s.get('position'), 'D: free %.1f GB' % dfree, 'heating entry', json.dumps(he),
        'holds', json.dumps(holds_brief(s)), 'thermostat', json.dumps({k: r.get(k) for k in ('mode', 'target_c', 'state', 'indoor_c')}),
        'plugs', json.dumps(pl))
    t0 = time.time()
    rc, rep, err = desk.op('calibrate')
    say(tag, 'calibrate sent exit', rc, str(rep)[:300], err[:200])
    last_stage, last_print, stage_t = None, 0, {}
    sweep_capture = False
    failed_at = None
    stop_sent = False
    while time.time() - t0 < 45 * 60:
        nl.beat('cal ' + tag)
        try:
            hs = rigx.state()
            c = snap()
        except Exception as e:  # noqa: BLE001
            say(tag, 'read error', repr(e)[:200])
            time.sleep(3)
            continue
        k = compact(c)
        hb_ = host_brief(hs)
        if k['stage'] not in ('sweep', 'search', None):
            try:
                copy_runs(tag, before)
            except Exception as e:  # noqa: BLE001
                say(tag, 'copy_runs error', repr(e)[:160])
        rec = {'t': round(time.time() - t0, 1), 'local': time.strftime('%H:%M:%S'), **k, 'host': hb_,
               'holds': holds_brief(hs)}
        with out.open('a', encoding='utf-8') as f:
            f.write(json.dumps(rec) + '\n')
        if hb_['phase'] == 'capturing' and k['stage'] in ('sweep', 'search'):
            sweep_capture = True
        if k['stage'] != last_stage:
            stage_t[k['stage']] = rec['t']
            say(tag, 'stage', k['stage'], 't', rec['t'], 'doing', k['doing'], 'host', json.dumps(hb_))
            if k['stage'] == 'survey' or k.get('survey_plan'):
                say(tag, 'plan', json.dumps(k['survey_plan']), 'curve', json.dumps(k['sweep_curve_width']))
            last_stage = k['stage']
        elif time.time() - last_print > 30:
            say(tag, 't', rec['t'], 'stage', k['stage'], 'doing', k['doing'], 'progress', json.dumps(k['survey_progress']),
                'gives_up', k['gives_up_s'], 'host', hb_['phase'], hb_['completed'], '/', hb_['total'])
            last_print = time.time()
        if k['stage'] in ('done', 'failed') or k['tool_stage'] in ('failed',):
            if failed_at is None:
                failed_at = time.time()
                say(tag, 'pass ended', k['stage'], 'error', k['error'])
            # The end: the host must be idle (no survey left capturing). Wait; Stop it by hand after 150 s.
            proof = ((c.get('tools') or {}).get('calibration') or {}).get('proof') or {}
            proof_over = not proof.get('running') and (proof.get('line') or k['stage'] == 'failed'
                                                      or time.time() - failed_at > 120)
            if not hs['busy'] and hs['phase'] not in ('capturing', 'paused', 'scanning') and not hb_['pending'] \
                    and proof_over and time.time() - failed_at > 10:
                break
            if hs['phase'] == 'capturing' and time.time() - failed_at > 150 and not stop_sent:
                rigx.cmd('stop')
                stop_sent = True
                say(tag, 'STOP sent by hand: the host still capturing 150 s after the pass ended')
            if time.time() - failed_at > 600:
                say(tag, 'host not idle 600 s after the pass ended')
                break
        time.sleep(3)
    time.sleep(5)
    c = snap()
    hs = rigx.state()
    (S / ('cal-%s.json' % tag)).write_text(json.dumps({'tools.calibration': (c.get('tools') or {}).get('calibration'),
                                                       'plan_view': c.get('plan_view'),
                                                       'stored_raws': c.get('stored_raws')}, indent=1))
    r = nl.tread('after ' + tag)
    after = set(x.split('\t')[0] for x in d_listing())
    new = sorted(after - before)
    say(tag, 'result: seconds', round(time.time() - t0, 1), 'stages', json.dumps(stage_t), 'capture during sweep',
        sweep_capture, 'stop sent by hand', stop_sent, 'host', json.dumps(host_brief(hs)), 'holds',
        json.dumps(holds_brief(hs)), 'thermostat', json.dumps({k: r.get(k) for k in ('mode', 'target_c', 'state', 'indoor_c')}),
        'new on D:', json.dumps(new), 'D: free %.1f GB' % free_gb('D:/'))


# ---------------------------------------------------------------- Stop on the real host
def stopcal(tag, mode):
    """A pass from where the lens stands, stopped by the owner's Stop (`stop_calibration`). MODE `frames`: once
    the host has taken at least 3 of the survey's RAWs. MODE `unnamed`: at the first snapshot whose pass stage is
    `survey` (the request sent; pressed before the host names it, if the timing allows). Then the host is read
    every second for 150 s: phase, sequence, count, the survey's request as the host lists it, and the frames on
    D: in this session's new folders."""
    hb = nl.Heart()  # noqa: F841
    guard_pass()
    out = S / ('stop-%s.jsonl' % tag)
    before = set(x.split('\t')[0] for x in d_listing())
    s = rigx.state()
    assert s['connected'] and not s['busy'] and (s['power']['light'] or {}).get('on')
    assert free_gb('D:/') > D_FLOOR_GB + 12

    def rec(note, hs=None, c=None):
        hs = hs or rigx.state()
        frames = {}
        for e in os.scandir(CAPS):
            if e.name not in before and e.is_dir():
                frames[e.name] = sum(1 for x in os.scandir(e.path) if x.name.startswith('frame-'))
        r = {'local': time.strftime('%H:%M:%S'), 'unix_ms': nl.now_ms(), 'note': note, 'host': host_brief(hs),
             'requests': hs.get('capture_requests'), 'frames_on_d': frames}
        if c is not None:
            r['pass'] = compact(c)
        with out.open('a', encoding='utf-8') as f:
            f.write(json.dumps(r, default=str) + '\n')
        return r
    rec('before')
    t0 = time.time()
    rc, rep, err = desk.op('calibrate')
    say(tag, 'calibrate sent exit', rc, str(rep)[:200])
    pressed = None
    while time.time() - t0 < 20 * 60 and pressed is None:
        nl.beat('stop ' + tag)
        c = snap()
        k = compact(c)
        if mode == 'unnamed' and k['stage'] == 'survey':
            hs = rigx.state()
            r0 = rec('at the press (before)', hs, c)
            rc, rep, err = desk.op('stop_calibration')
            pressed = time.time()
            say(tag, 'STOP pressed (unnamed) exit', rc, str(rep)[:160], 'host then', json.dumps(r0['host']),
                'requests', json.dumps(r0['requests'])[:400])
            break
        if mode == 'frames' and k['stage'] == 'survey':
            hs = rigx.state()
            if hs['phase'] == 'capturing' and (hs.get('completed') or 0) >= 3 and (hs.get('total') or 0) > 2:
                r0 = rec('at the press (before)', hs, c)
                rc, rep, err = desk.op('stop_calibration')
                pressed = time.time()
                say(tag, 'STOP pressed (frames) exit', rc, str(rep)[:160], 'host then', json.dumps(r0['host']),
                    'frames on D:', json.dumps(r0['frames_on_d']))
                break
        if k['stage'] in ('failed', 'done'):
            say(tag, 'pass ended before the press', k['stage'], k['error'])
            break
        time.sleep(0.3 if mode == 'unnamed' else 1.0)
    end = time.time() + 150
    while time.time() < end:
        nl.beat('stop watch ' + tag)
        try:
            r = rec('after', None, snap())
        except Exception as e:  # noqa: BLE001
            r = rec('after (no snapshot: %s)' % repr(e)[:80])
        time.sleep(1.0)
    hs = rigx.state()
    c = snap()
    (S / ('stop-%s.json' % tag)).write_text(json.dumps({'tools.calibration': (c.get('tools') or {}).get('calibration'),
                                                        'plan_view': c.get('plan_view')}, indent=1, default=str))
    rows = [json.loads(x) for x in out.read_text(encoding='utf-8').splitlines()]
    after = [x for x in rows if x['note'].startswith('after')]
    first_idle = next((x['local'] for x in after if x['host']['phase'] not in ('capturing', 'paused')), None)
    say(tag, 'result: pressed at', time.strftime('%H:%M:%S', time.localtime(pressed)) if pressed else None,
        'host first not capturing', first_idle, 'host now', json.dumps(host_brief(hs)), 'frames on D: last',
        json.dumps(after[-1]['frames_on_d'] if after else None), 'pass', json.dumps(compact(c)),
        'D: new', json.dumps(sorted(set(x.split('\t')[0] for x in d_listing()) - before)))


# ---------------------------------------------------------------- journal
def journal(tag, folder):
    folder = pathlib.Path(folder)
    ev = [json.loads(x) for x in (folder / 'events.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
    man = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    kinds = {}
    for e in ev:
        kinds[e['event']] = kinds.get(e['event'], 0) + 1
    caps = [e for e in ev if e['event'] == 'capture_buffered']
    focus = [e['data']['target'] for e in ev if e['event'] == 'focus_intent']
    shut = {}
    for e in caps:
        sh = ((e['data'].get('exposure') or {}).get('shutter'))
        shut[sh] = shut.get(sh, 0) + 1
    gaps = sorted(b - a for a, b in zip(sorted(set(focus)), sorted(set(focus))[1:]))
    fin = [e for e in ev if e['event'] == 'finished']
    raws = len(list(folder.glob('frame-*')))
    out = {'tag': tag, 'folder': folder.name, 'kind': man.get('capture_kind'), 'planned_raws': man.get('planned_raws'),
           'raw_files': raws, 'events': kinds, 'shutters': shut,
           'first_to_last_capture_s': round((caps[-1]['unix_ms'] - caps[0]['unix_ms']) / 1000, 1) if caps else None,
           'created_to_finished_s': round((fin[-1]['unix_ms'] - ev[0]['unix_ms']) / 1000, 1) if fin else None,
           'finished': fin[-1]['data'] if fin else None,
           'stop_events': [e for e in ev if 'stop' in e['event']],
           'focus_positions': len(focus), 'distinct_positions': len(set(focus)),
           'focus_min_max': [min(focus), max(focus)] if focus else None,
           'gap_counts': {str(g): gaps.count(g) for g in sorted(set(gaps))}}
    (S / ('journal-%s.json' % tag)).write_text(json.dumps(dict(out, focus_targets=focus), indent=1))
    print(json.dumps(out, indent=1))


# ---------------------------------------------------------------- move
def move(tag):
    before = set(x.split('\t')[0] for x in (S / 'd-before.tsv').read_text().splitlines() if x)
    t_found = json.loads(ASFOUND.read_text())['unix']
    s = rigx.state()
    assert not s['busy'] and s['phase'] not in ('capturing', 'paused') and not (s.get('storage') or {}).get('pending_frames'), \
        'host not idle'
    dest = KEEP / tag
    dest.mkdir(parents=True, exist_ok=True)
    for e in sorted(os.scandir(CAPS), key=lambda x: x.name):
        if e.name in before:
            continue
        p = pathlib.Path(e.path)
        man = p / 'manifest.json'
        started = json.loads(man.read_text())['started_unix_ms'] / 1000 if man.exists() else None
        if not e.is_dir() or started is None or started < t_found - 5:
            say('move', tag, 'LEFT (not this session\'s run):', e.name, started)
            continue
        files = [f for f in p.rglob('*') if f.is_file()]
        n, b = len(files), sum(f.stat().st_size for f in files)
        t = time.time()
        shutil.move(str(p), str(dest / e.name))
        files2 = [f for f in (dest / e.name).rglob('*') if f.is_file()]
        n2, b2 = len(files2), sum(f.stat().st_size for f in files2)
        say('move', tag, e.name, 'kind', json.loads((dest / e.name / 'manifest.json').read_text()).get('capture_kind'),
            'files', n, '->', n2, 'bytes', b, '->', b2, 'equal', (n, b) == (n2, b2), 'gone from D:', not p.exists(),
            '%.0f s' % (time.time() - t))
        nl.beat('move')
    say('move', tag, 'D: free %.1f GB' % free_gb('D:/'))


# ---------------------------------------------------------------- end state
def close_desktop():
    pid = desk_pid()
    if not pid or not alive(pid):
        return {'desktop': 'not running', 'pid': pid}
    rc, j, o, e = desk.run(['shutdown'])
    for _ in range(30):
        if not alive(pid):
            return {'desktop': 'closed', 'pid': pid, 'exit': rc}
        time.sleep(1)
    subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
    time.sleep(2)
    return {'desktop': 'killed by pid (shutdown did not end it in 30 s)', 'pid': pid, 'alive': alive(pid)}


def host_idle(stop_after=180):
    t0 = time.time()
    stopped = False
    while time.time() - t0 < 600:
        nl.beat('end: host idle')
        s = rigx.state()
        st = s.get('storage') or {}
        if not s['busy'] and not st.get('pending_frames') and s['phase'] not in ('capturing', 'paused', 'scanning'):
            return {'phase': s['phase'], 'waited_s': round(time.time() - t0), 'stop_sent': stopped}
        if s['phase'] in ('capturing', 'paused') and time.time() - t0 > stop_after and not stopped:
            try:
                rigx.cmd('stop')
                stopped = True
            except Exception as e:  # noqa: BLE001
                stopped = repr(e)[:120]
        time.sleep(5)
    return {'phase': rigx.state()['phase'], 'waited_s': 600, 'note': 'still busy', 'stop_sent': stopped}


def holds_end():
    s = rigx.state()
    held = [a for a in (s.get('holds') or {}).get('active') or [] if a.get('state') == 'held']
    if held:
        rigx.cmd('hold_release_standing')
        time.sleep(15)
    s = rigx.state()
    for a in (s.get('holds') or {}).get('alerts') or []:
        if a.get('name'):
            try:
                rigx.cmd('hold_dismiss', name=a['name'])
            except Exception as e:  # noqa: BLE001
                say('dismiss failed', a.get('name'), repr(e)[:160])
    time.sleep(3)
    return holds_brief(rigx.state())


def lens_found():
    return (json.loads(FOUND.read_text()).get('lens_restored') or {}).get('to')


def camera_as_found():
    s = rigx.state()
    if not s['connected']:
        return {'skipped': 'camera not connected'}
    c = json.loads(CONNECTED.read_text())
    e = c.get('exposure') or {}
    rigx.set_aperture(e.get('f_number'))
    rigx.set_exposure(e.get('iso'), e.get('shutter'))
    rigx.set_shots(c.get('shots_per_plane') or 4)
    rigx.settled()
    lf = lens_found()
    if lf:
        rigx.cmd('focus', target=lf)
        s = rigx.wait(lambda q: not q['busy'] and q.get('position') == lf, 200)
    s = rigx.state()
    e2 = s.get('exposure') or {}
    return {'iso': e2.get('iso'), 'shutter': e2.get('shutter'), 'f_number': e2.get('f_number'),
            'shots': s.get('shots_per_plane'), 'position': s.get('position'),
            'equal': (e2.get('iso'), e2.get('shutter'), e2.get('f_number'), s.get('shots_per_plane'), s.get('position'))
            == (e.get('iso'), e.get('shutter'), e.get('f_number'), c.get('shots_per_plane'), lf)}


PLAN_KEYS = ('start', 'end', 'step', 'settle_ms', 'approach', 'capture_timeout_s', 'highlight', 'subject_ref',
             'error_correction', 'retakes_max', 'manage_stack', 'roi', 'schedule_stage', 'program_settings', 'lens_travel')
# What day2.settings sends (the owner's plan); the rest is read and reported only.
SENT_KEYS = ('start', 'end', 'step', 'settle_ms', 'approach', 'capture_timeout_s', 'highlight', 'subject_ref',
             'error_correction', 'retakes_max', 'manage_stack')


def plan_as_found():
    f = plan_of(json.loads(FOUND.read_text()))
    now = plan_of(rigx.state())
    other = [k for k in PLAN_KEYS if k not in SENT_KEYS and f[k] != now[k]]
    diff = [k for k in SENT_KEYS if f[k] != now[k]]
    if not diff:
        return {'equal': True, 'not_sent_and_differs': other}
    import day2
    import deadman2
    r = deadman2.settings_with_camera()
    now = plan_of(rigx.state())
    return {'differed': diff, 'sent': True, 'still_differs': [k for k in PLAN_KEYS if f[k] != now[k]], 'read': str(r)[:300]}


def lamp_off():
    import day2
    out = {}
    try:
        s = rigx.state()
        if (s['power']['light'] or {}).get('on'):
            rigx.cmd('power', device='light', on=False)
            rigx.wait(lambda a: not a['busy'] and not (a['power']['light'] or {}).get('on'), 60)
            out['host'] = 'off'
    except Exception as e:  # noqa: BLE001
        out['host_failed'] = repr(e)[:160]
    p = day2.plug('light')
    if p['output']:
        p = day2.plug('light', 'off')
        out['cut_directly'] = True
    out['plug'] = {k: p[k] for k in ('output', 'watts')}
    return out


def camera_off():
    import day2
    out = {}
    try:
        s = rigx.state()
        if s['connected'] and s['phase'] != 'fault' and (s['power']['camera'] or {}).get('on'):
            rigx.cmd('power', device='camera', on=False)
            rigx.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 150)
            out['host'] = 'off'
    except Exception as e:  # noqa: BLE001
        out['host_failed'] = repr(e)[:160]
    p = day2.plug('camera')
    if p['output']:
        p = day2.plug('camera', 'off')
        out['cut_directly'] = True
    out['plug'] = {k: p[k] for k in ('output', 'watts')}
    return out


def key_files():
    """Scratch files that hold the pairing key (paths only; the key is never printed): the settings file is
    deleted; any other is reported."""
    key = json.loads((OWNER / 'Strehl' / 'capture.json').read_text(encoding='utf-8-sig'))['pairing_key'].encode()
    hits = []
    for root in (S, LOCAL):
        for dp, dns, fns in os.walk(root):
            for fn in fns:
                p = os.path.join(dp, fn)
                try:
                    if os.path.getsize(p) < 64 << 20 and key in open(p, 'rb').read():
                        hits.append(p)
                except OSError:
                    pass
    return hits


def end_state(who):
    def step(name, fn):
        try:
            r = fn()
            say(who, 'OK', name, json.dumps(r, default=str)[:900] if r is not None else '')
            return r
        except Exception:  # noqa: BLE001
            say(who, 'FAILED', name, traceback.format_exc().replace('\n', ' | ')[-1200:])
            return None
    say(who, 'end state begins')
    step('desktop closed', close_desktop)
    step('host idle', host_idle)
    step('holds', holds_end)
    step('plan as found', plan_as_found)        # before the lens: a re-sent plan moves the lens to its marks
    step('camera as found', camera_as_found)
    step('lamp off', lamp_off)
    step('camera off', camera_off)
    step('final plugs', plugs)
    step('settings file with the key deleted', lambda: (SETTINGS.unlink(missing_ok=True), not SETTINGS.exists())[1])
    say(who, 'end state ends')


def restore():
    nl.beat('restore')
    end_state('restore')
    nl.beat('restore')
    time.sleep(5)
    s = rigx.state()
    f = json.loads(ASFOUND.read_text())
    fs = json.loads(FOUND.read_text())
    r = nl.tread('as left')
    pf, pn = plan_of(fs), plan_of(s)
    ob = (S / 'owner-before.tsv').read_text().splitlines()
    oa = owner_listing()
    (S / 'owner-after.tsv').write_text('\n'.join(oa) + '\n')
    db = (S / 'd-before.tsv').read_text().splitlines()
    da = d_listing()
    (S / 'd-after.tsv').write_text('\n'.join(da) + '\n')
    of_now = owner_files()
    kf = key_files()
    out = {'local': time.strftime('%Y-%m-%d %H:%M:%S'), 'host': rigx.brief(s), 'plan_diff': {k: [pf[k], pn[k]] for k in PLAN_KEYS + ('start_set', 'end_set') if pf[k] != pn[k]},
           'lens_restored_now': s.get('lens_restored'), 'heating_entry': heating_entry(s), 'holds': holds_brief(s),
           'plugs': plugs(), 'thermostat': {k: r.get(k) for k in ('mode', 'target_c', 'state', 'indoor_c')},
           'owner_files_equal': {k: of_now[k] == f['owner_files'][k] for k in of_now},
           'owner_listing': {'before': len(ob), 'after': len(oa), 'only_before': sorted(set(ob) - set(oa)),
                             'only_after': sorted(set(oa) - set(ob))},
           'd_listing_equal': db == da, 'd_only_before': sorted(set(db) - set(da)), 'd_only_after': sorted(set(da) - set(db)),
           'd_free_gb': round(free_gb('D:/'), 2), 'pi_holds_sha256_equal': pi_holds_hash() == f['pi_holds_sha256'],
           'pi': pi_look(), 'pi_found': f['pi'], 'scratch_files_with_key': kf, 'processes': processes()}
    (S / 'as-left.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


# ---------------------------------------------------------------- dead-man and logger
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
    LOG = S / 'd12deadman.log'
    if args[0] == 'now':
        end_state('deadman')
        return
    stale = float(args[1])
    hh, mm = map(int, args[2].split(':'))
    t = time.localtime()
    due = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hh, mm, 0, 0, 0, -1))
    if due <= time.time():
        due += 86400
    (S / 'd12deadman.pid').write_text(str(os.getpid()))
    say('armed: pid', os.getpid(), 'stale after', stale, 's; deadline', time.strftime('%H:%M', time.localtime(due)))
    while True:
        a = age()
        if a > stale:
            say('FIRING: heartbeat age %.0f s' % a)
            break
        if time.time() >= due:
            say('FIRING: deadline')
            break
        time.sleep(5)
    end_state('deadman')


def logger():
    import day2
    stop = S / 'STOP-D12LOG'
    outp = S / 'd12log.txt'
    last, last_plugs, k = None, None, 0

    def w(*a):
        with outp.open('a', encoding='utf-8') as f:
            f.write(time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a) + '\n')
    while not stop.exists():
        try:
            s = rigx.state()
            msg = (s.get('message') or '')
            import re
            kind = re.sub(r'\d+', '#', msg)[:60]
            key = json.dumps([s['phase'], s['connected'], kind, holds_brief(s), heating_entry(s)])
            if key != last:
                w('HOST phase=%s conn=%s cam=%s light=%s seq=%s msg=%s holds=%s heating=%s' % (
                    s['phase'], s['connected'], (s['power'].get('camera') or {}).get('on'),
                    (s['power'].get('light') or {}).get('on'), s.get('sequence_id'),
                    msg[:160].encode('ascii', 'replace').decode(), json.dumps(holds_brief(s)), json.dumps(heating_entry(s))))
                last = key
            k += 1
            if k % 10 == 0:
                p = plugs()
                pk = [p['camera']['output'], p['light']['output']]
                if pk != last_plugs:
                    w('PLUGS camera/light', json.dumps(p))
                    last_plugs = pk
        except Exception as e:  # noqa: BLE001
            w('ERR', repr(e)[:200])
        time.sleep(3)
    w('stopped')


if __name__ == '__main__':
    op, a = sys.argv[1], sys.argv[2:]
    if op == 'found':
        found()
    elif op == 'settings':
        settings()
    elif op == 'launch':
        launch()
    elif op == 'up':
        up()
    elif op == 'cal':
        cal(a[0], a[1] if len(a) > 1 else CAL_FROM)
    elif op == 'stopcal':
        stopcal(a[0], a[1])
    elif op == 'journal':
        journal(a[0], a[1])
    elif op == 'move':
        move(a[0])
    elif op == 'restore':
        restore()
    elif op == 'deadman':
        deadman(a)
    elif op == 'log':
        logger()
    elif op == 'beat':
        nl.beat(' '.join(a) or 'manual')
    else:
        raise SystemExit(__doc__)
