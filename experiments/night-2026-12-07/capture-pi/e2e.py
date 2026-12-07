"""Capture lane, night of 2026-12-07: the program (C1) on the rig, end to end, and the rig put back.

  python e2e.py found          record the host's whole state as found (found.json, first call only)
  python e2e.py up             camera plug on and connected
  python e2e.py reload         after a controller restart: plan settings, subject, shots, highlight
                               groups, error correction, marks (as found)
  python e2e.py test           two short stacks through the product path (below); deletes them after
  python e2e.py restore        put back what found.json has (marks, exposure, highlight groups, aperture,
                               focus, shots, error correction, managed power, lamp, camera plug)
  python e2e.py program MODE SENTINELS   set the host's warm-up mode (off|rate) and sentinels (on|off)

`test` takes, with the lamp on, single shots, no highlight groups and error correction off (no checker
runs on this PC), from the found start mark at the found step:

  A. 8 planes, sentinels on, the warm-up by hand until the camera has been on one minute longer than
     it has now: the host must wait about 60 s ("camera" stage shown), then take 8 planes and 5 sentinel
     groups (first and middle at the middle, first, middle and last at the end), each under its plane's
     number with tier `sentinel`, the plane after a visit reapproached.
  B. 3 planes, sentinels off, the warm-up by hand 5 minutes longer: Start now (`skip_warm_up`) once the
     camera stage shows; the journal says `skipped`.

Every capture this lane makes is checked to be its own (started after the test began, `capture_kind`
plan, in D:/StrehlCaptures) before it is deleted. Records: C:/strehl-scratch/night/capture/rig/series.jsonl
(copied beside this script when done).
"""
import json
import pathlib
import shutil
import sys
import time

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

SCRATCH = pathlib.Path('C:/strehl-scratch/night/capture/rig')
SCRATCH.mkdir(parents=True, exist_ok=True)
FOUND = SCRATCH / 'found.json'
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
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.0)
    raise RuntimeError('state unreadable', repr(last))


def cmd(op, **p):
    return bench.cmd(op, from_state=state(), **p)


def wait(pred, timeout=120):
    return bench.wait(pred, timeout)


def idle(timeout=200):
    return wait(lambda s: not s['busy'], timeout)


def settled(timeout=200):
    return wait(lambda s: s['editable'] and not s['busy'], timeout)


def brief(s):
    ex = s.get('exposure') or {}
    p = s.get('plan') or {}
    pw = s.get('power') or {}
    return {'phase': s.get('phase'), 'connected': s.get('connected'), 'position': s.get('position'),
            'shots': s.get('shots_per_plane'), 'iso': ex.get('iso'), 'shutter': ex.get('shutter'),
            'f': ex.get('f_number'), 'ec': s.get('error_correction'), 'start': p.get('start'), 'end': p.get('end'),
            'step': p.get('step'), 'highlight': p.get('highlight'),
            'light_on': (pw.get('light') or {}).get('on'), 'camera_on': (pw.get('camera') or {}).get('on'),
            'on_for_s': (pw.get('camera') or {}).get('on_for_s'), 'manage': pw.get('manage_stack'),
            'program': (s.get('program') or {}).get('settings'), 'camera_warmth': s.get('camera_warmth'),
            'capabilities': {k: (s.get('capabilities') or {}).get(k) for k in ('program', 'camera_warm_up', 'sentinels')},
            'message': s.get('message')}


def set_marks(start, end):
    for target, is_start in ((start, True), (end, False)):
        settled()
        cmd('focus', target=target)
        wait(lambda a: not a['busy'] and a.get('position') == target, 90)
        cmd('mark', start=is_start)
        idle()
    s = idle()
    assert (s['plan']['start'], s['plan']['end']) == (start, end), (s['plan']['start'], s['plan']['end'])
    return s


def set_shots(n):
    s = settled()
    if s['shots_per_plane'] != n:
        cmd('pixel_shift', shots=n)
        s = wait(lambda a: not a['busy'] and a.get('shots_per_plane') == n, 90)
    return s


def set_light(on):
    s = state()
    if bool((s['power']['light'] or {}).get('on')) != on:
        cmd('power', device='light', on=on)
        s = wait(lambda a: not a['busy'] and bool((a['power']['light'] or {}).get('on')) == on, 60)
    return s


def set_ec(enabled, max_retakes):
    s = settled()
    if bool(s.get('error_correction')) != enabled:
        cmd('error_correction', enabled=enabled, max_retakes=max_retakes)
        s = idle()
    return s


def warm_rule(mode, minutes=10.0):
    # No law: the host's default (the rig's, 2026-12-07).
    return {'mode': mode, 'max_rate_px_min': 0.2, 'minutes': round(minutes, 3), 'max_wait_min': 20.0}


def found():
    s = idle()
    if FOUND.exists():
        log('found.json exists; not overwritten')
        return
    FOUND.write_text(json.dumps(s, indent=1))
    note({'event': 'found', **brief(s)})
    print(json.dumps(brief(s), indent=1))


def journal(folder):
    return [json.loads(line) for line in open(pathlib.Path(folder) / 'events.jsonl', encoding='utf-8') if line.strip()]


def run_folder(began):
    best = None
    for p in CAPTURES.glob('stack-*'):
        m = p / 'manifest.json'
        if not m.exists():
            continue
        try:
            man = json.loads(m.read_text())
        except (OSError, ValueError):
            continue
        if man.get('capture_kind') == 'plan' and man['started_unix_ms'] / 1000 >= began - 2:
            if best is None or man['started_unix_ms'] > best[0]:
                best = (man['started_unix_ms'], p)
    return best and best[1]


def delete_mine(folder, began):
    p = pathlib.Path(folder)
    assert p.parent.resolve() == CAPTURES.resolve(), p
    man = json.loads((p / 'manifest.json').read_text())
    assert man.get('capture_kind') == 'plan', man.get('capture_kind')
    assert man['started_unix_ms'] / 1000 >= began - 2, (man['started_unix_ms'], began)
    size = sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
    shutil.rmtree(p)
    note({'event': 'deleted', 'folder': str(p), 'bytes': size})
    log('deleted', p, size)


def start_and_watch(skip=False):
    """Start the marked plan with the power kept on; record the starting stages; Start now if asked."""
    s = settled()
    q = s['sequence_id'] + 1
    began = time.time()
    cmd('start', keep_power_on=True)
    seen, skipped = [], None
    while True:
        try:
            a = bench.state()
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
            continue
        st = a.get('starting')
        if st and (not seen or seen[-1]['stage'] != st.get('stage')):
            seen.append({'stage': st.get('stage'), 't': round(time.time() - began, 2), 'camera': st.get('camera'),
                         'seconds': st.get('seconds')})
            log('starting', json.dumps(seen[-1]))
        if skip and skipped is None and st and st.get('stage') == 'camera' and time.time() - began > 5:
            bench.cmd('skip_warm_up', from_state=a)
            skipped = round(time.time() - began, 2)
            log('start now sent at', skipped)
        if a['sequence_id'] == q and not a['busy'] and a['phase'] in ('complete', 'fault', 'stopped', 'disconnected'):
            break
        if time.time() - began > 1800:
            raise RuntimeError('run did not end')
        time.sleep(0.25)
    a = wait(lambda x: (x.get('storage') or {}).get('pending_frames', 0) == 0, 600)
    return began, round(time.time() - began, 2), seen, skipped, a


def check_a(folder, n_planes):
    ev = journal(folder)
    names = [e['event'] for e in ev]
    warm = [e['data'] for e in ev if e['event'] == 'camera_warm_up']
    sentinels = [e['data'] for e in ev if e['event'] == 'sentinel_complete']
    program = [e['data'] for e in ev if e['event'] == 'program']
    groups = [e['data'] for e in ev if e['event'] in ('capture_buffered', 'capture_complete')]
    frames = sorted(pathlib.Path(folder).glob('frame-*'))
    order = [(e['data'].get('tier'), e['data'].get('ordinal')) for e in ev
             if e['event'] in ('capture_buffered', 'capture_complete')]
    tiers = {}
    for g in groups:
        tiers[g.get('tier')] = tiers.get(g.get('tier'), 0) + 1
    ok = {'planes': sum(v for k, v in tiers.items() if k != 'sentinel') == n_planes,
          'sentinel_groups': len(sentinels)}
    return {'events': sorted(set(names)), 'camera_warm_up': warm, 'program': program,
            'sentinels': sentinels, 'frames': len(frames), 'order': order, 'tiers': tiers, 'ok': ok,
            'reapproach': sum(1 for n in names if n == 'reapproach_complete'),
            'finished': [e['data'] for e in ev if e['event'] == 'finished']}


def test():
    f = json.loads(FOUND.read_text())
    p = f['plan']
    s = settled()
    note({'event': 'test-begin', **brief(s)})
    set_light(True)
    set_ec(False, (f.get('retakes') or {}).get('max', 2))
    cmd('highlight', highlight=None)
    idle()
    set_shots(1)
    results = {}
    # A: 8 planes, sentinels, warm-up by hand one minute past the camera's age now.
    set_marks(p['start'], p['start'] + 7 * p['step'])
    s = settled()
    age = (s.get('camera_warmth') or {}).get('age_s') or 0.0
    cmd('camera_warm_up', rule=warm_rule('minutes', age / 60.0 + 1.0))
    idle()
    cmd('sentinels', enabled=True)
    s = idle()
    log('A planned', s['planned'], 'program', json.dumps(s.get('program')))
    note({'event': 'A-planned', 'planned': s['planned'], 'program': s.get('program'),
          'initial_seconds': s.get('initial_seconds'), 'warmth': s.get('camera_warmth')})
    began, wall, seen, _, end = start_and_watch()
    folder = run_folder(began)
    results['A'] = {'wall_s': wall, 'starting': seen, 'phase': end['phase'], 'folder': str(folder),
                    'journal': check_a(folder, 8)}
    note({'event': 'A-done', **results['A']})
    log('A', json.dumps(results['A'])[:2000])
    # B: 3 planes, no sentinels, Start now during a 5-minute warm-up.
    set_marks(p['start'], p['start'] + 2 * p['step'])
    s = settled()
    age = (s.get('camera_warmth') or {}).get('age_s') or 0.0
    cmd('camera_warm_up', rule=warm_rule('minutes', age / 60.0 + 5.0))
    idle()
    cmd('sentinels', enabled=False)
    idle()
    began_b, wall, seen, skipped, end = start_and_watch(skip=True)
    folder_b = run_folder(began_b)
    results['B'] = {'wall_s': wall, 'starting': seen, 'skipped_at_s': skipped, 'phase': end['phase'],
                    'folder': str(folder_b), 'journal': check_a(folder_b, 3)}
    note({'event': 'B-done', **results['B']})
    log('B', json.dumps(results['B'])[:2000])
    (SCRATCH / 'e2e-results.json').write_text(json.dumps(results, indent=1))
    for r, b in ((folder, began), (folder_b, began_b)):
        if r:
            delete_mine(r, b)


def program(mode, sentinels):
    cmd('camera_warm_up', rule=warm_rule(mode, 15.0))
    idle()
    cmd('sentinels', enabled=sentinels == 'on')
    s = idle()
    note({'event': 'program', 'program': s.get('program')})
    print(json.dumps(s.get('program'), indent=1))


def restore():
    f = json.loads(FOUND.read_text())
    p = f['plan']
    e = f.get('exposure') or {}
    s = idle()
    if s['connected']:
        if e.get('f_number') and (s.get('exposure') or {}).get('f_number') != e['f_number']:
            cmd('aperture', f_number=e['f_number'])
            wait(lambda a: not a['busy'] and (a.get('exposure') or {}).get('f_number') == e['f_number'], 60)
        if e.get('shutter') and ((s.get('exposure') or {}).get('shutter'), (s.get('exposure') or {}).get('iso')) != (e['shutter'], e['iso']):
            cmd('exposure', iso=e['iso'], shutter=e['shutter'])
            wait(lambda a: not a['busy'] and (a.get('exposure') or {}).get('shutter') == e['shutter'], 60)
        cmd('highlight', highlight=p.get('highlight'))
        idle()
        set_marks(p['start'], p['end'])
        set_shots(f['shots_per_plane'])
        set_ec(bool(f.get('error_correction')), (f.get('retakes') or {}).get('max', 2))
        if f.get('position') is not None:
            cmd('focus', target=f['position'])
            wait(lambda a: not a['busy'] and a.get('position') == f['position'], 90)
    # Managed power needs a connected camera: before the camera goes off.
    s = idle()
    if bool(s['power']['manage_stack']) != bool(f['power']['manage_stack']):
        cmd('power_plan', enabled=bool(f['power']['manage_stack']))
        wait(lambda a: not a['busy'] and bool(a['power']['manage_stack']) == bool(f['power']['manage_stack']), 60)
    set_light(bool((f['power']['light'] or {}).get('on')))
    want_cam = bool((f['power']['camera'] or {}).get('on'))
    s = state()
    if bool((s['power']['camera'] or {}).get('on')) != want_cam:
        cmd('power', device='camera', on=want_cam)
        wait(lambda a: not a['busy'] and bool((a['power']['camera'] or {}).get('on')) == want_cam, 180)
    s = idle()
    if s['connected'] and not f.get('connected'):
        cmd('disconnect')
        s = wait(lambda a: not a['busy'] and not a['connected'], 60)
    note({'event': 'restore', **brief(s)})
    fe = f.get('exposure') or {}
    se = s.get('exposure') or {}
    for k, a, b in (('plan', s['plan'], p), ('f', se.get('f_number'), fe.get('f_number')),
                    ('shutter', se.get('shutter'), fe.get('shutter')), ('shots', s['shots_per_plane'], f['shots_per_plane']),
                    ('ec', s.get('error_correction'), f.get('error_correction')),
                    ('light', (s['power']['light'] or {}).get('on'), (f['power']['light'] or {}).get('on')),
                    ('camera', (s['power']['camera'] or {}).get('on'), (f['power']['camera'] or {}).get('on')),
                    ('manage', s['power']['manage_stack'], f['power']['manage_stack']),
                    ('position', s.get('position'), f.get('position'))):
        print(k, 'OK' if a == b else 'DIFFERS', '' if a == b else (a, b))


def up():
    """Camera plug on and connected (the rig lane leaves it off)."""
    s = idle()
    if not bool((s['power']['camera'] or {}).get('on')):
        cmd('power', device='camera', on=True)
        s = wait(lambda a: not a['busy'] and bool((a['power']['camera'] or {}).get('on')), 180)
    if not s['connected']:
        for _ in range(6):
            try:
                cmd('connect')
                s = wait(lambda a: not a['busy'], 120)
            except RuntimeError as e:
                log('connect', e)
                time.sleep(5)
                s = idle()
            if s['connected']:
                break
    assert s['connected'], s['message']
    note({'event': 'up', **brief(s)})
    print(json.dumps(brief(s), indent=1))


def reload():
    f = json.loads(FOUND.read_text())
    p = f['plan']
    idle()
    cmd('settings', step=p['step'], settle_ms=p['settle_ms'], approach=p['approach'], capture_timeout_s=p['capture_timeout_s'])
    idle()
    if p.get('subject') is not None:
        cmd('subject', subject=p['subject'])
        idle()
    # The subject sets the box to its outline's bounds: the box found after it.
    cmd('roi', roi=f['roi'])
    idle()
    set_shots(f['shots_per_plane'])
    cmd('highlight', highlight=p.get('highlight'))
    idle()
    set_ec(bool(f.get('error_correction')), (f.get('retakes') or {}).get('max', 2))
    set_marks(p['start'], p['end'])
    a = idle()
    for k in ('plan', 'roi', 'shots_per_plane', 'start_set', 'end_set', 'error_correction'):
        print(k, 'OK' if a.get(k) == f.get(k) else ('DIFFERS', a.get(k), f.get(k)))


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'found':
        found()
    elif op == 'up':
        up()
    elif op == 'reload':
        reload()
    elif op == 'test':
        test()
    elif op == 'restore':
        restore()
    elif op == 'program':
        program(sys.argv[2], sys.argv[3])
    elif op == 'state':
        print(json.dumps(brief(state()), indent=1))
