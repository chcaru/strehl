"""Lane rig, day 10: block A, one calibration run through the test desktop, read and saved.

    python d10cal.py TAG LENS|- calibrate|search [stop-at-light|full]

LENS: the lens is moved there first (`-` leaves it). `calibrate` or `search_whole_travel` is sent; the pass's stage is
read every 3 s. With `stop-at-light` the pass is stopped (`stop_calibration`) as soon as it leaves the sweep (stage
`light` or later) or fails; with `full` it runs to `done` or `failed` (at most 25 min). Then the pass, the readout and
the plan view are saved to <scratch>/cal-TAG.json and summarised in one line; the host's phase is read every 3 s
throughout (a `capturing` phase during the sweep is reported: a sweep must spend no shutter). The standing hold the
pass took is NOT released here (the driver releases it after the reading).
"""
import json
import sys
import time

import desk
import nl
from nl import rigx

SWEEPING = ('aperture', 'search', 'sweep')


def out(**kw):
    kw['at'] = time.strftime('%H:%M:%S')
    print(json.dumps(kw), flush=True)


def snap():
    return desk.capture(desk.snapshot())


def summary(c):
    cal = (c.get('tools') or {}).get('calibration') or {}
    p = cal.get('pass') or {}
    sw = p.get('sweep') or {}
    pv = c.get('plan_view') or {}
    return {'stage': p.get('stage'), 'error': p.get('error'), 'stopped_in': p.get('stopped_in'),
            'sweep_range': sw.get('range'), 'sweep_window': sw.get('window'), 'sweep_positions': sw.get('positions'),
            'busiest': p.get('busiest'), 'lens_cut': p.get('lens_cut'), 'looked': p.get('looked'),
            'readout': (pv.get('calibration') or {}).get('readout'), 'doing': (pv.get('calibration') or {}).get('doing'),
            'summary': (cal.get('result') or {}).get('summary')}


if __name__ == '__main__':
    nl.night.night_start()
    hb = nl.Heart()
    tag, lens, op = sys.argv[1], sys.argv[2], sys.argv[3]
    mode = sys.argv[4] if len(sys.argv) > 4 else 'stop-at-light'
    if lens != '-':
        t = int(lens)
        rigx.settled()
        rigx.cmd('focus', target=t)
        s = rigx.wait(lambda q: not q['busy'] and q.get('position') == t, 200)
        out(step='lens', position=s.get('position'))
    s = rigx.state()
    out(step='before', position=s.get('position'), lens_travel=s.get('lens_travel'),
        holds=[(a['name'], a['state']) for a in (s.get('holds') or {}).get('active') or []])
    t0 = time.time()
    rc, r, err = desk.op('search_whole_travel' if op == 'search' else 'calibrate')
    out(step='sent', op=op, exit=rc, reply=str(r)[:200], err=err[:200])
    stage = None
    phases = set()
    stopped = False
    while time.time() - t0 < 1500:
        nl.beat('d10cal ' + tag)
        hs = rigx.state()
        phases.add(hs['phase'])
        if hs['phase'] == 'capturing' and stage in SWEEPING:
            out(step='CAPTURE-DURING-SWEEP', stage=stage, msg=(hs.get('message') or '')[:120])
        c = snap()
        p = ((c.get('tools') or {}).get('calibration') or {}).get('pass') or {}
        st = p.get('stage')
        if st != stage:
            out(step='stage', stage=st, t=round(time.time() - t0, 1), host_phase=hs['phase'],
                doing=((c.get('plan_view') or {}).get('calibration') or {}).get('doing'))
            stage = st
        if st in ('done', 'failed'):
            break
        if mode == 'stop-at-light' and st not in SWEEPING and st is not None and time.time() - t0 > 5:
            rc, r, err = desk.op('stop_calibration')
            out(step='stopped', at_stage=st, exit=rc, reply=str(r)[:160])
            stopped = True
            time.sleep(3)
            break
        time.sleep(3)
    c = snap()
    (nl.SCR / ('cal-%s.json' % tag)).write_text(json.dumps({'tools.calibration': (c.get('tools') or {}).get('calibration'),
                                                           'plan_view': c.get('plan_view'),
                                                           'stored_raws': c.get('stored_raws')}, indent=1))
    out(step='result', tag=tag, seconds=round(time.time() - t0, 1), host_phases=sorted(phases), stopped=stopped,
        **summary(c))
