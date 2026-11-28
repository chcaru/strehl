"""Rig checks of the Pi host changes (improvements implementation, 2026-11-28).

  python host-checks.py restore AT       H10: lens to AT, camera off, camera on: where does it wake
                                          and where does the host put it?
  python host-checks.py drops N A B      H22b: N focus commands alternating A and B, sent as soon as the
                                          last finished, with live view running; counts commands the host
                                          answered 200 and then did not carry out
  python host-checks.py state

Appends one JSON line per check to host-checks.jsonl beside this script.
"""
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LOG = HERE / 'host-checks.jsonl'


def note(rec):
    rec['unix'] = time.time()
    with LOG.open('a') as f:
        f.write(json.dumps(rec) + '\n')
    print(json.dumps(rec), flush=True)


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def camera_on():
    s = bench.state()
    if not (s['power']['camera'] or {}).get('on'):
        bench.cmd('power', device='camera', on=True)
        time.sleep(2)
    s = bench.wait(lambda a: a['connected'] and not a['busy'], 150)
    return s


def camera_off():
    s = settled()
    bench.cmd('power', device='camera', on=False, from_state=s)
    return bench.wait(lambda a: not a['busy'] and not a['connected'], 150)


def restore(at):
    s = camera_on()
    woke_first = s.get('position')
    bench.cmd('focus', target=at)
    s = bench.wait(lambda a: not a['busy'] and a.get('position') == at, 90)
    off = camera_off()
    t0 = time.time()
    s = camera_on()
    note({'check': 'H10 restore', 'asked': at, 'position_before_off': at, 'first_connect_position': woke_first,
          'after_wake_position': s.get('position'), 'lens_restored': s.get('lens_restored'),
          'message': s.get('message'), 'wake_to_ready_s': round(time.time() - t0, 1),
          'off_message': off.get('message')})


def drops(n, a, b):
    s = camera_on()
    sent = dropped = refused = 0
    refusals = []
    for i in range(n):
        target = a if i % 2 == 0 else b
        s = settled()
        try:
            bench.cmd('focus', target=target, from_state=s)
            sent += 1
        except RuntimeError as e:
            refused += 1
            refusals.append(str(e)[:120])
            continue
        s = bench.wait(lambda x: not x['busy'], 60)
        if s.get('position') != target:
            dropped += 1
            refusals.append('dropped: ' + (s.get('message') or '')[:120])
    note({'check': 'H22b drops', 'commands': n, 'answered_200': sent, 'refused': refused, 'dropped_after_200': dropped,
          'targets': [a, b], 'notes': refusals[:10], 'preview_fresh': (bench.state().get('preview') or {}).get('fresh')})


def marks(lo, hi, park):
    """The stale-plan staging of 2026-11-28: marks at LO..HI, the lens parked at PARK."""
    s = camera_on()
    approach = s['plan']['approach']
    for target, start in ((lo - approach, None), (lo, True), (hi, False)):
        s = settled()
        bench.cmd('focus', target=target, from_state=s)
        bench.wait(lambda a: not a['busy'] and a.get('position') == target, 90)
        if start is not None:
            s = settled()
            bench.cmd('mark', start=start, from_state=s)
    s = settled()
    bench.cmd('focus', target=park, from_state=s)
    s = bench.wait(lambda a: not a['busy'] and a.get('position') == park, 90)
    note({'check': 'stale staging', 'plan': {k: s['plan'][k] for k in ('start', 'end', 'step')},
          'start_set': s['start_set'], 'end_set': s['end_set'], 'position': s['position']})


def light(on):
    s = bench.state()
    if (s['power']['light'] or {}).get('on') != on:
        bench.cmd('power', device='light', on=on)
        bench.wait(lambda a: not a['busy'], 60)
    print(json.dumps(bench.state()['power']['light']))


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'marks':
        marks(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    elif what == 'light':
        light(sys.argv[2] == 'on')
    if what == 'restore':
        restore(int(sys.argv[2]))
    elif what == 'drops':
        drops(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    elif what == 'state':
        s = bench.state()
        print(json.dumps({k: s.get(k) for k in ('phase', 'connected', 'busy', 'position', 'lens_restored', 'message',
                                                 'capabilities', 'shots_per_plane')}))
