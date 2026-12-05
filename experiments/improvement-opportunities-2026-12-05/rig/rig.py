"""Rig driver for the improvement-opportunities experiments (2026-12-05; adapted from the 2026-11-28 survey).

  python rig.py state            print the host's state
  python rig.py up               camera and light on, connect, record the state found (before.json)
  python rig.py disconnect       controller lets go of the camera (it stays powered) for the lab bridge
  python rig.py connect          controller takes the camera back
  python rig.py light on|off
  python rig.py focus TARGET
  python rig.py test LABEL POSITION [SHOTS]     one test group at a position through the product path
  python rig.py down             restore exposure and shot mode, camera and light off

Scratch state lives in C:/strehl-scratch/opps-2026-12-05/rig (before.json, series.jsonl).
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

OUT = pathlib.Path('C:/strehl-scratch/opps-2026-12-05/rig')
LOG = OUT / 'series.jsonl'


def settled(timeout=120):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def note(rec):
    rec['unix'] = time.time()
    with LOG.open('a') as f:
        f.write(json.dumps(rec) + '\n')


def brief(s):
    ex = s.get('exposure') or {}
    return {'phase': s['phase'], 'connected': s['connected'], 'busy': s['busy'], 'position': s.get('position'),
            'shots': s.get('shots_per_plane'), 'iso': ex.get('iso'), 'shutter': ex.get('shutter'),
            'f': ex.get('f_number'), 'ec': s.get('error_correction'),
            'camera': (s['power']['camera'] or {}).get('on'), 'light': (s['power']['light'] or {}).get('on'),
            'manage': s['power'].get('manage_stack'), 'usb': s.get('usb_speed_mbps'), 'message': s.get('message')}


def up():
    s = bench.state()
    if not (s['power']['camera'] or {}).get('on'):
        bench.cmd('power', device='camera', on=True)
        time.sleep(3)
        bench.wait(lambda a: not a['busy'], 150)
    s = bench.state()
    if not (s['power']['light'] or {}).get('on'):
        bench.cmd('power', device='light', on=True)
        note({'label': 'light', 'on': True})
        bench.wait(lambda a: not a['busy'], 60)
    s = bench.state()
    if not s['connected']:
        bench.cmd('connect')
        s = bench.wait(lambda a: a['connected'] and not a['busy'], 150)
    s = settled()
    p = OUT / 'before.json'
    if not p.exists():
        before = {k: s.get(k) for k in ('position', 'shots_per_plane', 'error_correction', 'plan', 'roi', 'retakes')}
        before['exposure'] = {k: (s.get('exposure') or {}).get(k) for k in ('iso', 'shutter', 'f_number')}
        before['power'] = s['power']
        p.write_text(json.dumps(before, indent=1))
    print(json.dumps(brief(s)))


def down():
    before = json.loads((OUT / 'before.json').read_text())
    s = bench.state()
    if (s['power']['camera'] or {}).get('on') and not s['connected']:
        bench.cmd('connect')
        bench.wait(lambda a: a['connected'] and not a['busy'], 150)
    s = bench.state()
    if s['connected']:
        s = settled()
        ex = before['exposure']
        cur = s.get('exposure') or {}
        if ex.get('iso') and ex.get('shutter') and (cur.get('iso'), cur.get('shutter')) != (ex['iso'], ex['shutter']):
            bench.cmd('exposure', iso=ex['iso'], shutter=ex['shutter'])
            settled()
        if before.get('shots_per_plane') and bench.state()['shots_per_plane'] != before['shots_per_plane']:
            bench.cmd('pixel_shift', shots=before['shots_per_plane'])
            settled()
        if before.get('error_correction') and not bench.state().get('error_correction'):
            bench.cmd('error_correction', enabled=True, max_retakes=(bench.state().get('retakes') or {}).get('max', 2))
            settled()
        print('restored', json.dumps(brief(bench.state())))
    s = bench.state()
    if (s['power']['light'] or {}).get('on'):
        bench.cmd('power', device='light', on=False)
        bench.wait(lambda a: not a['busy'], 60)
    s = bench.state()
    if (s['power']['camera'] or {}).get('on'):
        bench.cmd('power', device='camera', on=False)
        time.sleep(2)
        bench.wait(lambda a: not a['busy'], 150)
    print('down', json.dumps(brief(bench.state())))


def test(label, position, shots=None):
    s = settled()
    if shots and s['shots_per_plane'] != shots:
        bench.cmd('pixel_shift', shots=shots)
        s = settled()
    expected = s['sequence_id'] + 1
    began = time.time()
    bench.cmd('capture_positions', positions=[position], keep_power_on=True, kind='test')
    s = bench.wait(lambda a: a['sequence_id'] == expected and a['phase'] in ('complete', 'fault', 'stopped')
                   and not a['busy'], 400)
    assert s['phase'] == 'complete', s['message']
    bench.wait(lambda a: (a['storage'] or {}).get('pending_frames', 0) == 0, 300)
    s = bench.state()
    path = s['storage']['receipt']['path']
    folder = path.replace(chr(92) * 2 + '?' + chr(92), '').rsplit(chr(92), 1)[0]
    rec = {'label': label, 'folder': folder, 'position': position, 'began_unix': began,
           'wall_seconds': time.time() - began, 'state': brief(s)}
    note(rec)
    print(json.dumps(rec), flush=True)


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'state':
        print(json.dumps(brief(bench.state())))
    elif what == 'up':
        up()
    elif what == 'disconnect':
        bench.ready()
        bench.cmd('disconnect')
        s = bench.wait(lambda a: not a['busy'] and not a['connected'], 60)
        print(json.dumps(brief(s)))
    elif what == 'connect':
        bench.cmd('connect')
        s = bench.wait(lambda a: a['connected'] and not a['busy'], 150)
        print(json.dumps(brief(settled())))
    elif what == 'light':
        on = sys.argv[2] == 'on'
        bench.cmd('power', device='light', on=on)
        note({'label': 'light', 'on': on})
        bench.wait(lambda a: not a['busy'], 60)
        print(json.dumps(brief(bench.state())))
    elif what == 'focus':
        t = int(sys.argv[2])
        settled()
        bench.cmd('focus', target=t)
        print(bench.wait(lambda a: not a['busy'] and a.get('position') == t, 60)['position'])
    elif what == 'test':
        test(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else None)
    elif what == 'down':
        down()
