"""Shared rig helpers (copied 2026-12-09 from fixes-2026-12-09/rig; long-base test, scratch rig3).

Imports the bench module (outputs/shelly-power-2026-11-18/bench.py in the main checkout, read only),
retries state reads (bench.state() can time out for ~6 s mid-capture), and logs every event to
C:/strehl-scratch/sw/rig/series.jsonl with the wall clock.

Nothing here touches the rig on import.
"""
import json
import pathlib
import shutil
import time

import sys
sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

SCRATCH = pathlib.Path('C:/strehl-scratch/frontier/rig')
SCRATCH.mkdir(parents=True, exist_ok=True)
LOG = SCRATCH / 'series.jsonl'
CAPTURES = pathlib.Path('D:/StrehlCaptures')


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def note(rec):
    rec = dict(rec)
    rec['unix'] = time.time()
    rec['local'] = time.strftime('%Y-%m-%d %H:%M:%S')
    with LOG.open('a') as f:
        f.write(json.dumps(rec) + '\n')
    return rec


def state(tries=12):
    last = None
    for _ in range(tries):
        try:
            return bench.state()
        except Exception as e:  # noqa: BLE001 - requests timeouts, connection resets
            last = e
            time.sleep(1.0)
    raise RuntimeError('state unreadable', repr(last))


def cmd(op, **p):
    """One command, sent once (a retried POST could run twice); the state it needs is read with retries."""
    s = state()
    return bench.cmd(op, from_state=s, **p)


def wait(pred, timeout=120):
    return bench.wait(pred, timeout)


def idle(timeout=200):
    return wait(lambda s: not s['busy'], timeout)


def settled(timeout=200):
    return wait(lambda s: s['editable'] and not s['busy'], timeout)


def power(s):
    p = s.get('power') or {}
    cam, light = p.get('camera') or {}, p.get('light') or {}
    return {'camera_on': cam.get('on'), 'camera_w': cam.get('watts'), 'on_for_s': cam.get('on_for_s'),
            'on_for_known': cam.get('on_for_known'), 'light_on': light.get('on'), 'light_w': light.get('watts'),
            'manage': p.get('manage_stack')}


def brief(s):
    ex = s.get('exposure') or {}
    p = s.get('plan') or {}
    pv = s.get('preview') or {}
    return {'phase': s.get('phase'), 'connected': s.get('connected'), 'busy': s.get('busy'), 'position': s.get('position'),
            'shots': s.get('shots_per_plane'), 'iso': ex.get('iso'), 'shutter': ex.get('shutter'), 'f': ex.get('f_number'),
            'ec': s.get('error_correction'), 'start': p.get('start'), 'end': p.get('end'), 'step': p.get('step'),
            'highlight': p.get('highlight'), 'usb': s.get('usb_speed_mbps'),
            'preview_generation': pv.get('generation'), 'preview_age_s': pv.get('age_seconds'),
            'sequence_id': s.get('sequence_id'), 'message': s.get('message'), **power(s)}


def set_shots(n):
    s = settled()
    if s['shots_per_plane'] != n:
        cmd('pixel_shift', shots=n)
        s = wait(lambda a: not a['busy'] and a.get('shots_per_plane') == n, 90)
    return s


def set_exposure(iso, shutter):
    s = settled()
    e = s.get('exposure') or {}
    if (e.get('iso'), e.get('shutter')) != (iso, shutter):
        cmd('exposure', iso=iso, shutter=shutter)
        s = wait(lambda a: not a['busy'] and (a.get('exposure') or {}).get('shutter') == shutter
                 and (a.get('exposure') or {}).get('iso') == iso, 60)
    return s


def set_aperture(f):
    s = settled()
    if (s.get('exposure') or {}).get('f_number') != f:
        cmd('aperture', f_number=f)
        s = wait(lambda a: not a['busy'] and (a.get('exposure') or {}).get('f_number') == f, 60)
    return s


def set_light(on):
    s = state()
    if bool((s['power']['light'] or {}).get('on')) != on:
        cmd('power', device='light', on=on)
        s = wait(lambda a: not a['busy'] and bool((a['power']['light'] or {}).get('on')) == on, 60)
        note({'event': 'light', 'on': on})
    return s


def folder_of(s):
    path = s['storage']['receipt']['path']
    return str(pathlib.Path(path.replace('\\\\?\\', '')).parent)


def positions_run(positions, kind='survey', shutters=None, timeout=1800):
    """One capture_positions run through the product path; returns (record, end state)."""
    s = settled()
    assert s['connected'] and not s.get('failure'), s.get('message')
    expected = s['sequence_id'] + 1
    extra = {'shutters': shutters} if shutters else {}
    began = time.time()
    cmd('capture_positions', positions=positions, keep_power_on=True, kind=kind, **extra)
    # 2026-12-10: the host refuses a run its storage estimate does not fit ("Stack needs up to ... GB")
    # without starting it; the sequence id then never moves. Fail at once instead of waiting it out.
    t0 = time.time()
    while time.time() - t0 < 25:
        a = state()
        if a['sequence_id'] == expected or a['busy']:
            break
        if a.get('storage_error') or 'needs up to' in (a.get('message') or ''):
            raise RuntimeError('host refused the run: ' + str(a.get('storage_error') or a.get('message')))
        time.sleep(1.0)
    else:
        raise RuntimeError('run did not start within 25 s: ' + str(state().get('message')))
    s = wait(lambda a: a['sequence_id'] == expected and a['phase'] in ('complete', 'fault', 'stopped', 'disconnected')
             and not a['busy'], timeout)
    assert s['phase'] == 'complete', (s['phase'], s['message'])
    s = wait(lambda a: (a.get('storage') or {}).get('pending_frames', 0) == 0, 600)
    rec = {'folder': folder_of(s), 'positions': positions, 'shutters': shutters, 'kind': kind,
           'shots': s.get('shots_per_plane'), 'began_unix': began, 'wall_seconds': round(time.time() - began, 2),
           'state': brief(s)}
    return rec, s


def delete_capture(folder, created_after_unix):
    """Delete one capture folder this lane made tonight (never a plan capture, never anything older)."""
    p = pathlib.Path(folder)
    assert p.parent.resolve() == CAPTURES.resolve(), p
    man = json.loads((p / 'manifest.json').read_text())
    assert man.get('capture_kind') in ('survey', 'test'), man.get('capture_kind')
    assert man['started_unix_ms'] / 1000 >= created_after_unix, (man['started_unix_ms'], created_after_unix)
    size = sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
    shutil.rmtree(p)
    note({'event': 'deleted', 'folder': str(p), 'bytes': size})
    return size
