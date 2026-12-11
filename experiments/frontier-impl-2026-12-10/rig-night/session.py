"""Lane rig, night of 2026-12-10/11: the clean 1 s series for "Measure this hold" and a stack through a
furnace start, with the installed host and receiver, by script.

    python session.py found            as found: host (found.json) and thermostat (heater-found.json); reads only
    python session.py beat [NOTE]      touch the heartbeat (between driver runs)
    python session.py up               heater held off, camera on and connected, managed power off, lamp on,
                                       f/8, four-shot, lens to the probe position (every switch in switches.jsonl)
    python session.py run [WAIT_MIN]   control series, furnace series (no gap), keep both, then the stack
    python session.py stack            the stack alone (if `run` stopped after the series)
    python session.py finish           restore as found and read everything back (as-left.json)

The probe (review of c8b, "The night's procedure for step 6"): at POS, one four-shot group at 1 s ISO 100
(the long arm) then one at 1/8 s ISO 800 (the short arm), f/8, one probe every 60 s.
  control  30 min, heater held off throughout
  furnace  H1 10 min held off, R 5 min released (the mode found) while the furnace runs, H2 15 min held off
  stack    a plan-kind four-shot stack at 1 s, ISO 100, f/8 over the marks 55760..56780 at step 23, no ladder,
           heater held off for its first third of planes, then released so the furnace starts; released at
           most 5 min 50 s (then held off again)
Thermostat read every 20 s (every 10 s during the stack) into thermostat.jsonl; switches in switches.jsonl
(unix ms). A file STOP in the scratch folder ends the run after the current probe.
"""
import json
import pathlib
import sys
import time

import nl
from nl import event, fr, night, rigx

POS = 56500
F = 800
LONG_S, LONG_ISO = 1.0, 100
SHORT_S, SHORT_ISO = 0.125, 800
CADENCE = 60.0
STACK = dict(start=55760, end=56780, step=23, t=1.0, iso=100)
FORCE_CAP_S = 350.0
SESSION_CAP_GB = 44.0
D_MIN_GB = 22.0
DEVIATION = []


def session_gb():
    t0 = night.night_start()
    tot = 0
    for r in nl.capture_rows():
        if (r.get('began_unix') or 0) >= t0 - 60:
            p = pathlib.Path(r['folder'])
            if p.exists():
                tot += sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
    # captures still on D: that are not yet registered do not exist in this design (registered on completion)
    return tot / 1e9


def guard():
    d = nl.d_free_gb()
    g = session_gb()
    if d < D_MIN_GB:
        raise RuntimeError('D: free %.1f GB under %.0f GB: stopping' % (d, D_MIN_GB))
    if g > SESSION_CAP_GB:
        raise RuntimeError('session uses %.1f GB, over %.0f GB: stopping' % (g, SESSION_CAP_GB))
    return d, g


def found():
    s = rigx.idle()
    if night.FOUND.exists():
        print('found.json exists; not overwritten')
    else:
        night.FOUND.write_text(json.dumps(s, indent=1))
    rc, r = night.heater('read')
    assert rc == 0 and r, 'thermostat unreadable'
    if not night.HEATER_FOUND.exists():
        night.HEATER_FOUND.write_text(json.dumps({'found': r, 'local': time.strftime('%Y-%m-%d %H:%M:%S')}))
    b = rigx.brief(s)
    out = {'host': b, 'schedule_stage': ((s.get('schedule') or {}).get('job') or {}).get('stage'),
           'program': s.get('program'), 'start_set': s.get('start_set'), 'end_set': s.get('end_set'),
           'plan': {k: s['plan'].get(k) for k in ('start', 'end', 'step', 'settle_ms', 'approach', 'capture_timeout_s', 'highlight')},
           'subject_reference_focus': (s['plan'].get('subject') or {}).get('reference_focus'),
           'roi': s.get('roi'), 'error_correction': s.get('error_correction'), 'retakes_max': (s.get('retakes') or {}).get('max'),
           'thermostat': {k: r.get(k) for k in ('selected_mode', 'target_c', 'equipment_state', 'indoor_c', 'heat_threshold_c',
                                                 'cool_threshold_c', 'display_unit')},
           'd_free_gb': round(nl.d_free_gb(), 2), 'local': time.strftime('%Y-%m-%d %H:%M:%S')}
    (nl.SCR / 'as-found.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def up():
    nl.beat('up')
    night.night_start()
    event('session-up-begin')
    if nl.tread('up')['mode'] != 0:
        nl.heater_switch('off')
    s = rigx.state()
    event('camera-before-up', on=(s['power']['camera'] or {}).get('on'))
    nl.beat('up')
    s = nl.day.up()     # powers the camera on if it is off (one command)    # waits, connects, records found-connected.json, managed power off
    event('connected', usb=s.get('usb_speed_mbps'), manage=s['power']['manage_stack'])
    nl.beat('up')
    rigx.set_light(True)
    event('lamp', on=True)
    rigx.set_aperture(F)
    rigx.set_shots(4)
    rigx.settled()
    rigx.cmd('focus', target=POS)
    s = rigx.wait(lambda q: not q['busy'] and q.get('position') == POS, 180)
    event('lens', position=s['position'])
    print(json.dumps(rigx.brief(s), indent=1))


def probe(tag, series, phase, phase_index, k, due_s, codes):
    common = dict(series=series, phase=phase, phase_index=phase_index, probe=k, probe_due_s=round(due_s, 1), read_heater=False)
    nl.day.run(tag, [POS], F, LONG_ISO, [codes[0]], 4, '%s probe long: %g s ISO %d four-shot, %s' % (series, LONG_S, LONG_ISO, phase),
               arm='long', **common)
    nl.day.run(tag, [POS], F, SHORT_ISO, [codes[1]], 4, '%s probe short: %g s ISO %d four-shot, %s' % (series, SHORT_S, SHORT_ISO, phase),
               arm='short', **common)


def series(tag, name, phases, t_start=None):
    """phases: [(label, heater 'off'|'found', seconds)]. Probes at t_start + k * CADENCE; a switch is made at
    its phase's boundary, before the probe due there. Returns the end time (the next series' start)."""
    codes = (fr.code_for(LONG_S), fr.code_for(SHORT_S))
    event('series-begin', series=name, tag=tag, codes=codes, phases=phases)
    t0 = t_start or time.time()
    bound = t0
    k = 0
    released_at = None
    found_mode = json.loads(night.HEATER_FOUND.read_text())['found']['selected_mode']
    cur = nl.tread('series-begin ' + name)['mode']
    target = json.loads(night.HEATER_FOUND.read_text())['found']['target_c']
    for pi, ph in enumerate(phases):
        label, heat, secs = ph[:3]
        extend_max = ph[3] if len(ph) > 3 else 0
        end = bound + secs
        end0 = end
        want = 0 if heat == 'off' else found_mode
        while time.time() < bound:
            time.sleep(0.2)
        if cur != want:
            nl.heater_switch('off' if heat == 'off' else 'found')
            cur = want
            released_at = time.time() if heat == 'found' else None
        event('phase', series=name, phase=label, index=pi, heater=heat, planned_s=secs)
        while True:
            due = t0 + k * CADENCE
            if due >= end - 1 and extend_max and end - end0 < extend_max and not room_cold(target):
                end += CADENCE
                DEVIATION.append('%s phase %s extended to %.0f s: the room not yet under the target' % (name, label, end - bound))
            if due >= end - 1:
                break
            if released_at and time.time() - released_at > FORCE_CAP_S:
                nl.heater_switch('off')
                DEVIATION.append('release capped at %.0f s in %s' % (FORCE_CAP_S, name))
                released_at = None
                cur = 0
            if nl.stop_requested():
                raise SystemExit('STOP file')
            while time.time() < due:
                time.sleep(0.2)
            d, g = guard()
            probe(tag, name, label, pi, k, due - t0, codes)
            nl.beat('%s probe %d' % (name, k))
            move_all(tag)   # keeps D: flat; between probes, never during one
            late = time.time() - (due + CADENCE)
            if late > 0:
                rigx.log('probe %d overran its cadence by %.1f s' % (k, late))
            k += 1
            # skip ticks that have passed
            while t0 + k * CADENCE < time.time() - 1:
                DEVIATION.append('%s probe tick %d skipped (overrun)' % (name, k))
                k += 1
        if end != end0:
            event('phase-extended', series=name, phase=label, seconds=round(end - bound))
        bound = end
    event('series-end', series=name, probes=k)
    return bound


def room_cold(target):
    r = [json.loads(x) for x in nl.THERMO.read_text().splitlines() if x.strip()]
    r = [x for x in r if x.get('indoor_c') is not None]
    return bool(r) and r[-1]['indoor_c'] < target


def move_all(tag):
    nl.beat('move ' + tag)
    t = time.time()
    fr.move(tag)
    nl.complete_rows(tag)
    rigx.note({'event': 'moved', 'tag': tag, 'seconds': round(time.time() - t, 1), 'd_free_gb': round(nl.d_free_gb(), 1)})


def stack(tag='N-stack'):
    st = STACK
    found_ = json.loads(night.FOUND.read_text())
    p0 = found_['plan']
    guard()
    rigx.set_light(True)
    rigx.set_aperture(F)
    code = fr.code_for(st['t'])
    rigx.set_exposure(st['iso'], code)
    rigx.cmd('highlight', highlight=None)
    rigx.idle()
    s = rigx.settled()
    if s['plan']['step'] != st['step']:
        rigx.cmd('settings', step=st['step'], settle_ms=p0['settle_ms'], approach=p0['approach'], capture_timeout_s=p0['capture_timeout_s'])
        rigx.idle()
    for target, is_start in ((st['start'], True), (st['end'], False)):
        rigx.settled()
        rigx.cmd('focus', target=target)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == target, 120)
        rigx.cmd('mark', start=is_start)
        rigx.idle()
    rigx.set_shots(4)
    s = rigx.idle()
    nl.beat('stack start')
    # the heater is held off from the furnace series' H2; confirm
    r = nl.tread('stack-before')
    if r['mode'] != 0:
        nl.heater_switch('off')
    event('stack-start', shutter_code=code, **{k: v for k, v in rigx.brief(s).items() if k in ('start', 'end', 'step', 'iso', 'shutter', 'f', 'shots')})
    began = time.time()
    load0 = nl.day.load(1.0)
    seq0 = s['sequence_id']
    rigx.cmd('start', keep_power_on=True)
    rigx.wait(lambda q: q['busy'] or q['phase'] not in ('complete', 'ready'), 120)
    released_at = None
    capped = False
    total = None
    while True:
        q = rigx.state()
        nl.beat('stack %s/%s' % (q.get('completed'), q.get('total')))
        # 2026-12-11 01:56: right after `start` the state still carried the last probe's completed 1 / total 1,
        # and the first night stack was released at its first plane. Count only this run's planes.
        mine = q.get('sequence_id') == seq0 + 1 and (q.get('total') or 0) > 1
        total = q.get('total') if mine else total
        done = (q.get('completed') or 0) if mine else 0
        if released_at is None and not capped and mine and total and done >= total / 3.0 and q['busy']:
            nl.heater_switch('found')
            released_at = time.time()
            event('stack-release', completed=done, total=total)
        if released_at and not capped and time.time() - released_at > FORCE_CAP_S:
            nl.heater_switch('off')
            capped = True
            DEVIATION.append('stack release capped at %.0f s (completed %s of %s)' % (FORCE_CAP_S, done, total))
        if not q['busy'] and q['phase'] in ('complete', 'failed', 'stopped', 'ready', 'fault', 'disconnected'):
            break
        time.sleep(2)
    s = rigx.wait(lambda a: (a.get('storage') or {}).get('pending_frames', 0) == 0, 900)
    event('stack-end', phase=s['phase'], message=s['message'], completed=s.get('completed'), total=s.get('total'),
          released_s=round(time.time() - released_at, 1) if released_at else None)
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
    rec = {'folder': folder, 'positions': [st['start'], st['end'], st['step']], 'shutters': None, 'shots': 4, 'began_unix': began,
           'wall_seconds': round(time.time() - began), 'state': rigx.brief(s), 'event': 'product-end'}
    fr.register(tag, rec, 'plan-kind four-shot stack through a furnace start, no ladder', step=st['step'], base_shutter_s=st['t'],
                rungs_s=[], highlight=None, phase=s['phase'], message=s['message'], host_load_pct=load0,
                heater_released_unix_ms=int(released_at * 1000) if released_at else None)
    return s['phase'], folder


def run(wait_min=0.0):
    hb = nl.Heart()
    tl = nl.ThermoLog(20)
    try:
        if wait_min:
            t_end = time.time() + wait_min * 60
            event('wait', minutes=wait_min)
            while time.time() < t_end:
                if nl.stop_requested():
                    raise SystemExit('STOP file')
                nl.beat('waiting')
                time.sleep(2)
        t_next = series('N-control', 'control', [('held', 'off', 1800)])
        t_end = series('N-furnace', 'furnace', [('H1', 'off', 600, 900), ('R', 'found', 300), ('H2', 'off', 900)], t_start=t_next)
        # the stand quiet for at least ten minutes: the furnace's last running read, plus its fan's run-on
        reads = [json.loads(x) for x in nl.THERMO.read_text().splitlines() if x.strip()]
        last_run = max((r['unix_ms'] for r in reads if r.get('state') == 1), default=0) / 1000.0
        quiet_from = last_run + 150
        while time.time() < quiet_from + 600:
            nl.beat('quiet wait')
            time.sleep(2)
        event('quiet', last_running_read_unix_ms=int(last_run * 1000), quiet_s=round(time.time() - quiet_from))
        # the furnace starts on a call only when the room is under the target: in the day series a call 5 min
        # after a 5 min run found it idle. Wait (at most 40 min) for a read under the target found.
        target = json.loads(night.HEATER_FOUND.read_text())['found']['target_c']
        t_w = time.time()
        while time.time() - t_w < 40 * 60:
            r = [json.loads(x) for x in nl.THERMO.read_text().splitlines() if x.strip()]
            r = [x for x in r if x.get('indoor_c') is not None]
            if r and r[-1]['indoor_c'] < target:
                break
            if nl.stop_requested():
                raise SystemExit('STOP file')
            nl.beat('waiting for the room to fall under the target')
            time.sleep(5)
        event('room', indoor_c=r[-1]['indoor_c'] if r else None, target_c=target, waited_s=round(time.time() - t_w))
        tl.end()
        tl = nl.ThermoLog(10)
        ph, folder = stack()
        move_all('N-stack')
        event('done', stack_phase=ph, deviations=DEVIATION)
    finally:
        tl.end()
        (nl.SCR / 'deviations.json').write_text(json.dumps(DEVIATION, indent=1))


def stack_again(tag, step):
    """The stack again after the first night stack was released at its first plane (bug fixed above): hold the
    heater off, wait for ten quiet minutes after the furnace's last running read plus its run-on, and for the room
    to read under the target, then the stack with its release at the first third."""
    hb = nl.Heart()  # noqa: F841
    tl = nl.ThermoLog(20)
    try:
        if nl.tread('stack-again')['mode'] != 0:
            nl.heater_switch('off')
        target = json.loads(night.HEATER_FOUND.read_text())['found']['target_c']
        t_w = time.time()
        while True:
            reads = [json.loads(x) for x in nl.THERMO.read_text().splitlines() if x.strip()]
            last_run = max((r['unix_ms'] for r in reads if r.get('state') == 1), default=0) / 1000.0
            quiet = time.time() - (last_run + 150)
            cold = room_cold(target)
            if quiet >= 600 and cold:
                break
            if time.time() - t_w > 50 * 60:
                raise SystemExit('the room did not fall under the target within 50 min')
            if nl.stop_requested():
                raise SystemExit('STOP file')
            nl.beat('stack-again wait')
            time.sleep(5)
        event('quiet', last_running_read_unix_ms=int(last_run * 1000), quiet_s=round(quiet), room_cold=cold)
        tl.end()
        tl = nl.ThermoLog(10)
        STACK['step'] = step
        ph, folder = stack(tag)
        move_all(tag)
        event('done', stack_phase=ph, deviations=DEVIATION)
    finally:
        tl.end()


def stack_only():
    hb = nl.Heart()  # noqa: F841
    tl = nl.ThermoLog(10)
    try:
        ph, folder = stack()
        move_all('N-stack')
        event('done', stack_phase=ph, deviations=DEVIATION)
    finally:
        tl.end()


def finish():
    nl.beat('finish')
    f = json.loads(night.FOUND.read_text())
    c = json.loads(night.CONNECTED.read_text())
    p0 = f['plan']
    hf = json.loads(night.HEATER_FOUND.read_text())['found']
    rc, r = night.heater('restore')
    event('heater', to='found (finish)', exit=rc, mode=r and r.get('selected_mode'), target_c=r and r.get('target_c'))
    s = rigx.idle()
    if s['connected']:
        if (s['plan']['start'], s['plan']['end']) != (p0['start'], p0['end']):
            for target, is_start in ((p0['start'], True), (p0['end'], False)):
                rigx.settled()
                rigx.cmd('focus', target=target)
                rigx.wait(lambda q: not q['busy'] and q.get('position') == target, 120)
                rigx.cmd('mark', start=is_start)
                rigx.idle()
        night.restore()
    s = night.safe()
    event('safe', lamp=False, camera=False)
    s = rigx.idle()
    if bool(s['power']['manage_stack']) != bool(f['power']['manage_stack']):
        rigx.cmd('power_plan', enabled=bool(f['power']['manage_stack']))
        s = rigx.wait(lambda a: not a['busy'] and bool(a['power']['manage_stack']) == bool(f['power']['manage_stack']), 60)
    time.sleep(3)
    s = rigx.idle()
    b = rigx.brief(s)
    rc, r = night.heater('read')
    checks = [('lamp off', b['light_on'] is False and (b['light_w'] or 0) < 1.0),
              ('camera off', b['camera_on'] is False and (b['camera_w'] or 0) < 1.0),
              ('managed power', b['manage'] == f['power']['manage_stack']),
              ('start', b['start'] == p0['start']), ('end', b['end'] == p0['end']), ('step', b['step'] == p0['step']),
              ('settle/approach/timeout', all(s['plan'].get(k) == p0.get(k) for k in ('settle_ms', 'approach', 'capture_timeout_s'))),
              ('highlight', b['highlight'] == p0['highlight']), ('error correction', b['ec'] == f['error_correction']),
              ('retakes max', (s.get('retakes') or {}).get('max') == (f.get('retakes') or {}).get('max')),
              ('roi', s.get('roi') == f.get('roi')),
              ('subject', (s['plan'].get('subject') or {}).get('reference_focus') == (p0.get('subject') or {}).get('reference_focus')),
              ('schedule stage', ((s.get('schedule') or {}).get('job') or {}).get('stage') == ((f.get('schedule') or {}).get('job') or {}).get('stage')),
              ('warm-up settings', (s.get('program') or {}).get('settings') == (f.get('program') or {}).get('settings')),
              ('heater mode', bool(r) and r.get('selected_mode') == hf['selected_mode']),
              ('heater target', bool(r) and r.get('target_c') == hf['target_c'])]
    out = {'local': time.strftime('%Y-%m-%d %H:%M:%S'), 'host': b, 'thermostat': r,
           'camera_settings_before_power_off': {k: c['exposure'].get(k) for k in ('f_number', 'iso', 'shutter')},
           'checks': {k: bool(v) for k, v in checks}}
    (nl.SCR / 'as-left.json').write_text(json.dumps(out, indent=1))
    for k, v in checks:
        print('CHECK', k, 'OK' if v else 'DIFFERS')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'found':
        found()
    elif op == 'beat':
        nl.beat(' '.join(sys.argv[2:]) or 'manual')
    elif op == 'up':
        up()
    elif op == 'run':
        run(float(sys.argv[2]) if len(sys.argv) > 2 else 0.0)
    elif op == 'stack':
        stack_only()
    elif op == 'stack-again':
        stack_again(sys.argv[2], int(sys.argv[3]))
    elif op == 'finish':
        finish()
    else:
        raise SystemExit(__doc__)
