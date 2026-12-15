"""Lane rig, day 7, session 1 (the lamp): fixed-focus blocks of 8 four-shot groups at 62 739 (f/8, ISO 100, 1 s),
survey kind under the standing Heating hold, timed against the lamp and camera switches.

    python d7lamp.py L1 NOT_BEFORE_HHMMSS CAP_HHMMSS   camera powered and connected (day.up, as night 6), then the lamp
                                                      lit; blocks at 0, 2, 4, 6, 8, 10, 14 min after the lamp is lit
    python d7lamp.py L2 CAP_HHMMSS                     lamp off 12 min, camera left on; lamp on; blocks at 0, 2, 4, 6 min
    python d7lamp.py L3 CAP_HHMMSS                     camera off 12 min (standby, then its plug), lamp left on; camera on
                                                      and connected; blocks at 0, 2, 4 min after the camera is powered

Every switch is an event in switches.jsonl (unix ms) and one JSON line here. A block that would end within 4 minutes of
the cap is not started (the phase stops there). A STOP file in the scratch ends the phase between blocks. The stand is
never touched here. Every run is moved to STREHL_RIG_KEEP and named in captures.json.
"""
import json
import sys
import time

import nl
from nl import fr, rigx
import day2

FOCUS = 62739
BLOCK_S = 150          # a block's wall time, generous (night 6: under 2 min)


def out(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def today(hhmmss):
    t = time.localtime()
    h, m, s = map(int, hhmmss.split(':'))
    return time.mktime((t.tm_year, t.tm_mon, t.tm_mday, h, m, s, 0, 0, -1))


def hms(u):
    return time.strftime('%H:%M:%S', time.localtime(u))


def wait_until(u, note):
    while time.time() < u:
        nl.beat(note)
        if nl.stop_requested():
            raise SystemExit('STOP file')
        time.sleep(min(5.0, max(0.1, u - time.time())))


def held():
    h = rigx.state().get('holds') or {}
    return [(a.get('name'), a.get('state'), a.get('standing')) for a in h.get('active') or []], h.get('alerts') or []


def block(tag, what, t_ref, ref_name):
    nl.beat('block ' + tag)
    th0 = nl.tread('before ' + tag)
    t1 = time.time()
    fr.run_positions(tag, [FOCUS] * 8, 800, 100, [fr.code_for(1.0)] * 8, 4, what)
    t2 = time.time()
    nl.beat('moving ' + tag)
    fr.move(tag)
    nl.complete_rows(tag)
    row = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
    th1 = nl.tread('after ' + tag)
    hs, al = held()
    out(step='block', tag=tag, folder=row['folder'], frames=row.get('frames_on_disk'), gb=row.get('stored_gb'),
        start=hms(t1), end=hms(t2), start_after_s=round(t1 - t_ref), after=ref_name,
        thermostat_before=[th0['mode'], th0['target_c'], th0['state'], th0['indoor_c']],
        thermostat_after=[th1['mode'], th1['target_c'], th1['state'], th1['indoor_c']], holds=hs, alerts=al)


def blocks(prefix, minutes, t_ref, ref_name, cap, what):
    for k, m in enumerate(minutes, 1):
        due = t_ref + m * 60
        if max(due, time.time()) + BLOCK_S > cap - 240:
            out(step='cap-stop', note='block at %g min would end within 4 min of the cap: not started' % m)
            return False
        wait_until(due, 'wait %s %g' % (prefix, m))
        block('D7-%s-%d-%gmin' % (prefix, k, m), 'day7 %s block %d: 8 groups at %d, 1 s, about %g min after %s'
              % (prefix, k, FOCUS, m, ref_name), t_ref, ref_name)
    return True


def prepare():
    rigx.set_aperture(800)
    rigx.set_exposure(100, fr.code_for(1.0))
    rigx.set_shots(4)
    rigx.settled()
    rigx.cmd('focus', target=FOCUS)
    s = rigx.wait(lambda q: not q['busy'] and q.get('position') == FOCUS, 180)
    return s


def camera_up():
    nl.beat('camera up')
    t0 = time.time()
    e0 = nl.event('camera-up-command')
    s = nl.day.up()          # powers the camera (its plug) if off, connects, managed power off (as night 6)
    p = s['power']['camera'] or {}
    on_for = p.get('on_for_s')
    t_on = time.time() - float(on_for) if on_for is not None else t0
    ex = s.get('exposure') or {}
    nl.event('camera-connected', on_for_s=on_for, camera_on_unix_ms=int(t_on * 1000))
    out(step='camera-up', command=hms(t0), camera_on=hms(t_on), on_for_s=on_for, connected=hms(time.time()),
        exposure_at_connect=[ex.get('iso'), ex.get('shutter'), ex.get('f_number')], shots=s.get('shots_per_plane'),
        manage=s['power']['manage_stack'], usb=s.get('usb_speed_mbps'))
    return t_on, e0


def lamp(on):
    nl.beat('lamp')
    t0 = time.time()
    rigx.set_light(on)
    t1 = time.time()
    s = rigx.state()
    lw = (s['power']['light'] or {})
    nl.event('lamp', on=on, command_unix_ms=int(t0 * 1000), confirmed_unix_ms=int(t1 * 1000))
    out(step='lamp', on=on, command=hms(t0), confirmed=hms(t1), host_light=lw.get('on'), watts=lw.get('watts'))
    return t0


def camera_off():
    nl.beat('camera off')
    t0 = time.time()
    rigx.cmd('power', device='camera', on=False)
    s = rigx.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 180)
    t1 = time.time()
    p = day2.plug('camera')
    if p['output']:
        p = day2.plug('camera', 'off')
    nl.event('camera-off', command_unix_ms=int(t0 * 1000), confirmed_unix_ms=int(t1 * 1000), plug=p['output'])
    out(step='camera-off', command=hms(t0), confirmed=hms(t1), plug_output=p['output'], watts=p['watts'],
        phase=s['phase'])
    return t1


if __name__ == '__main__':
    nl.night.night_start()
    phase = sys.argv[1]
    hs, al = held()
    out(step='begin', phase=phase, holds=hs, alerts=al)
    assert any(n == 'Heating' and st == 'held' and standing for n, st, standing in hs), 'no standing Heating hold'
    if phase == 'L1':
        not_before, cap = today(sys.argv[2]), today(sys.argv[3])
        wait_until(not_before, 'L1 not before')
        r = nl.tread('L1 begin')
        assert r['state'] == 0 and r['target_c'] == 15, r
        t_cam, _ = camera_up()
        prepare()
        t_lamp = lamp(True)
        blocks('L1', (0, 2, 4, 6, 8, 10, 14), t_lamp, 'the lamp lit (camera powered %s)' % hms(t_cam), cap,
               'L1')
    elif phase == 'L2':
        cap = today(sys.argv[2])
        t_off = lamp(False)
        wait_until(t_off + 12 * 60, 'L2 lamp off')
        rigx.settled()
        t_on = lamp(True)
        blocks('L2', (0, 2, 4, 6), t_on, 'the lamp re-lit (camera warm)', cap, 'L2')
    elif phase == 'L3':
        cap = today(sys.argv[2])
        if time.time() + 12 * 60 + 60 + 2 * 60 + BLOCK_S > cap - 240:
            out(step='cap-stop', note='L3 cannot reach its 2-minute block before the cap: not run')
            sys.exit(0)
        t_off = camera_off()
        wait_until(t_off + 12 * 60, 'L3 camera off')
        t_cam, _ = camera_up()
        prepare()
        blocks('L3', (0, 2, 4), t_cam, 'the camera powered (lamp warm)', cap, 'L3')
    out(step='done', phase=phase)
