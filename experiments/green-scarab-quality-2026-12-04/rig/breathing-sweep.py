"""Stopped-down focus sweep: how much does the lens's magnification change per focus unit? Prints no keys.

Single-shot test captures (capture kind "test": the open desktop does not follow, stack or list them) at evenly spaced
focus positions across the green-scarab plan, at a small aperture so neighbouring frames share sharp content, then the
first position again (drift). Aperture, ISO, shutter, shot count and power are restored at the end whatever happens
(camera and light off, "manage power" back on).

  python rig_breathing.py <index.json> [f_number=2200] [count=14] [step=98] [start=19475]
"""
import json
import pathlib
import sys
import time

ROOT = pathlib.Path('C:/dev/blog/death-of-software/projects/strehl')
sys.path.insert(0, str(ROOT / 'outputs/shelly-power-2026-11-18'))
from bench import cmd, state, wait  # noqa: E402

INDEX = pathlib.Path(sys.argv[1])
WANT_F = int(sys.argv[2]) if len(sys.argv) > 2 else 2200
COUNT = int(sys.argv[3]) if len(sys.argv) > 3 else 14
STEP = int(sys.argv[4]) if len(sys.argv) > 4 else 98
START = int(sys.argv[5]) if len(sys.argv) > 5 else 19475
rows = []
T0 = time.time()


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def idle(timeout=90):
    return wait(lambda a: not a['busy'], timeout=timeout)


def shoot(position, note=None):
    s = idle()
    assert s['connected'] and not s['failure'], s['message']
    seq = s['sequence_id'] + 1
    e = s['exposure']
    t = time.time()
    cmd('capture_positions', positions=[position], keep_power_on=True, kind='test')
    wait(lambda a: a['sequence_id'] == seq and a['phase'] == 'capturing', timeout=60)
    s = wait(lambda a: a['sequence_id'] == seq and a['phase'] in ('complete', 'stopped', 'fault', 'disconnected') and not a['busy']
             and not (a.get('storage') or {}).get('pending_frames'), timeout=240)
    assert s['phase'] == 'complete', (s['phase'], s['message'])
    folder = str(pathlib.Path(s['storage']['receipt']['path'].replace('\\\\?\\', '')).parent)
    row = {'position': position, 'iso': e['iso'], 'shutter': e['shutter'], 'f_number': e.get('f_number'), 'shots': s.get('shots_per_plane'),
           'folder': folder, 'wall_seconds': round(time.time() - t, 2), 'started': round(t - T0, 1), 'note': note}
    rows.append(row)
    INDEX.write_text(json.dumps(rows, indent=1))
    log('pos', position, 'f', row['f_number'], 'iso', row['iso'], '%.1f s' % row['wall_seconds'], pathlib.Path(folder).name, note or '')
    return row


before = state()
log('before | phase', before['phase'], 'connected', before['connected'], 'camera', before['power']['camera']['on'], 'light',
    before['power']['light']['on'], 'manage power', before['power']['manage_stack'], 'shots', before.get('shots_per_plane'))
assert not before['busy'] and before['phase'] in ('complete', 'idle', 'ready', 'stopped'), (before['phase'], before['message'])
MANAGE = before['power']['manage_stack']
s = before
if not s['connected']:
    if not s['power']['camera']['on']:
        cmd('power', device='camera', on=True)
    s = wait(lambda a: not a['busy'] and a['connected'], timeout=150)
if not s['power']['light']['on']:
    cmd('power', device='light', on=True)
    s = wait(lambda a: not a['busy'] and a['power']['light']['on'], timeout=60)
    log('light on; warming 60 s')
    time.sleep(60)
s = idle(150)
if s['power']['manage_stack']:
    cmd('power_plan', enabled=False)
    s = wait(lambda a: not a['busy'] and not a['power']['manage_stack'])
s = idle()
e = s['exposure']
ISO, SHUTTER, SHOTS, F = e['iso'], e['shutter'], s['shots_per_plane'], e.get('f_number')
f_options = e.get('f_number_options') or []
iso_options = e.get('iso_options') or []
log('connected | iso', ISO, 'shutter', SHUTTER, 'f', F, 'shots', SHOTS, 'position', s.get('position'), '| f options', f_options, '| iso options',
    iso_options, '| exposure keys', sorted(e.keys()))
try:
    assert s['capabilities'].get('aperture'), 'this controller does not take an aperture'
    f_new = min(f_options, key=lambda v: abs(v - WANT_F))
    stops = 2 * (__import__('math').log2(f_new / F))
    want_iso = ISO * 2 ** stops
    iso_new = min(iso_options, key=lambda v: abs(__import__('math').log2(v / want_iso))) if iso_options else ISO
    if s['shots_per_plane'] != 1:
        cmd('pixel_shift', shots=1)
        wait(lambda a: not a['busy'] and a.get('shots_per_plane') == 1, timeout=60)
    cmd('aperture', f_number=f_new)
    wait(lambda a: not a['busy'] and (a.get('exposure') or {}).get('f_number') == f_new, timeout=40)
    if iso_new != ISO:
        cmd('exposure', iso=iso_new, shutter=SHUTTER)
        wait(lambda a: not a['busy'] and (a.get('exposure') or {}).get('iso') == iso_new, timeout=40)
    s = idle()
    log('sweep at f', s['exposure'].get('f_number'), 'iso', s['exposure']['iso'], 'shutter', s['exposure']['shutter'], 'shots', s['shots_per_plane'],
        '(%.1f stops from f/%.1f)' % (stops, F / 100))
    for i in range(COUNT):
        shoot(START + STEP * i)
    shoot(START, 'first position again')
finally:
    INDEX.write_text(json.dumps(rows, indent=1))
    s = idle(120)
    try:
        if s['connected']:
            if (s.get('exposure') or {}).get('f_number') != F:
                cmd('aperture', f_number=F)
                s = wait(lambda a: not a['busy'] and (a.get('exposure') or {}).get('f_number') == F, timeout=40)
            if (s['exposure']['iso'], s['exposure']['shutter']) != (ISO, SHUTTER):
                cmd('exposure', iso=ISO, shutter=SHUTTER)
                s = wait(lambda a: not a['busy'] and (a.get('exposure') or {}).get('iso') == ISO and (a.get('exposure') or {}).get('shutter') == SHUTTER, timeout=40)
            if s.get('shots_per_plane') != SHOTS:
                cmd('pixel_shift', shots=SHOTS)
                s = wait(lambda a: not a['busy'] and a.get('shots_per_plane') == SHOTS, timeout=60)
            s = idle()
            ex = s['exposure']
            log('restored on the camera | f', ex.get('f_number'), 'iso', ex['iso'], 'shutter', ex['shutter'], 'shots', s.get('shots_per_plane'))
    finally:
        s = state()
        if s['power']['light']['on'] and not before['power']['light']['on']:
            cmd('power', device='light', on=False)
            s = wait(lambda a: not a['busy'] and not a['power']['light']['on'], timeout=60)
        if s['connected'] and MANAGE and not s['power']['manage_stack']:
            cmd('power_plan', enabled=True)
            s = wait(lambda a: not a['busy'] and a['power']['manage_stack'])
        if not before['power']['camera']['on'] and (s['power']['camera']['on'] or s['connected']):
            cmd('power', device='camera', on=False)
            s = wait(lambda a: not a['busy'] and not a['power']['camera']['on'], timeout=150)
    p = s['power']
    log('restored | camera', p['camera']['on'], 'light', p['light']['on'], 'manage power', p['manage_stack'], '| phase', s['phase'])
    log('done in %.0f s' % (time.time() - T0))
