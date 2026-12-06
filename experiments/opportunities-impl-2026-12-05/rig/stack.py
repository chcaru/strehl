"""Take the loaded plan again at another aperture, through the product path, and put the rig back.

  python stack.py state
  python stack.py run F_NUMBER BASE_SHUTTER HIGHLIGHT_SHUTTER OFFSET LABEL
  python stack.py restore

F_NUMBER is the camera's FNumber value (800 is f/8); shutters are the camera's ShutterSpeed values
((numerator << 16) | denominator: 0.8 s is 524298, 1/8 s is 65544). OFFSET moves both focus marks
(lens units; the survey measured best focus about 10 units lower at f/8 than at f/5.6), so the
stopped-down stack covers the same slab of the subject.

`run` records the state it found in before.json (first run only), turns the lamp on, sets the
aperture, the base exposure, the highlight groups' shutter and the shifted marks, starts the plan
and waits for it to finish. `restore` puts back the marks, exposure, highlight shutter, aperture and
lamp as before.json has them. Scratch: C:/strehl-scratch/impl-2026-12-05/rig.
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/impl-2026-12-05/rig')
OUT.mkdir(parents=True, exist_ok=True)
BEFORE = OUT / 'before.json'
LOG = OUT / 'series.jsonl'


def note(rec):
    rec['unix'] = time.time()
    with LOG.open('a') as f:
        f.write(json.dumps(rec) + '\n')
    print(json.dumps(rec))


def idle(timeout=200):
    return bench.wait(lambda s: not s['busy'], timeout)


def brief(s):
    ex = s.get('exposure') or {}
    p = s['plan']
    return {'phase': s['phase'], 'busy': s['busy'], 'position': s.get('position'), 'shots': s.get('shots_per_plane'),
            'iso': ex.get('iso'), 'shutter': ex.get('shutter'), 'f': ex.get('f_number'), 'ec': s.get('error_correction'),
            'start': p['start'], 'end': p['end'], 'step': p['step'], 'highlight': p.get('highlight'),
            'camera': (s['power']['camera'] or {}).get('on'), 'light': (s['power']['light'] or {}).get('on'),
            'manage': s['power'].get('manage_stack'), 'message': s.get('message')}


def set_marks(start, end):
    for target, is_start in ((start, True), (end, False)):
        bench.cmd('focus', target=target)
        s = bench.wait(lambda a: not a['busy'] and a.get('position') == target, 60)
        bench.cmd('mark', start=is_start)
    s = idle()
    assert (s['plan']['start'], s['plan']['end']) == (start, end), (s['plan']['start'], s['plan']['end'])


def set_light(on):
    s = bench.state()
    if bool((s['power']['light'] or {}).get('on')) != on:
        bench.cmd('power', device='light', on=on)
        idle(60)


def run(f_number, base, high, offset, label):
    s = idle()
    if not BEFORE.exists():
        BEFORE.write_text(json.dumps(brief(s), indent=1))
    b = json.loads(BEFORE.read_text())
    set_light(True)
    bench.cmd('aperture', f_number=f_number)
    idle()
    bench.cmd('exposure', iso=b['iso'], shutter=base)
    idle()
    h = dict(b['highlight'])
    h['shutter'] = high
    bench.cmd('highlight', highlight=h)
    idle()
    set_marks(b['start'] + offset, b['end'] + offset)
    s = idle()
    note({'label': label, 'event': 'start', **brief(s)})
    began = time.time()
    bench.cmd('start')
    bench.wait(lambda a: a['busy'] or a['phase'] not in ('complete', 'ready'), 120)
    s = bench.wait(lambda a: not a['busy'] and a['phase'] in ('complete', 'failed', 'stopped', 'ready', 'error'), 4 * 3600)
    note({'label': label, 'event': 'end', 'wall_seconds': round(time.time() - began), 'folder': s.get('last_capture_dir') or s.get('root'), **brief(s)})


def restore():
    b = json.loads(BEFORE.read_text())
    idle()
    bench.cmd('aperture', f_number=b['f'])
    idle()
    bench.cmd('exposure', iso=b['iso'], shutter=b['shutter'])
    idle()
    bench.cmd('highlight', highlight=b['highlight'])
    idle()
    set_marks(b['start'], b['end'])
    bench.cmd('focus', target=b['position'])
    idle()
    set_light(bool(b['light']))
    note({'label': 'restore', **brief(bench.state())})


def save(path):
    """The host's whole state, before a controller restart (which forgets the plan)."""
    pathlib.Path(path).write_text(json.dumps(idle(), indent=1))


def reload(path):
    """Put back what a controller restart forgot: rig settings, subject, shot mode, highlight groups,
    error correction and both marks."""
    b = json.loads(pathlib.Path(path).read_text())
    p = b['plan']
    s = idle()
    bench.cmd('settings', step=p['step'], settle_ms=p['settle_ms'], approach=p['approach'],
              capture_timeout_s=p['capture_timeout_s'])
    idle()
    bench.cmd('subject', subject=p['subject'])
    idle()
    if s['shots_per_plane'] != b['shots_per_plane']:
        bench.cmd('pixel_shift', shots=b['shots_per_plane'])
        idle()
    bench.cmd('highlight', highlight=p['highlight'])
    idle()
    bench.cmd('error_correction', enabled=bool(b['error_correction']))
    idle()
    set_marks(p['start'], p['end'])
    a = idle()
    for k in ('plan', 'roi', 'shots_per_plane', 'start_set', 'end_set', 'error_correction'):
        assert a[k] == b[k], (k, a[k], b[k])
    print('reloaded', json.dumps(brief(a)))


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'save':
        save(sys.argv[2])
    elif op == 'reload':
        reload(sys.argv[2])
    elif op == 'state':
        print(json.dumps(brief(bench.state())))
    elif op == 'run':
        run(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
    elif op == 'restore':
        restore()
