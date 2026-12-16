"""Lane rig, day 7, session 2 (the Start): ordinary product Starts of one 16-plane stack, then a retake of plane 1.

    python d7start.py wake             the camera powered and connected through the host (Action::Power camera on, as a
                                       connect from rest does); managed power left as the owner keeps it (on)
    python d7start.py plan             the stack's plan: 62 599..62 734 at step 9 (16 planes), settle 500 ms, approach
                                       128, no ladder, no subject outline, the owner's error correction (on, 2), managed
                                       power on; f/8, ISO 100, 1 s, four shots; marks start then end (night 5's order:
                                       the lens is left at the end mark)
    python d7start.py start TAG        Start (keep_power_on, as the phone page; managed power wakes the lamp), followed
                                       to its end; then at once a survey run of 2 four-shot groups at plane 1 (the
                                       retake); then the stack adopted into STREHL_RIG_KEEP; then the journal's events
                                       up to plane 2 with times from the Start

One JSON line a step. Thermostat read before and after the stack and around the retake. Beats the heartbeat every 3 s.
"""
import json
import pathlib
import sys
import time

import nl
from nl import fr, rigx

START, END, STEP = 62599, 62734, 9


def out(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def hms(u):
    return time.strftime('%H:%M:%S', time.localtime(u))


def holds():
    h = rigx.state().get('holds') or {}
    return [(a.get('name'), a.get('state'), a.get('standing')) for a in h.get('active') or []], h.get('alerts') or []


def wake():
    s = rigx.state()
    t0 = time.time()
    if not (s['power']['camera'] or {}).get('on') or not s['connected']:
        rigx.cmd('power', device='camera', on=True)
        nl.event('camera-power-on-command')
    s = rigx.wait(lambda a: a.get('connected') and not a['busy'] and (a.get('exposure') or {}).get('f_number'), 180)
    ex = s.get('exposure') or {}
    p = s['power']['camera'] or {}
    nl.event('camera-connected', on_for_s=p.get('on_for_s'))
    out(step='wake', command=hms(t0), connected=hms(time.time()), on_for_s=p.get('on_for_s'),
        exposure=[ex.get('iso'), ex.get('shutter'), ex.get('f_number')], shots=s.get('shots_per_plane'),
        manage=s['power']['manage_stack'], light=(s['power']['light'] or {}).get('on'), usb=s.get('usb_speed_mbps'))


def plan():
    rigx.settled()
    rigx.cmd('settings', step=STEP, settle_ms=500, approach=128, capture_timeout_s=120); rigx.idle()
    rigx.cmd('highlight', highlight=None); rigx.idle()
    rigx.cmd('subject', subject=None); rigx.idle()
    s = rigx.state()
    if not s.get('error_correction') or (s.get('retakes') or {}).get('max') != 2:
        rigx.cmd('error_correction', enabled=True, max_retakes=2); rigx.idle()
    if not rigx.state()['power']['manage_stack']:
        rigx.cmd('power_plan', enabled=True)
        rigx.wait(lambda a: not a['busy'] and a['power']['manage_stack'], 60)
    rigx.set_aperture(800)
    rigx.set_exposure(100, fr.code_for(1.0))
    rigx.set_shots(4)
    for t, st in ((START, True), (END, False)):
        rigx.settled(); rigx.cmd('focus', target=t)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == t, 300)
        rigx.cmd('mark', start=st); rigx.idle()
    s = rigx.idle()
    p = s['plan']
    ex = s['exposure']
    out(step='plan', start=p['start'], end=p['end'], step_=p['step'], start_set=s.get('start_set'), end_set=s.get('end_set'),
        highlight=p.get('highlight'), subject=p.get('subject'), ec=s.get('error_correction'),
        max_retakes=(s.get('retakes') or {}).get('max'), manage=s['power']['manage_stack'],
        exposure=[ex.get('iso'), ex.get('shutter'), ex.get('f_number')], shots=s.get('shots_per_plane'),
        position=s.get('position'), light=(s['power']['light'] or {}).get('on'))


def events_summary(run, t_start):
    path = pathlib.Path(run) / 'events.jsonl'
    ev = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    keep = []
    for e in ev:
        d = e.get('data') if isinstance(e.get('data'), dict) else {}
        k = e['event']
        o = d.get('ordinal')
        if k in ('focus_intent', 'focus_complete', 'capture_intent', 'capture_buffered') and o is not None and o >= 2:
            continue
        info = {}
        for x in ('name', 'outcome', 'reason', 'ended', 'target', 'ordinal', 'on_for_s', 'known', 'before', 'readback',
                  'seconds', 'completion', 'retake'):
            if x in d:
                info[x] = d[x]
        if k == 'camera_warm_up':
            info = {'outcome': d.get('outcome'), 'wait_s': (d.get('end') or {}).get('wait_s'),
                    'age_s': (d.get('end') or {}).get('age_s'), 'lead_s': d.get('lead_s')}
        if k == 'focus_complete':
            r = d.get('response') or {}
            info = {'ordinal': o, 'before': r.get('before'), 'readback': r.get('readback'), 'seconds': r.get('seconds'),
                    'completion': r.get('completion')}
        if k == 'capture_buffered':
            info = {'ordinal': o, 'lamp_on_for_s': (d.get('lamp') or {}).get('on_for_s'), 'watts': (d.get('lamp') or {}).get('watts')}
        if k == 'capture_intent':
            info = {'ordinal': o}
        if k in ('retake_intent', 'retake_focus'):
            info = {'target': d.get('target'), 'retake': d.get('retake'), 'reason': (d.get('reason') or '')[:140]}
        keep.append((round(e['unix_ms'] / 1000 - t_start, 2), hms(e['unix_ms'] / 1000), k, info))
    return keep


def start(tag):
    s = rigx.idle()
    hs, al = holds()
    th0 = nl.tread('before ' + tag)
    ex = s['exposure']
    out(step='pre', tag=tag, start_set=s.get('start_set'), end_set=s.get('end_set'), position=s.get('position'),
        exposure=[ex.get('iso'), ex.get('shutter'), ex.get('f_number')], shots=s.get('shots_per_plane'),
        light=(s['power']['light'] or {}).get('on'), camera_on_for_s=(s['power']['camera'] or {}).get('on_for_s'),
        manage=s['power']['manage_stack'], holds=hs, alerts=al,
        thermostat=[th0['mode'], th0['target_c'], th0['state'], th0['indoor_c']])
    assert s.get('start_set') and s.get('end_set'), 'marks not set'
    t0 = time.time()
    nl.event('start', tag=tag)
    rigx.cmd('start', keep_power_on=True)
    out(step='start-sent', tag=tag, sent=hms(t0))
    last = None
    seen = False
    run = None
    while True:
        nl.beat('d7start ' + tag)
        s = rigx.state()
        seen = seen or s['busy']
        run = (s.get('retakes') or {}).get('run') or run
        hs = [(a['name'], a['state'], a.get('standing')) for a in (s.get('holds') or {}).get('active') or []]
        key = (s['phase'], tuple(hs), (s.get('message') or '')[:14])
        if key != last:
            out(step='host', phase=s['phase'], msg=(s.get('message') or '')[:150].encode('ascii', 'replace').decode(),
                holds=hs, light=(s['power']['light'] or {}).get('on'))
            last = key
        if seen and not s['busy'] and s['phase'] != 'capturing':
            break
        time.sleep(3)
    t_end = time.time()
    rt = s.get('retakes') or {}
    th1 = nl.tread('after ' + tag)
    out(step='end', tag=tag, run=run, phase=s['phase'], wall_s=round(t_end - t0),
        msg=(s.get('message') or '')[:300].encode('ascii', 'replace').decode(), retakes_off=rt.get('off'),
        thermostat=[th1['mode'], th1['target_c'], th1['state'], th1['indoor_c']])
    # the retake of plane 1, at once
    rtag = tag + '-retake'
    nl.beat('retake ' + tag)
    t1 = time.time()
    fr.run_positions(rtag, [START, START], 800, 100, [fr.code_for(1.0)] * 2, 4,
                     'day7 %s: 2 four-shot groups at plane 1 (%d), 1 s, right after the stack ended' % (tag, START))
    t2 = time.time()
    th2 = nl.tread('after ' + rtag)
    fr.move(rtag)
    nl.complete_rows(rtag)
    rr = [x for x in nl.capture_rows() if x['tag'] == rtag][-1]
    out(step='retake', tag=rtag, folder=rr['folder'], frames=rr.get('frames_on_disk'), gb=rr.get('stored_gb'),
        start=hms(t1), end=hms(t2), after_stack_end_s=round(t1 - t_end),
        thermostat_after=[th2['mode'], th2['target_c'], th2['state'], th2['indoor_c']])
    # the stack, adopted
    folder = pathlib.Path('D:/StrehlCaptures') / run if run else None
    evs = events_summary(folder, t0) if folder and folder.exists() else None
    if folder and folder.exists():
        man = json.loads((folder / 'manifest.json').read_text())
        assert man['started_unix_ms'] / 1000 >= t0 - 5, 'not this Start'
        rec = {'folder': str(folder), 'positions': [START, END, STEP], 'shutters': None, 'shots': 4, 'began_unix': t0,
               'wall_seconds': round(t_end - t0), 'state': rigx.brief(s)}
        fr.register(tag, rec, 'day7 product Start %s: 16 planes %d..%d step %d, 1 s, f/8, ISO 100, EC on'
                    % (tag, START, END, STEP), capture_kind=man.get('capture_kind'))
        fr.move(tag)
        nl.complete_rows(tag)
        r = [x for x in nl.capture_rows() if x['tag'] == tag][-1]
        out(step='adopted', tag=tag, folder=r['folder'], frames=r.get('frames_on_disk'), gb=r.get('stored_gb'))
    for e in evs or []:
        out(step='event', t=e[0], local=e[1], event=e[2], info=e[3])
    hs, al = holds()
    out(step='done', tag=tag, holds=hs, alerts=al)


if __name__ == '__main__':
    nl.night.night_start()
    op = sys.argv[1]
    nl.beat('d7start ' + op)
    if op == 'wake':
        wake()
    elif op == 'plan':
        plan()
    elif op == 'start':
        start(sys.argv[2])
    else:
        raise SystemExit(__doc__)
