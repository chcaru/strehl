"""One stack of the host's plan through the product path (controller Start, receiver on the PC).

  python stack.py prepare [START END]   manage power off for the session, marks set at the plan's
                              own bounds or at the given ones; highlight groups given the plane's shot count
  python stack.py start       Start; waits for the end; prints the capture folder and timings
  python stack.py manage on   manage power back on (camera connected)

The plan's bounds, step, highlight groups and subject are the host's own (the owner's last
calibration); nothing in the plan is changed.
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/opps-2026-11-28/rig')


def settled(timeout=120):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def focus(t):
    settled()
    bench.cmd('focus', target=t)
    bench.wait(lambda a: not a['busy'] and a.get('position') == t, 90)


what = sys.argv[1]
if what == 'prepare':
    s = settled()
    plan = s['plan']
    if s['power'].get('manage_stack'):
        bench.cmd('power_plan', enabled=False)
        s = bench.wait(lambda a: not a['busy'] and not a['power']['manage_stack'], 60)
    lo, hi = plan['start'], plan['end']
    if len(sys.argv) > 3:
        # The calibration's measured range, when the host's marks are stale.
        lo, hi = int(sys.argv[2]), int(sys.argv[3])
    hl = plan.get('highlight')
    if hl and hl.get('shots') != s['shots_per_plane']:
        bench.cmd('highlight', highlight={**hl, 'shots': s['shots_per_plane']})
        settled()
    focus(lo - plan['approach'])
    focus(lo)
    bench.cmd('mark', start=True)
    settled()
    focus(hi)
    bench.cmd('mark', start=False)
    s = settled()
    print(json.dumps({k: s.get(k) for k in ('start_set', 'end_set', 'planned', 'total', 'initial_seconds', 'plan_error',
                                            'storage_required_bytes', 'storage_error')}))
    print(json.dumps(s['plan'])[:400])
    assert s['plan']['start'] == lo and s['plan']['end'] == hi, (s['plan']['start'], s['plan']['end'])
elif what == 'start':
    s = settled()
    seq = s['sequence_id'] + 1
    t0 = time.time()
    bench.cmd('start')
    bench.wait(lambda a: a['sequence_id'] == seq and a['phase'] == 'capturing', 120)
    last = None
    while True:
        s = bench.state()
        row = (s['phase'], s.get('completed'), s.get('total'))
        if row != last and (s.get('completed') or 0) % 10 == 0:
            print(round(time.time() - t0), row, s.get('message'), json.dumps(s.get('retakes'))[:200], flush=True)
            last = row
        if s['sequence_id'] == seq and s['phase'] in ('complete', 'stopped', 'fault', 'disconnected') and not s['busy']:
            break
        time.sleep(2)
    print('ended', s['phase'], s.get('message'), 'in %.0f s' % (time.time() - t0))
    bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 600)
    s = bench.state()
    st = s['storage']
    rec = st.get('receipt') or {}
    folder = str(pathlib.Path(rec['path'].replace(chr(92) * 2 + '?' + chr(92), '')).parent) if rec.get('path') else None
    out = {'folder': folder, 'seconds': time.time() - t0, 'phase': s['phase'], 'completed': s.get('completed'),
           'total': s.get('total'), 'saved_frames': st.get('saved_frames'), 'retakes': s.get('retakes'), 'began_unix': t0}
    with (OUT / 'series.jsonl').open('a') as f:
        f.write(json.dumps({'label': 'stack', **out}) + '\n')
    print(json.dumps(out))
elif what == 'manage':
    on = sys.argv[2] == 'on'
    bench.cmd('power_plan', enabled=on)
    s = bench.wait(lambda a: not a['busy'] and a['power']['manage_stack'] is on, 60)
    print('manage', s['power']['manage_stack'])
