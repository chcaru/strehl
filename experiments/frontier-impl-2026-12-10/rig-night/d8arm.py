"""Lane rig, day 8 (2026-12-16): the f/7.1 arms (G1 f/8, G2 f/7.1, G3 f/8) and the short acceptance stacks, as the
owner shoots: the plan set through the test desktop's capture commands, Start through the desktop
(`start_capture`, the owner's managed power), the stack followed to its end.

    python d8arm.py plan ARM              the plan of ARM from <scratch>/arms.json: Start, End, step, highlight,
                                          aperture and shutter (aperture and exposure through the desktop's
                                          capture_command, the plan picker's route); prints the plan view's summary
    python d8arm.py start ARM             Start through the desktop and follow to the end; host lines on change;
                                          the journal's hold, warm-up and first-plane events; thermostat before/after
    python d8arm.py adopt ARM             register the arm's run in captures.json and move it to STREHL_RIG_KEEP
    python d8arm.py view                  the plan view's summary, ends and holds lines

arms.json: {"ARM": {"start": S, "end": E, "step": 8, "f": 800, "iso": 100, "shutter": CODE, "highlight": {...}|null}}
One JSON line a step. Beats the heartbeat every 3 s. Never prints a key or an address.
"""
import json
import pathlib
import sys
import time

import desk
import nl
from nl import fr, rigx

ARMS = nl.SCR / 'arms.json'
RUNS = nl.SCR / 'runs.json'


def out(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def hms(u):
    return time.strftime('%H:%M:%S', time.localtime(u))


def clean(s, n=200):
    return (s or '')[:n].encode('ascii', 'replace').decode()


def rows(s):
    out_ = []
    for a in (s.get('holds') or {}).get('active') or []:
        out_.append({k: a.get(k) for k in ('name', 'state', 'standing', 'taken_by_start', 'ended', 'held_at_unix_ms',
                                            'until_unix_ms', 'kept_until_unix_ms', 'settle_until_unix_ms')})
    return out_


def dcmd(command, pred=None, timeout=120):
    rigx.settled()
    for _ in range(3):   # 14:06: "Workspace changed; read a fresh snapshot" right after a stack: a fresh request
        rc, r, err = desk.cmd(command)
        if rc == 0 or 'Workspace changed' not in str(r):
            break
        time.sleep(2)
    if rc != 0:
        raise RuntimeError('desktop refused %s: %s %s' % (command.get('op'), str(r)[-400:], err[-400:]))
    time.sleep(1.0)
    if pred:
        return rigx.wait(lambda a: not a['busy'] and pred(a), timeout)
    return rigx.idle()


def view():
    j = desk.snapshot()
    c = desk.capture(j)
    pv = c.get('plan_view') or {}
    pf = pv.get('preflight') or {}
    h = pv.get('holds') or {}
    return {'summary': clean(pf.get('summary')), 'ready': pf.get('ready'),
            'blockers': [clean(b.get('sentence'), 160) for b in pf.get('blocker') or pf.get('blockers') or []],
            'ends': (pv.get('footer') or {}).get('ends'), 'caps': h.get('caps'), 'standing': h.get('standing'),
            'held': h.get('held'), 'alerts': h.get('alerts')}


def plan(arm):
    a = json.loads(ARMS.read_text())[arm]
    s = rigx.idle()
    p = s['plan']
    if (p['step'], p['settle_ms'], p['approach'], p['capture_timeout_s']) != (a['step'], 500, 128, 120):
        rigx.cmd('settings', step=a['step'], settle_ms=500, approach=128, capture_timeout_s=120)
        rigx.idle()
    if rigx.state()['plan'].get('highlight') != a['highlight']:
        rigx.cmd('highlight', highlight=a['highlight'])
        rigx.idle()
    s = rigx.state()
    if not s.get('error_correction') or (s.get('retakes') or {}).get('max') != 2:
        rigx.cmd('error_correction', enabled=True, max_retakes=2)
        rigx.idle()
    manage = a.get('manage', True)   # the acceptance stacks keep the camera on between cycles (the root, 13:31)
    if bool(rigx.state()['power']['manage_stack']) != manage:
        rigx.cmd('power_plan', enabled=manage)
        rigx.wait(lambda q: not q['busy'] and bool(q['power']['manage_stack']) == manage, 60)
    ex = rigx.state()['exposure']
    if ex.get('f_number') != a['f']:
        dcmd({'op': 'aperture', 'f_number': a['f']}, lambda q: (q.get('exposure') or {}).get('f_number') == a['f'])
    ex = rigx.state()['exposure']
    if (ex.get('iso'), ex.get('shutter')) != (a['iso'], a['shutter']):
        dcmd({'op': 'exposure', 'iso': a['iso'], 'shutter': a['shutter']},
             lambda q: (q.get('exposure') or {}).get('shutter') == a['shutter'] and (q.get('exposure') or {}).get('iso') == a['iso'])
    if rigx.state().get('shots_per_plane') != a.get('shots', 4):   # night 9: the single-shot arm
        rigx.set_shots(a.get('shots', 4))
    s = rigx.state()
    if (s['plan']['start'], s['plan']['end'], s.get('start_set'), s.get('end_set')) != (a['start'], a['end'], True, True):
        for t, st in ((a['start'], True), (a['end'], False)):
            rigx.settled()
            rigx.cmd('focus', target=t)
            rigx.wait(lambda q: not q['busy'] and q.get('position') == t, 300)
            rigx.cmd('mark', start=st)
            rigx.idle()
    s = rigx.idle()
    p = s['plan']
    ex = s['exposure']
    time.sleep(2)
    out(step='plan', arm=arm, start=p['start'], end=p['end'], step_=p['step'], start_set=s.get('start_set'),
        end_set=s.get('end_set'), highlight=p.get('highlight'), subject=(p.get('subject') or {}).get('reference_focus'),
        ec=s.get('error_correction'), max_retakes=(s.get('retakes') or {}).get('max'), manage=s['power']['manage_stack'],
        exposure=[ex.get('iso'), ex.get('shutter'), ex.get('f_number')], shots=s.get('shots_per_plane'),
        position=s.get('position'), view=view())


def journal(folder, t0):
    path = pathlib.Path(folder) / 'events.jsonl'
    if not path.exists():
        return []
    keep = []
    first_buf = None
    for line in open(path, encoding='utf-8'):
        if not line.strip():
            continue
        e = json.loads(line)
        k = e['event']
        d = e.get('data') if isinstance(e.get('data'), dict) else {}
        o = d.get('ordinal')
        if k in ('focus_intent', 'focus_complete', 'capture_intent', 'capture_buffered', 'capture_complete',
                 'frame_received', 'frame_saved') and o is not None and o >= 2:
            continue
        if k == 'capture_buffered' and first_buf is None:
            first_buf = e
        info = d
        if k == 'capture_buffered':
            info = {'ordinal': o, 'lamp': d.get('lamp')}
        s = json.dumps(info)
        keep.append({'t': round(e['unix_ms'] / 1000 - t0, 2), 'local': hms(e['unix_ms'] / 1000), 'event': k,
                     'data': json.loads(s) if len(s) < 1500 else s[:1500]})
    return keep


def start(arm):
    s = rigx.idle()
    th0 = nl.tread('before ' + arm)
    ex = s['exposure']
    v0 = view()
    out(step='pre', arm=arm, start=s['plan']['start'], end=s['plan']['end'], step_=s['plan']['step'],
        exposure=[ex.get('iso'), ex.get('shutter'), ex.get('f_number')], shots=s.get('shots_per_plane'),
        camera_on=(s['power']['camera'] or {}).get('on'), light=(s['power']['light'] or {}).get('on'),
        manage=s['power']['manage_stack'], rows=rows(s), alerts=(s.get('holds') or {}).get('alerts'),
        thermostat=[th0['mode'], th0['target_c'], th0['state'], th0['indoor_c']], view=v0)
    seq0 = s.get('sequence_id')
    t0 = time.time()
    nl.event('start', tag=arm)
    rc, r, err = desk.op('start_capture', subject='weevil ' + arm)   # 15:35: a desktop started again knows "weevil" already
    out(step='start-sent', arm=arm, sent=hms(t0), exit=rc, reply=clean(json.dumps(r) if not isinstance(r, str) else r, 400),
        err=clean(err, 300))
    if rc != 0:
        raise SystemExit('Start refused')
    last = None
    seen = False
    run = None
    t_first = None
    while True:
        nl.beat('d8 ' + arm)
        s = rigx.state()
        seen = seen or s['busy'] or s.get('sequence_id') != seq0
        run = (s.get('retakes') or {}).get('run') or run
        rw = rows(s)
        key = (s['phase'], json.dumps([(x['state'], x['standing'], x['taken_by_start'], x['kept_until_unix_ms']) for x in rw]),
               clean(s.get('message'), 18), (s['power']['camera'] or {}).get('on'), (s['power']['light'] or {}).get('on'))
        if key != last:
            out(step='host', phase=s['phase'], msg=clean(s.get('message'), 170), rows=rw,
                camera=(s['power']['camera'] or {}).get('on'), light=(s['power']['light'] or {}).get('on'),
                completed=s.get('completed'), total=s.get('total'))
            last = key
        if seen and not s['busy'] and s['phase'] not in ('capturing', 'paused', 'scanning') and time.time() - t0 > 20:
            break
        time.sleep(3)
    t_end = time.time()
    s = rigx.wait(lambda a: (a.get('storage') or {}).get('pending_frames', 0) == 0, 900)
    th1 = nl.tread('after ' + arm)
    out(step='end', arm=arm, run=run, phase=s['phase'], wall_s=round(t_end - t0), end=hms(t_end),
        msg=clean(s.get('message'), 300), rows=rows(s), alerts=(s.get('holds') or {}).get('alerts'),
        camera=(s['power']['camera'] or {}).get('on'), light=(s['power']['light'] or {}).get('on'),
        thermostat=[th1['mode'], th1['target_c'], th1['state'], th1['indoor_c']])
    rr = json.loads(RUNS.read_text()) if RUNS.exists() else {}
    rr[arm] = {'run': run, 't0': t0, 't_end': t_end}
    RUNS.write_text(json.dumps(rr, indent=1))
    folder = pathlib.Path('D:/StrehlCaptures') / run if run else None
    if folder and folder.exists():
        ev = journal(folder, t0)
        (nl.SCR / ('journal-%s.json' % arm)).write_text(json.dumps(ev, indent=1))
        for e in ev:
            if any(w in e['event'] for w in ('hold', 'warm', 'start', 'complete', 'retake', 'stop', 'fail', 'cap', 'power',
                                             'light', 'lamp')) or e['event'] in ('capture_intent', 'capture_buffered'):
                out(step='event', **e)
    out(step='done', arm=arm, view=view())


def wake():
    """The camera on through the host (managed power left on), so the next arm's aperture and exposure can be set."""
    s = rigx.state()
    t0 = time.time()
    if not (s['power']['camera'] or {}).get('on') or not s['connected']:
        rigx.cmd('power', device='camera', on=True)
        nl.event('camera-power-on-command')
    s = rigx.wait(lambda a: a.get('connected') and not a['busy'] and (a.get('exposure') or {}).get('f_number'), 180)
    ex = s.get('exposure') or {}
    out(step='wake', command=hms(t0), connected=hms(time.time()), on_for_s=(s['power']['camera'] or {}).get('on_for_s'),
        exposure=[ex.get('iso'), ex.get('shutter'), ex.get('f_number')], shots=s.get('shots_per_plane'),
        light=(s['power']['light'] or {}).get('on'), rows=rows(s))


def adopt(arm):
    rr = json.loads(RUNS.read_text())[arm]
    folder = pathlib.Path('D:/StrehlCaptures') / rr['run']
    man = json.loads((folder / 'manifest.json').read_text())
    assert man['started_unix_ms'] / 1000 >= rr['t0'] - 5, 'not this Start'
    s = rigx.state()
    a = json.loads(ARMS.read_text()).get(arm) or {}
    rec = {'folder': str(folder), 'positions': [a.get('start'), a.get('end'), a.get('step')], 'shutters': None, 'shots': 4,
           'began_unix': rr['t0'], 'wall_seconds': round(rr['t_end'] - rr['t0']), 'state': rigx.brief(s)}
    fr.register(arm, rec, 'day8 product Start %s: %s' % (arm, json.dumps(a)), capture_kind=man.get('capture_kind'))
    fr.move(arm)
    nl.complete_rows(arm)
    r = [x for x in nl.capture_rows() if x['tag'] == arm][-1]
    out(step='adopted', arm=arm, folder=r['folder'], frames=r.get('frames_on_disk'), gb=r.get('stored_gb'))


if __name__ == '__main__':
    nl.night.night_start()
    op = sys.argv[1]
    nl.beat('d8arm ' + op)
    if op == 'plan':
        plan(sys.argv[2])
    elif op == 'start':
        hb = nl.Heart()  # noqa: F841
        start(sys.argv[2])
    elif op == 'wake':
        wake()
    elif op == 'adopt':
        adopt(sys.argv[2])
    elif op == 'view':
        print(json.dumps(view()))
    else:
        raise SystemExit(__doc__)
