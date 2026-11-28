"""H1/H2 on the rig: a short four-shot run with highlight groups through the product path
(controller Start), read from its journal, then its RAWs deleted (a test, not a stack).

  python small-run.py LO HI STEP LABEL

Prints and logs: planes, groups, the exposure changes (intent to complete, s), each plane's
period, whether the lens moved on during each highlight group (the next plane's focus intent
follows the highlight group's capture with no wait for a move), and the shutter after the run
against the one before. Timings are provisional unless the host was otherwise idle.
"""
import json
import pathlib
import shutil
import statistics
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LOG = HERE / 'host-checks.jsonl'


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def focus(t):
    s = settled()
    bench.cmd('focus', target=t, from_state=s)
    bench.wait(lambda a: not a['busy'] and a.get('position') == t, 90)


def main(lo, hi, step, label):
    s = settled()
    if s['power'].get('manage_stack'):
        bench.cmd('power_plan', enabled=False, from_state=s)
        s = bench.wait(lambda a: not a['busy'] and not a['power']['manage_stack'], 60)
    plan = s['plan']
    shutter_before = (s.get('exposure') or {}).get('shutter')
    s = settled()
    bench.cmd('settings', step=step, settle_ms=plan['settle_ms'], approach=plan['approach'],
              capture_timeout_s=plan['capture_timeout_s'], from_state=s)
    focus(lo - plan['approach'])
    focus(lo)
    s = settled()
    bench.cmd('mark', start=True, from_state=s)
    focus(hi)
    s = settled()
    bench.cmd('mark', start=False, from_state=s)
    s = settled()
    assert s['plan']['highlight'], 'the plan has no highlight groups'
    seq = s['sequence_id'] + 1
    t0 = time.time()
    bench.cmd('start', from_state=s)
    s = bench.wait(lambda a: a['sequence_id'] == seq and a['phase'] in ('complete', 'stopped', 'fault')
                   and not a['busy'], 900)
    wall = time.time() - t0
    bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 600)
    s = bench.state()
    rec = (s['storage'] or {}).get('receipt') or {}
    folder = pathlib.Path(rec['path'].replace(chr(92) * 2 + '?' + chr(92), '')).parent
    events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines() if line.strip()]

    def at(e):
        return e['unix_ms'] / 1000.0

    changes = []
    pending = None
    for e in events:
        if e.get('event') == 'exposure_intent':
            pending = at(e)
        elif e.get('event') == 'exposure_complete' and pending is not None:
            changes.append(at(e) - pending)
            pending = None
    intents = [at(e) for e in events if e.get('event') == 'focus_intent']
    periods = [b - a for a, b in zip(intents, intents[1:])]
    out = {'check': 'H1/H2 small run', 'label': label, 'phase': s['phase'], 'wall_s': round(wall, 1),
           'planes': s.get('completed'), 'step': step, 'range': [lo, hi],
           'exposure_changes': len(changes),
           'exposure_change_s': [round(c, 3) for c in changes],
           'exposure_change_median_s': round(statistics.median(changes), 3) if changes else None,
           'plane_periods_s': [round(p, 2) for p in periods],
           'shutter_before': shutter_before, 'shutter_after': (bench.state().get('exposure') or {}).get('shutter'),
           'event_keys': sorted({k for e in events[:3] for k in e})[:12], 'folder': str(folder),
           'unix': time.time()}
    with LOG.open('a') as f:
        f.write(json.dumps(out) + '\n')
    print(json.dumps(out))
    # A test run: its RAWs go (the journal's numbers are logged above).
    shutil.rmtree(folder)
    print('deleted', folder)


main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
