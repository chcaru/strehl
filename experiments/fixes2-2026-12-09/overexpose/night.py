"""The rig night of 2026-12-09 (fix round, rig lane): orchestration. Run only while holding
C:/strehl-scratch/sw/locks/rig.lock (the `lock` step takes it).

  python night.py found                    host state as found (found.json) and the thermostat (heater-found.json)
  python night.py lock | unlock            rig.lock (lane + time)
  python night.py heater off|restore|read  thermostat: record first, switch, verify by reading back
  python night.py arm MINUTES [CADENCE_S]  IDLE warm-up arm from a cold camera: camera + lamp on, connect,
                                           a coarse and a fine single-shot focus survey to find P0, then
                                           warm.py's probes (4 s thermometer + base frame at P0) every
                                           CADENCE_S and three sweeps (P0 +- 72, step 8); otherwise idle
  python night.py focus LO HI STEP [LABEL] one single-shot survey (base exposure) + focus.py map
  python night.py test SHUTTER_S ISO F POS one single RAW (exposure check), kind survey
  python night.py r1 CENTRE T0_S [ARMS]    four-shot sweeps, 30 positions 6 apart centred on CENTRE, ISO 100,
                                           shutter T0 x (N / 5.6)^2 (nearest camera value); each run is
                                           reduced (reduce.py) in the background and its RAWs deleted
  python night.py m1 START END STEP F T_S  a real stack through the product path (marks, step, start);
                                           highlight groups as found, scaled to the base; kept on D:
  python night.py r2 F ROUNDS P1 [P2 ...]  per position, ROUNDS rounds of [1/30 s ISO 800] then
                                           [1/8, 1/4, 1/2, 1 s ISO 100], four-shot; reduced per position
  python night.py e1 START STEP T_CAL T_SHORT [PLANES] [ISO]   the exposure lane's E1 stack (codes are the
                                           camera's shutter values); kept on D:
  python night.py restore                  the camera's own settings and the plan as found
  python night.py safe                     lamp off, camera off (standby, then the plug), verified
  python night.py state

Everything is logged to C:/strehl-scratch/sw/rig2/series.jsonl (rigx.note).
"""
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rigx  # noqa: E402
from rigx import cmd, idle, log, note, settled, state, wait  # noqa: E402

SCR = rigx.SCRATCH
LOCK = pathlib.Path('C:/strehl-scratch/sw/locks/rig.lock')
FOUND = SCR / 'found.json'
CONNECTED = SCR / 'found-connected.json'
HEATER_FOUND = SCR / 'heater-found.json'
NIGHT_START = SCR / 'night-start.txt'
T6_DIR = r'C:\Users\chris\Documents\Codex\2026-11-25\ar\work'
T6_PY = T6_DIR + r'\homekit-venv\Scripts\python.exe'
NEAR_END = 63487
LO_END = 1509


def night_start():
    if not NIGHT_START.exists():
        NIGHT_START.write_text(str(time.time()))
    return float(NIGHT_START.read_text())


def seconds(code):
    n, d = code >> 16, code & 0xFFFF
    return n / d if d else None


def nearest(options, want):
    return min((c for c in options if seconds(c)), key=lambda c: abs(math.log2(seconds(c) / want)))


# ---------------------------------------------------------------- thermostat (never prints secrets)
def t6(op):
    p = subprocess.run([T6_PY, '-I', '-B', '-u', r'.\t6_local.py', op], cwd=T6_DIR, capture_output=True, text=True,
                       timeout=120)
    out = p.stdout.strip().splitlines()
    rec = {'event': 'heater', 'op': op, 'exit': p.returncode, 'stdout_tail': out[-3:] if out else []}
    try:
        rec['reading'] = json.loads(out[-1])['thermostat'] if out else None
    except (ValueError, KeyError, TypeError):
        pass
    note(rec)
    log('thermostat', op, 'exit', p.returncode, rec.get('reading') or rec['stdout_tail'])
    return p.returncode, rec.get('reading')


def heater(op):
    if op == 'read':
        return t6('read')
    if op == 'off':
        rc, r = t6('read')
        assert rc == 0 and r, 'thermostat unreadable: not switching'
        if not HEATER_FOUND.exists():
            HEATER_FOUND.write_text(json.dumps({'found': r, 'local': time.strftime('%Y-%m-%d %H:%M:%S')}))
        rc, _ = t6('off')
        rc2, r2 = t6('read')
        log('heater off: exit', rc, 'read back mode', r2 and r2.get('selected_mode'))
        return rc, r2
    if op == 'restore':
        f = json.loads(HEATER_FOUND.read_text())['found']
        want = {0: 'off', 1: 'heat', 2: 'cool'}[f['selected_mode']]
        rc, _ = t6(want)
        rc2, r2 = t6('read')
        ok = rc2 == 0 and r2 and r2.get('selected_mode') == f['selected_mode'] and r2.get('target_c') == f['target_c']
        log('heater restore to', want, 'exit', rc, 'read back', r2, 'OK' if ok else 'NOT VERIFIED')
        return rc, r2
    raise SystemExit('heater off|restore|read')


# ---------------------------------------------------------------- lock, found
def lock():
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, ('fix round 2 overexposed capture (root, daytime, owner request) ' + time.strftime('%Y-%m-%d %H:%M:%S') + '\n').encode())
    os.close(fd)
    note({'event': 'lock', 'taken': True})
    log('rig.lock taken')


def unlock():
    if LOCK.exists():
        LOCK.unlink()
    note({'event': 'lock', 'taken': False})
    log('rig.lock deleted')


def found():
    s = idle()
    if FOUND.exists():
        log('found.json exists; not overwritten')
    else:
        FOUND.write_text(json.dumps(s, indent=1))
        note({'event': 'found', **rigx.brief(s)})
    print(json.dumps(rigx.brief(s), indent=1))
    heater('read')


# ---------------------------------------------------------------- camera up / safe
def camera_up():
    s = state()
    note({'event': 'up-before', **rigx.brief(s)})
    t_on = time.time()
    if not (s['power']['camera'] or {}).get('on'):
        cmd('power', device='camera', on=True)
        note({'event': 'camera', 'on': True})
    else:
        log('camera already on: NOT a cold start', rigx.power(s))
        note({'event': 'camera-already-on', **rigx.power(s)})
        t_on = time.time() - float((s['power']['camera'] or {}).get('on_for_s') or 0)
    time.sleep(2)
    s = wait(lambda a: not a['busy'], 180)
    if not s['connected']:
        cmd('connect')
        s = wait(lambda a: a['connected'] and not a['busy'], 180)
    s = wait(lambda a: a.get('connected') and not a['busy'] and (a.get('exposure') or {}).get('f_number'), 120)
    if not CONNECTED.exists():
        CONNECTED.write_text(json.dumps(s, indent=1))
        note({'event': 'connected_as_found', **rigx.brief(s)})
    rigx.set_light(True)
    s = settled()
    note({'event': 'connected', 'seconds_after_on': round(time.time() - t_on, 1), **rigx.brief(s)})
    if s['power']['manage_stack']:
        cmd('power_plan', enabled=False)
        s = wait(lambda a: not a['busy'] and not a['power']['manage_stack'], 60)
        note({'event': 'manage-power', 'enabled': False})
    return t_on


def safe():
    """Lamp off, camera off through the host (standby, then the plug); verified from the plug state."""
    s = idle(300)
    if (s['power']['light'] or {}).get('on'):
        cmd('power', device='light', on=False)
        s = wait(lambda a: not a['busy'] and not (a['power']['light'] or {}).get('on'), 60)
        note({'event': 'light', 'on': False})
    s = state()
    if s['connected'] or (s['power']['camera'] or {}).get('on'):
        cmd('power', device='camera', on=False)
        s = wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 180)
    time.sleep(3)
    s = idle()
    p = rigx.power(s)
    note({'event': 'safe', **rigx.brief(s)})
    log('SAFE: camera on', p['camera_on'], p['camera_w'], 'W; light on', p['light_on'], p['light_w'], 'W;', s['message'])
    assert not p['camera_on'] and not p['light_on'], p
    return s


# ---------------------------------------------------------------- runs
def single_run(positions, shutter_code, label, kind='survey'):
    rigx.set_shots(1)
    rec, s = rigx.positions_run(positions, kind=kind, shutters=[shutter_code] * len(positions))
    rec.update({'event': 'single', 'label': label})
    note(rec)
    log(label, len(positions), 'frames', rec['folder'], '%.0f s' % rec['wall_seconds'])
    return rec


def focus_map(folder, out):
    p = subprocess.run([sys.executable, str(HERE / 'focus.py'), folder, str(out)], capture_output=True, text=True, cwd=str(HERE))
    print(p.stdout[-6000:], p.stderr[-2000:], flush=True)
    j = json.loads(pathlib.Path(str(out) + '.json').read_text())
    return j


def textured_centre(j, q=50):
    import numpy as np
    am = np.array(j['argmax'])
    peak = np.array(j['peak'])
    lvl = np.array(j['level'])
    ok = (lvl > 20) & (peak > 0)
    tex = ok & (peak >= np.percentile(peak[ok], 50))
    return float(np.percentile(am[tex], q)), float(np.percentile(am[tex], 10)), float(np.percentile(am[tex], 90))


def clamp(p):
    return int(min(NEAR_END - 2, max(LO_END + 2, round(p))))


def find_focus(base_code, tag):
    lo, hi, step = 57000, NEAR_END - 37, 300
    positions = list(range(lo, hi + 1, step))
    rec = single_run(positions, base_code, 'focus-coarse-' + tag)
    j = focus_map(rec['folder'], SCR / ('focus-coarse-' + tag))
    c, p10, p90 = textured_centre(j)
    note({'event': 'focus-coarse', 'folder': rec['folder'], 'centre': c, 'p10': p10, 'p90': p90})
    log('coarse focus centre', c, 'p10', p10, 'p90', p90)
    if c <= lo + step:
        # the subject sits further out than the near end's 6500 units: look wider, coarser
        rec = single_run(list(range(40000, lo + 1, 700)), base_code, 'focus-coarse2-' + tag)
        j = focus_map(rec['folder'], SCR / ('focus-coarse2-' + tag))
        c, p10, p90 = textured_centre(j)
        note({'event': 'focus-coarse2', 'folder': rec['folder'], 'centre': c, 'p10': p10, 'p90': p90})
        log('wider coarse focus centre', c, 'p10', p10, 'p90', p90)
    fine = [clamp(c + 50 * (i - 6)) for i in range(13)]
    fine = sorted(set(fine))
    rec2 = single_run(fine, base_code, 'focus-fine-' + tag)
    j2 = focus_map(rec2['folder'], SCR / ('focus-fine-' + tag))
    c2, q10, q90 = textured_centre(j2)
    note({'event': 'focus-fine', 'folder': rec2['folder'], 'centre': c2, 'p10': q10, 'p90': q90})
    log('fine focus centre', c2, 'p10', q10, 'p90', q90)
    return clamp(c2), (rec['folder'], rec2['folder'])


# ---------------------------------------------------------------- the idle arm (warm.py, adapted)
ARM_F = 560
ARM_BASE = 65540       # 1/4 s
ARM_LONG = 2621450     # 4 s
ARM_ISO = 100


def arm(minutes=36.0, cadence=180.0, label='idle'):
    t_on = camera_up()
    rigx.set_aperture(ARM_F)
    rigx.set_exposure(ARM_ISO, ARM_BASE)
    p0, folders = find_focus(ARM_BASE, label)
    P0 = p0
    sweep = [clamp(P0 + d) for d in range(-72, 73, 8)]
    note({'event': 'arm-start', 'label': label, 'mode': 'idle', 't_on_unix': t_on, 'minutes': minutes, 'cadence_s': cadence,
          'p0': P0, 'sweep': sweep, 'base_shutter': ARM_BASE, 'long_shutter': ARM_LONG, 'focus_folders': folders})
    end = t_on + minutes * 60
    first_due = time.time() + 5
    k = 0
    sweeps_at = [0.0, minutes / 2, minutes - 1.5]
    done = set()
    try:
        while True:
            due = first_due + k * cadence
            if due > end:
                break
            while time.time() < due:
                time.sleep(min(5, max(0.1, due - time.time())))
            rigx.set_shots(1)
            rec, s = rigx.positions_run([P0, P0], shutters=[ARM_LONG, ARM_BASE])
            rec.update({'event': 'probe', 'label': label, 'k': k, 'minutes_on': round((rec['began_unix'] - t_on) / 60, 3)})
            note(rec)
            log('probe', k, '%.1f min' % rec['minutes_on'], rec['folder'], rigx.power(s))
            for jx, m in enumerate(sweeps_at):
                if jx not in done and (time.time() - t_on) / 60 >= m:
                    r2, s = rigx.positions_run(sweep, shutters=[ARM_BASE] * len(sweep))
                    r2.update({'event': 'sweep', 'label': label, 'k': jx, 'minutes_on': round((r2['began_unix'] - t_on) / 60, 3)})
                    note(r2)
                    log('sweep', jx, '%.1f min' % r2['minutes_on'], r2['folder'], '%.0f s' % r2['wall_seconds'])
                    done.add(jx)
            k += 1
        for jx in range(len(sweeps_at)):
            if jx not in done:
                r2, s = rigx.positions_run(sweep, shutters=[ARM_BASE] * len(sweep))
                r2.update({'event': 'sweep', 'label': label, 'k': jx, 'minutes_on': round((r2['began_unix'] - t_on) / 60, 3)})
                note(r2)
    finally:
        s = state()
        note({'event': 'arm-end', 'label': label, 'probes': k, **rigx.brief(s)})
        log('arm', label, 'ended with', k, 'probes')


# ---------------------------------------------------------------- reduction in the background
def reduce_bg(folder, out, rois):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    logf = open(out / 'reduce.log', 'a')
    p = subprocess.Popen([sys.executable, str(HERE / 'reduce.py'), folder, str(out), '--rois', str(rois), '--workers', '5',
                          '--delete-after', str(night_start() - 60)], stdout=logf, stderr=subprocess.STDOUT, cwd=str(HERE),
                         creationflags=getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
    note({'event': 'reduce-start', 'folder': folder, 'out': str(out), 'pid': p.pid})
    return p


def free_gb():
    return shutil.disk_usage('D:/').free / 2 ** 30


def wait_space(procs, need_gb=25):
    while free_gb() < need_gb and any(p.poll() is None for p in procs):
        log('D: free %.1f GB < %d: waiting for reducers' % (free_gb(), need_gb))
        time.sleep(20)
    assert free_gb() >= need_gb - 10, 'D: too full: %.1f GB' % free_gb()


R1_ARMS = [('f56a', 560, 100), ('f63', 630, 100), ('f71', 710, 100), ('f8', 800, 100), ('f11', 1100, 100),
           ('f11iso', 1100, 400), ('f56b', 560, 100)]


def r1(centre, t0, arms=None):
    rois = SCR / 'rois.json'
    assert rois.exists(), 'write rois.json first'
    rec_path = SCR / 'r1.json'
    rec = json.loads(rec_path.read_text()) if rec_path.exists() else {'runs': []}
    rec.update({'centre': centre, 't0': t0})
    rigx.set_light(True)
    procs = []
    positions = [clamp(centre + 6 * (i - 15)) for i in range(30)]
    for label, f, iso in R1_ARMS:
        if arms and label not in arms:
            continue
        if any(r['label'] == label for r in rec['runs']):
            continue
        wait_space(procs)
        s = rigx.set_aperture(f)
        want = t0 * (f / 560.0) ** 2 * (100.0 / iso)
        code = nearest(s['exposure']['shutter_options'], want)
        rigx.set_exposure(iso, code)
        rigx.set_shots(4)
        log('R1', label, 'f', f, 'iso', iso, 'shutter', seconds(code), 's (wanted %.3f)' % want, positions[0], '..', positions[-1])
        r, s = rigx.positions_run(positions, kind='survey', shutters=[code] * len(positions), timeout=3600)
        r.update({'label': label, 'f_number': f, 'iso': iso, 'shutter_code': code, 'shutter_s': seconds(code), 'event': 'r1'})
        note(r)
        rec['runs'].append(r)
        rec_path.write_text(json.dumps(rec, indent=1))
        log('R1', label, 'done', r['folder'], '%.0f s' % r['wall_seconds'])
        procs.append(reduce_bg(r['folder'], SCR / 'r1' / label, rois))
    for p in procs:
        p.wait()
    log('R1 reductions finished')


def m1(start, end, step, f, t):
    """A real stack (plan kind) through the product path; kept on D:."""
    fnd = json.loads(FOUND.read_text())
    p = fnd['plan']
    s = rigx.set_light(True)
    s = rigx.set_aperture(f)
    code = nearest(s['exposure']['shutter_options'], t)
    rigx.set_exposure(100, code)
    h = dict(p['highlight']) if p.get('highlight') else None
    if h:
        h['shutter'] = nearest(s['exposure']['shutter_options'], seconds(code) / 10)
        if h.get('shorter'):
            h['shorter'] = nearest(s['exposure']['shutter_options'], seconds(code) / 100)
        cmd('highlight', highlight=h)
        idle()
    s = settled()
    if s['plan']['step'] != step:
        cmd('settings', step=step, settle_ms=p['settle_ms'], approach=p['approach'], capture_timeout_s=p['capture_timeout_s'])
        idle()
    for target, is_start in ((start, True), (end, False)):
        settled()
        cmd('focus', target=target)
        wait(lambda a: not a['busy'] and a.get('position') == target, 90)
        cmd('mark', start=is_start)
        idle()
    s = idle()
    rigx.set_shots(4)
    s = idle()
    note({'event': 'm1-start', 'shutter_code': code, 'highlight': h, **rigx.brief(s)})
    log('M1 start', json.dumps(rigx.brief(s)))
    began = time.time()
    cmd('start', keep_power_on=True)
    wait(lambda a: a['busy'] or a['phase'] not in ('complete', 'ready'), 120)
    s = wait(lambda a: not a['busy'] and a['phase'] in ('complete', 'failed', 'stopped', 'ready', 'fault', 'disconnected'), 3 * 3600)
    s = wait(lambda a: (a.get('storage') or {}).get('pending_frames', 0) == 0, 900)
    folder = None
    for q in rigx.CAPTURES.glob('stack-*'):
        m = q / 'manifest.json'
        if m.exists():
            try:
                man = json.loads(m.read_text())
            except ValueError:
                continue
            if man.get('capture_kind') == 'plan' and man['started_unix_ms'] / 1000 >= began - 5:
                folder = str(q)
    note({'event': 'm1-end', 'wall_seconds': round(time.time() - began), 'began_unix': began, 'folder': folder, **rigx.brief(s)})
    log('M1 end', s['phase'], s['message'], folder)


def r2(f, rounds, positions):
    rois = SCR / 'rois.json'
    rigx.set_light(True)
    s = rigx.set_aperture(f)
    opts = s['exposure']['shutter_options']
    longs = [nearest(opts, t) for t in (1 / 8, 1 / 4, 1 / 2, 1.0)]
    frozen = nearest(opts, 1 / 30)
    rec_path = SCR / 'r2.json'
    rec = json.loads(rec_path.read_text()) if rec_path.exists() else {'blocks': []}
    procs = []
    for pi, pos in enumerate(positions):
        if any(b['position'] == pos for b in rec['blocks']):
            continue
        wait_space(procs, 30)
        block = {'position': pos, 'f': f, 'runs': []}
        rigx.set_shots(4)
        folders = []
        for r in range(rounds):
            for iso, codes, tag in ((800, [frozen], 'frozen'), (100, longs, 'long')):
                rigx.set_exposure(iso, codes[0])
                run, s = rigx.positions_run([pos] * len(codes), kind='survey', shutters=codes, timeout=1800)
                run.update({'event': 'r2', 'round': r, 'tag': tag, 'iso': iso, 'shutter_codes': codes, 'position': pos})
                note(run)
                block['runs'].append(run)
                folders.append(run['folder'])
            log('R2 position', pos, 'round', r, 'done')
        rec['blocks'].append(block)
        rec_path.write_text(json.dumps(rec, indent=1))
        if os.environ.get('RIG_DEFER_REDUCE'):
            # 2026-12-09 03:44: reductions are serialised (reduce.lock), so throttling the capture on them
            # stalled the rig; reduce afterwards with `night.py r2reduce`
            continue
        for fo in folders:
            procs.append(reduce_bg(fo, SCR / 'r2' / ('p%d' % pos) / pathlib.Path(fo).name, rois))
            # at most 2 reducers at once
            while sum(p.poll() is None for p in procs) >= 2:
                time.sleep(3)
    for p in procs:
        p.wait()
    log('R2 reductions finished')


def r2reduce(positions=None):
    rec = json.loads((SCR / 'r2.json').read_text())
    rois = SCR / 'rois.json'
    for b in rec['blocks']:
        if positions and b['position'] not in positions:
            continue
        for run in b['runs']:
            out = SCR / 'r2' / ('p%d' % b['position']) / pathlib.Path(run['folder']).name
            if pathlib.Path(run['folder']).exists() and not (out / 'groups.json').exists():
                p = reduce_bg(run['folder'], out, rois)
                p.wait()
    log('R2 deferred reductions finished')


def e2(start, step, t_hi, t_cal, t_short, planes, iso, f):
    """Fix round 2 (2026-12-09 daytime, owner: "over expose the current subject"): E1's layout with the
    base code given explicitly (E1 capped it at 1/2 s) and the aperture set: every plane a base T_HI,
    then T_CAL and T_SHORT groups. Kept on D: (plan kind)."""
    rigx.set_aperture(f)
    s = settled()
    opts = s['exposure']['shutter_options']
    for c in (t_hi, t_cal, t_short):
        assert c in opts, ('shutter code not offered', c)
    global e1_t_hi_override
    e1_t_hi_override = t_hi
    e1(start, step, t_cal, t_short, planes, iso)


e1_t_hi_override = None


def e1(start, step, t_cal, t_short, planes=16, iso=100):
    """The exposure lane's E1: one stack, every plane three groups: base T_hi (nearest 4 x T_cal, at most
    1/2 s), then T_cal, then T_short (highlight every plane; react as found). ISO 100, f/8 (or the camera's
    current aperture if the caller set another). Kept on D: (plan kind)."""
    fnd = json.loads(FOUND.read_text())
    p = fnd['plan']
    s = rigx.set_light(True)
    s = settled()
    opts = s['exposure']['shutter_options']
    want = min(4 * seconds(t_cal), 0.5)
    t_hi = e1_t_hi_override or nearest([c for c in opts if seconds(c) and seconds(c) <= 0.5 + 1e-9], want)
    rigx.set_exposure(iso, t_hi)
    h = {'shutter': t_cal, 'shorter': t_short, 'every': 1, 'first_plane': 1, 'last_plane': 4294967295, 'shots': 4,
         'react': bool((p.get('highlight') or {}).get('react'))}
    cmd('highlight', highlight=h)
    idle()
    s = settled()
    if s['plan']['step'] != step:
        cmd('settings', step=step, settle_ms=p['settle_ms'], approach=p['approach'], capture_timeout_s=p['capture_timeout_s'])
        idle()
    end = clamp(start + step * (planes - 1))
    for target, is_start in ((start, True), (end, False)):
        settled()
        cmd('focus', target=target)
        wait(lambda a: not a['busy'] and a.get('position') == target, 90)
        cmd('mark', start=is_start)
        idle()
    rigx.set_shots(4)
    s = idle()
    note({'event': 'e1-start', 'iso': iso, 't_hi': t_hi, 't_cal': t_cal, 't_short': t_short, 'highlight': h, **rigx.brief(s)})
    log('E1 start', seconds(t_hi), seconds(t_cal), seconds(t_short), start, '..', end, 'step', step)
    began = time.time()
    cmd('start', keep_power_on=True)
    wait(lambda a: a['busy'] or a['phase'] not in ('complete', 'ready'), 120)
    s = wait(lambda a: not a['busy'] and a['phase'] in ('complete', 'failed', 'stopped', 'ready', 'fault', 'disconnected'), 3 * 3600)
    s = wait(lambda a: (a.get('storage') or {}).get('pending_frames', 0) == 0, 900)
    folder = None
    for q in rigx.CAPTURES.glob('stack-*'):
        m = q / 'manifest.json'
        if m.exists():
            try:
                man = json.loads(m.read_text())
            except ValueError:
                continue
            if man.get('capture_kind') == 'plan' and man['started_unix_ms'] / 1000 >= began - 5:
                folder = str(q)
    note({'event': 'e1-end', 'wall_seconds': round(time.time() - began), 'began_unix': began, 'folder': folder, **rigx.brief(s)})
    log('E1 end', s['phase'], s['message'], folder)


def restore():
    f = json.loads(FOUND.read_text())
    c = json.loads(CONNECTED.read_text())
    p = f['plan']
    s = idle()
    assert s['connected'], 'connect first'
    e = c['exposure']
    rigx.set_aperture(e['f_number'])
    rigx.set_exposure(e['iso'], e['shutter'])
    cmd('highlight', highlight=p['highlight'])
    idle()
    cmd('settings', step=p['step'], settle_ms=p['settle_ms'], approach=p['approach'], capture_timeout_s=p['capture_timeout_s'])
    idle()
    if p.get('subject') is not None:
        cmd('subject', subject=p['subject'])
        idle()
    cmd('roi', roi=f['roi'])
    idle()
    if bool(s.get('error_correction')) != bool(f.get('error_correction')):
        cmd('error_correction', enabled=bool(f['error_correction']), max_retakes=(f.get('retakes') or {}).get('max', 2))
        idle()
    rigx.set_shots(c['shots_per_plane'])
    target = c['position']
    cmd('focus', target=target)
    wait(lambda a: not a['busy'] and a.get('position') == target, 90)
    s = idle()
    if bool(s['power']['manage_stack']) != bool(f['power']['manage_stack']):
        cmd('power_plan', enabled=bool(f['power']['manage_stack']))
        s = wait(lambda a: not a['busy'] and bool(a['power']['manage_stack']) == bool(f['power']['manage_stack']), 60)
    s = idle()
    note({'event': 'restore', **rigx.brief(s)})
    q = s['plan']
    rows = [(k, q.get(k), p.get(k)) for k in ('step', 'settle_ms', 'approach', 'capture_timeout_s', 'highlight')]
    rows += [('subject', (q.get('subject') or {}).get('reference_focus'), (p.get('subject') or {}).get('reference_focus')),
             ('roi', s['roi'], f['roi']), ('error_correction', s['error_correction'], f['error_correction']),
             ('manage_stack', s['power']['manage_stack'], f['power']['manage_stack']),
             ('f', s['exposure']['f_number'], e['f_number']), ('iso', s['exposure']['iso'], e['iso']),
             ('shutter', s['exposure']['shutter'], e['shutter']), ('shots', s['shots_per_plane'], c['shots_per_plane']),
             ('position', s['position'], c['position']), ('start_set', s['start_set'], f['start_set']),
             ('end_set', s['end_set'], f['end_set'])]
    for k, a, b in rows:
        print(k, 'OK' if a == b else 'DIFFERS', '' if a == b else (a, b))


if __name__ == '__main__':
    op = sys.argv[1]
    night_start()
    if op == 'found':
        found()
    elif op == 'lock':
        lock()
    elif op == 'unlock':
        unlock()
    elif op == 'heater':
        heater(sys.argv[2])
    elif op == 'arm':
        arm(float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 180.0)
    elif op == 'up':
        camera_up()
    elif op == 'focus':
        lo, hi, st = map(int, sys.argv[2:5])
        code = state()['exposure']['shutter']
        rec = single_run([clamp(v) for v in range(lo, hi + 1, st)], code, 'focus-' + (sys.argv[5] if len(sys.argv) > 5 else 'x'))
        focus_map(rec['folder'], SCR / ('focus-' + (sys.argv[5] if len(sys.argv) > 5 else 'x') + '-' + str(int(time.time()))))
    elif op == 'test':
        t, iso, f, pos = float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
        s = rigx.set_aperture(f)
        code = nearest(s['exposure']['shutter_options'], t)
        rigx.set_exposure(iso, code)
        rec = single_run([clamp(pos)], code, 'test-%g-%d-%d' % (t, iso, f))
        print(rec['folder'])
    elif op == 'r1':
        r1(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4].split(',') if len(sys.argv) > 4 else None)
    elif op == 'm1':
        m1(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]))
    elif op == 'r2':
        r2(int(sys.argv[2]), int(sys.argv[3]), [int(v) for v in sys.argv[4:]])
    elif op == 'r2reduce':
        r2reduce([int(v) for v in sys.argv[2:]])
    elif op == 'e1':
        e1(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]) if len(sys.argv) > 6 else 16,
           int(sys.argv[7]) if len(sys.argv) > 7 else 100)
    elif op == 'e2':
        e2(*[int(v) for v in sys.argv[2:10]])
    elif op == 'restore':
        restore()
    elif op == 'safe':
        safe()
    elif op == 'state':
        print(json.dumps(rigx.brief(state()), indent=1))
    else:
        raise SystemExit(__doc__)
