"""A full four-shot stack through the product path (controller Start) for the guide-frame
dataset: the 2026-11-28 plan for the re-staged wing (56,870 to 59,880, step 14, a 1/60 s
four-shot highlight group every second plane), at the camera's current base exposure.
The RAWs are kept (a dataset, not a test). Manage power is turned off for the run so the
camera stays on for the guide sweep after it; `rig.py off` puts it back.

  python full-stack.py
"""
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LO, HI, STEP = 56870, 59880, 14
HIGHLIGHT = {'every': 2, 'first_plane': 1, 'last_plane': 4294967295, 'shots': 4, 'shutter': 65596}


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'] and not s.get('command_pending'), timeout)


def focus(t):
    s = settled()
    bench.cmd('focus', target=t, from_state=s)
    bench.wait(lambda a: not a['busy'] and a.get('position') == t, 90)


def main():
    s = settled()
    if s['power'].get('manage_stack'):
        bench.cmd('power_plan', enabled=False, from_state=s)
        bench.wait(lambda a: not a['busy'] and not a['power']['manage_stack'], 60)
    s = settled()
    plan = s['plan']
    bench.cmd('settings', step=STEP, settle_ms=plan['settle_ms'], approach=plan['approach'],
              capture_timeout_s=plan['capture_timeout_s'], from_state=s)
    s = settled()
    bench.cmd('highlight', highlight=HIGHLIGHT, from_state=s)
    focus(LO - plan['approach'])
    focus(LO)
    s = settled()
    bench.cmd('mark', start=True, from_state=s)
    focus(HI)
    s = settled()
    bench.cmd('mark', start=False, from_state=s)
    s = settled()
    print('plan', json.dumps(s['plan'])[:400], 'ec', s.get('error_correction'), 'exposure',
          s['exposure']['iso'], s['exposure']['shutter'], 'shots', s['shots_per_plane'], flush=True)
    assert s['plan']['start'] == LO and s['plan']['end'] == HI and s['plan']['step'] == STEP
    seq = s['sequence_id'] + 1
    t0 = time.time()
    bench.cmd('start', from_state=s)
    s = bench.wait(lambda a: a['sequence_id'] == seq and a['phase'] in ('complete', 'stopped', 'fault')
                   and not a['busy'], 2 * 3600)
    wall = time.time() - t0
    bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 900)
    s = bench.state()
    rec = (s['storage'] or {}).get('receipt') or {}
    folder = pathlib.Path(rec['path'].replace(chr(92) * 2 + '?' + chr(92), '')).parent
    print(json.dumps({'phase': s['phase'], 'planes': s.get('completed'), 'wall_s': round(wall, 1),
                      'folder': str(folder), 'message': s.get('message')}), flush=True)


main()
