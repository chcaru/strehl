"""Lane rig-day2, part 3: data for the next image-quality steps. STREHL_RIG_SCR and STREHL_RIG_KEEP set.

    python p3.py up                       heater held off, camera and lamp on, managed power off (restored later)
    python p3.py wait MINUTES             wait, beating, the thermostat logged every 20 s
    python p3.py dense START END STEP     the dense through-focus stack (fr.dense: runs of at most 40 planes,
                                          f/8 ISO 100 1 s, four-shot, moved to caps/day2 as each ends)
    python p3.py product TAG START END STEP   one plan-kind stack through the host's Start (marks, step), 1 s ISO 100
                                          f/8, no ladder, the host's own settings put back after it
    python p3.py release                  heater back to the mode found (Heat), the furnace's state read back
    python p3.py hold                     heater held off
    python p3.py settle TAG POS AFTER_S RELEASE_AT_S RELEASE_FOR_S   single 1 s RAWs at POS every 20 s; the heater
                                          released at RELEASE_AT_S (or later, once the room reads under the target, at
                                          most 10 min later) for RELEASE_FOR_S, then held off again; frames go on for
                                          AFTER_S after that; thermostat every 20 s
    python p3.py down                     lamp off, camera off through the host; plug read back; managed power on
Every switch goes to switches.jsonl with unix ms; the thermostat to thermostat.jsonl.
"""
import json
import sys
import time

import nl
from nl import fr, night, rigx
import day2

F, ISO, T = 800, 100, 1.0


def connect():
    s = rigx.state()
    if not (s['power']['camera'] or {}).get('on'):
        rigx.cmd('power', device='camera', on=True)
        nl.event('camera', on=True)
    t0 = time.time()
    while time.time() - t0 < 150:
        s = rigx.state()
        if s['connected'] and not s['busy']:
            return s
        if s['phase'] == 'fault':
            raise RuntimeError('camera faulted: ' + s['message'])
        if not s['connected'] and not s['busy'] and time.time() - t0 > 15:
            try:
                rigx.cmd('connect')
            except Exception:  # noqa: BLE001
                pass
        time.sleep(3)
    raise RuntimeError('camera did not connect')


def up():
    nl.beat('p3 up')
    if nl.tread('p3 up')['mode'] != 0:
        nl.heater_switch('off')
    s = connect()
    if s['power']['manage_stack']:
        rigx.cmd('power_plan', enabled=False)
        rigx.wait(lambda a: not a['busy'] and not a['power']['manage_stack'], 60)
        nl.event('managed-power', enabled=False)
    rigx.set_light(True)
    nl.event('lamp', on=True)
    rigx.set_aperture(F)
    rigx.set_exposure(ISO, fr.code_for(T))
    rigx.set_shots(4)
    print(json.dumps(day2.read()))


def wait(minutes):
    hb = nl.Heart()  # noqa: F841
    tl = nl.ThermoLog(20)
    try:
        t_end = time.time() + minutes * 60
        while time.time() < t_end:
            nl.beat('p3 wait')
            time.sleep(5)
    finally:
        tl.end()


def dense(start, end, step):
    hb = nl.Heart()  # noqa: F841
    tl = nl.ThermoLog(20)
    try:
        nl.event('dense-start', start=start, end=end, step=step)
        rows = fr.dense('D2-dense', start, end, step, F, ISO, T)
        nl.complete_rows('D2-dense')
        nl.event('dense-end', chunks=len(rows))
        r = [x for x in nl.capture_rows() if x['tag'] == 'D2-dense']
        print(json.dumps([(x['folder'], x.get('frames_on_disk'), x.get('stored_gb'), x.get('wall_seconds')) for x in r]))
    finally:
        tl.end()


def product(tag, start, end, step):
    hb = nl.Heart()  # noqa: F841
    tl = nl.ThermoLog(20)
    try:
        s0 = rigx.state()
        p0 = s0['plan']
        rigx.set_exposure(ISO, fr.code_for(T))
        rigx.set_shots(4)
        rigx.cmd('highlight', highlight=None)
        rigx.idle()
        rigx.cmd('settings', step=step, settle_ms=p0['settle_ms'], approach=p0['approach'], capture_timeout_s=p0['capture_timeout_s'])
        rigx.idle()
        for target, is_start in ((start, True), (end, False)):
            rigx.settled()
            rigx.cmd('focus', target=target)
            rigx.wait(lambda q: not q['busy'] and q.get('position') == target, 300)
            rigx.cmd('mark', start=is_start)
            rigx.idle()
        s = rigx.idle()
        seq0 = s['sequence_id']
        r0 = nl.tread('product-start ' + tag)
        nl.event('product-start', tag=tag, start=start, end=end, step=step, furnace=r0['state'], mode=r0['mode'])
        began = time.time()
        rigx.cmd('start', keep_power_on=True)
        rigx.wait(lambda q: q['busy'] or q['phase'] not in ('complete', 'ready'), 120)
        while True:
            q = rigx.state()
            nl.beat('product %s %s/%s' % (tag, q.get('completed'), q.get('total')))
            if q.get('sequence_id') == seq0 + 1 and not q['busy'] and q['phase'] in ('complete', 'failed', 'stopped', 'ready', 'fault', 'disconnected'):
                break
            time.sleep(3)
        s = rigx.wait(lambda a: (a.get('storage') or {}).get('pending_frames', 0) == 0, 900)
        folder = None
        for d in rigx.CAPTURES.glob('stack-*'):
            m = d / 'manifest.json'
            if m.exists():
                try:
                    man = json.loads(m.read_text())
                except ValueError:
                    continue
                if man.get('capture_kind') == 'plan' and man['started_unix_ms'] / 1000 >= began - 5:
                    folder = str(d)
        r1 = nl.tread('product-end ' + tag)
        nl.event('product-end', tag=tag, phase=s['phase'], message=s['message'], folder=folder, furnace=r1['state'])
        rec = {'folder': folder, 'positions': [start, end, step], 'shutters': None, 'shots': 4, 'began_unix': began,
               'wall_seconds': round(time.time() - began), 'state': rigx.brief(s)}
        fr.register(tag, rec, 'plan-kind stack through the host Start, 1 s ISO 100 f/8, no ladder', step=step,
                    furnace_at_start=r0['state'], furnace_at_end=r1['state'], heater_mode_at_start=r0['mode'])
        fr.move(tag)
        nl.complete_rows(tag)
        # the owner's plan back: marks, step, ladder (day2 target)
        rigx.cmd('settings', step=day2.TARGET['step'], settle_ms=p0['settle_ms'], approach=p0['approach'],
                 capture_timeout_s=p0['capture_timeout_s'])
        rigx.idle()
        rigx.cmd('highlight', highlight=day2.TARGET['highlight'])
        rigx.idle()
        print(json.dumps({'tag': tag, 'folder': [x['folder'] for x in nl.capture_rows() if x['tag'] == tag][-1],
                          'phase': s['phase'], 'furnace_start_end': [r0['state'], r1['state']]}))
    finally:
        tl.end()


def settle(tag, pos, total_s, release_at_s, release_for_s):
    hb = nl.Heart()  # noqa: F841
    tl = nl.ThermoLog(20)
    code = fr.code_for(T)
    try:
        rigx.settled()
        rigx.cmd('focus', target=pos)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == pos, 300)
        rigx.set_shots(1)
        t0 = time.time()
        nl.event('settle-start', tag=tag, pos=pos, total_s=total_s, release_at_s=release_at_s, release_for_s=release_for_s)
        released = held_again = False
        k = 0
        while not (held_again and time.time() - t0 >= release_at_s + release_for_s + total_s):
            due = t0 + k * 20
            while time.time() < due:
                time.sleep(0.2)
            el = time.time() - t0
            if not released and el >= release_at_s and (room_cold() or el >= release_at_s + 600):
                nl.heater_switch('found')
                released = True
                release_at_s = el          # the release lasts release_for_s from here
            if released and not held_again and el >= release_at_s + release_for_s:
                nl.heater_switch('off')
                held_again = True
            fr.run_positions(tag, [pos], F, ISO, [code], 1, 'settle curve: one 1 s RAW every 20 s', elapsed_s=round(el, 1), k=k,
                             heater_released=released and not held_again)
            nl.beat('settle %s %d' % (tag, k))
            k += 1
            while t0 + k * 20 < time.time() - 1:
                k += 1
        if released and not held_again:
            nl.heater_switch('off')
        fr.move(tag)
        nl.complete_rows(tag)
        nl.event('settle-end', tag=tag, frames=k)
    finally:
        tl.end()
        rigx.set_shots(4)


def pair(start, end, step):
    """Item b: the same product stack twice, back to back: held (the stand settled), then while the furnace
    runs. The heater is released once the room reads under the target (at most 10 min of waiting); stack A
    starts when the thermostat reads the furnace running (at most 2 min more); the heater is held off again
    when A ends."""
    product('D2-b-held', start, end, step)
    hb = nl.Heart()  # noqa: F841
    tl = nl.ThermoLog(10)
    try:
        t0 = time.time()
        while not room_cold() and time.time() - t0 < 600:
            nl.beat('pair: room')
            time.sleep(5)
        nl.heater_switch('found')
        t1 = time.time()
        running = False
        while time.time() - t1 < 120:
            r = nl.tread('pair: furnace?')
            if r['state'] == 1:
                running = True
                break
            nl.beat('pair: furnace')
            time.sleep(5)
        nl.event('pair-release', furnace_running=running, waited_s=round(time.time() - t0))
    finally:
        tl.end()
    try:
        product('D2-b-furnace', start, end, step)
    finally:
        nl.heater_switch('off')


def room_cold():
    """The furnace starts on a release only with the room under the target (read from the thermostat log)."""
    target = json.loads(night.HEATER_FOUND.read_text())['found']['target_c']
    r = [json.loads(x) for x in nl.THERMO.read_text().splitlines() if x.strip()]
    r = [x for x in r if x.get('indoor_c') is not None]
    return bool(r) and r[-1]['indoor_c'] < target


def down():
    s = rigx.state()
    if (s['power']['light'] or {}).get('on'):
        rigx.cmd('power', device='light', on=False)
        rigx.wait(lambda a: not a['busy'] and not (a['power']['light'] or {}).get('on'), 60)
        nl.event('lamp', on=False)
    s = rigx.state()
    if not s['power']['manage_stack'] and s['connected']:
        rigx.cmd('power_plan', enabled=True)
        rigx.wait(lambda a: not a['busy'] and a['power']['manage_stack'], 60)
        nl.event('managed-power', enabled=True)
    s = rigx.state()
    if s['connected'] and (s['power']['camera'] or {}).get('on'):
        rigx.cmd('power', device='camera', on=False)
        rigx.wait(lambda a: not a['busy'] and not (a['power']['camera'] or {}).get('on'), 180)
        nl.event('camera', on=False)
    print(json.dumps(day2.read()), json.dumps(day2.plug('camera')), json.dumps(day2.plug('light')))


if __name__ == '__main__':
    op, a = sys.argv[1], sys.argv[2:]
    nl.beat('p3 ' + op)
    night.night_start()
    if op == 'up':
        up()
    elif op == 'wait':
        wait(float(a[0]))
    elif op == 'dense':
        dense(int(a[0]), int(a[1]), int(a[2]))
    elif op == 'product':
        product(a[0], int(a[1]), int(a[2]), int(a[3]))
    elif op == 'pair':
        pair(int(a[0]), int(a[1]), int(a[2]))
    elif op == 'release':
        print(nl.heater_switch('found'))
    elif op == 'hold':
        print(nl.heater_switch('off'))
    elif op == 'settle':
        settle(a[0], int(a[1]), float(a[2]), float(a[3]), float(a[4]))
    elif op == 'down':
        down()
    else:
        raise SystemExit(__doc__)
