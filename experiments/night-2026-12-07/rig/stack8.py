"""The butterfly's plan again, stopped down, through the product path; sentinels; and the rig put back.

  python stack8.py found                 record the host's whole state as found (found.json, first call only)
  python stack8.py run F BASE HIGH SHORTER OFFSET LABEL
  python stack8.py sentinel LABEL STACK_FOLDER     first, middle and last plane again (four-shot, base shutter)
  python stack8.py restore               put back everything found.json has (marks, exposure, highlight
                                         groups, aperture, focus, shot count, error correction, managed
                                         power, lamp, camera plug)
  python stack8.py reload                after a controller restart: plan settings, subject, marks (then restore)

Adapted from experiments/opportunities-impl-2026-12-05/rig/stack.py. Differences: the stack starts with
keep_power_on (managed power would switch the camera off after it, and the sentinels follow); the
highlight groups' `shorter` reaction shutter is scaled with the others; the folder is found from the
capture's own manifest. F is the camera's FNumber value (800 = f/8); shutters are the camera's
ShutterSpeed values ((numerator << 16) | denominator). OFFSET moves both marks (lens units).
"""
import json
import pathlib
import sys
import time

import rigx
from rigx import cmd, idle, log, note, settled, state, wait

FOUND = rigx.SCRATCH / 'found.json'
# The butterfly f/5.6 stack's exposure (stack-1796590004308-2293 manifest), used where the state found
# carries none (camera off when found).
KNOWN = {'iso': 100, 'shutter': 327690, 'f_number': 560}


def exposure_found(f):
    e = dict(KNOWN)
    e.update({k: v for k, v in (f.get('exposure') or {}).items() if k in KNOWN and v})
    return e


def found():
    s = idle()
    if FOUND.exists():
        log('found.json exists; not overwritten')
        return
    FOUND.write_text(json.dumps(s, indent=1))
    note({'event': 'found', **rigx.brief(s)})
    print(json.dumps(rigx.brief(s), indent=1))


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


def newest_plan_capture(after_unix):
    best = None
    for p in rigx.CAPTURES.glob('stack-*'):
        m = p / 'manifest.json'
        if not m.exists():
            continue
        try:
            man = json.loads(m.read_text())
        except (OSError, ValueError):
            continue
        if man.get('capture_kind') == 'plan' and man['started_unix_ms'] / 1000 >= after_unix:
            if best is None or man['started_unix_ms'] > best[0]:
                best = (man['started_unix_ms'], str(p))
    return best and best[1]


def run(f_number, base, high, shorter, offset, label):
    f = json.loads(FOUND.read_text())
    p = f['plan']
    iso = exposure_found(f)['iso']
    s = idle()
    rigx.set_light(True)
    rigx.set_aperture(f_number)
    rigx.set_exposure(iso, base)
    h = dict(p['highlight'])
    h['shutter'] = high
    if h.get('shorter'):
        h['shorter'] = shorter
    cmd('highlight', highlight=h)
    idle()
    s = set_marks(p['start'] + offset, p['end'] + offset)
    rigx.set_shots(f['shots_per_plane'])
    s = idle()
    note({'event': 'stack-start', 'label': label, 'offset': offset, **rigx.brief(s)})
    log('start', json.dumps(rigx.brief(s)))
    began = time.time()
    cmd('start', keep_power_on=True)
    wait(lambda a: a['busy'] or a['phase'] not in ('complete', 'ready'), 120)
    s = wait(lambda a: not a['busy'] and a['phase'] in ('complete', 'failed', 'stopped', 'ready', 'fault', 'disconnected'),
             4 * 3600)
    s = wait(lambda a: (a.get('storage') or {}).get('pending_frames', 0) == 0, 900)
    folder = newest_plan_capture(began - 5)
    note({'event': 'stack-end', 'label': label, 'wall_seconds': round(time.time() - began), 'began_unix': began,
          'folder': folder, **rigx.brief(s)})
    log('end', s['phase'], s['message'], folder)


def sentinel(label, folder):
    man = json.loads((pathlib.Path(folder) / 'manifest.json').read_text())
    fp = man['focus_positions']
    picks = [0, len(fp) // 2, len(fp) - 1]
    f = json.loads(FOUND.read_text())
    s = settled()
    base = (s.get('exposure') or {}).get('shutter')
    shutter = None
    for line in open(rigx.LOG):
        r = json.loads(line)
        if r.get('event') == 'stack-start' and r.get('label') == label:
            shutter = r['shutter']
    assert shutter, 'no stack-start for ' + label
    rigx.set_exposure(exposure_found(f)['iso'], shutter)
    rigx.set_shots(4)
    rec, s = rigx.positions_run([fp[i] for i in picks])
    rec.update({'event': 'sentinel', 'label': label, 'stack': folder, 'planes': picks, 'camera_shutter_before': base})
    note(rec)
    log('sentinel', rec['folder'], '%.0f s' % rec['wall_seconds'])


def restore():
    f = json.loads(FOUND.read_text())
    p = f['plan']
    s = idle()
    if s['connected']:
        rigx.set_aperture(exposure_found(f)['f_number'])
        rigx.set_exposure(exposure_found(f)['iso'], exposure_found(f)['shutter'])
        cmd('highlight', highlight=p['highlight'])
        idle()
        set_marks(p['start'], p['end'])
        rigx.set_shots(f['shots_per_plane'])
        if bool(s.get('error_correction')) != bool(f.get('error_correction')):
            cmd('error_correction', enabled=bool(f['error_correction']),
                max_retakes=(f.get('retakes') or {}).get('max', 2))
            idle()
        # found disconnected (position null): the lens is left where the owner's stack ended it, the plan's
        # end, which is where the host's lens restore (H10) brings it back at the next switch-on
        target = f['position'] if f.get('position') is not None else p['end']
        cmd('focus', target=target)
        wait(lambda a: not a['busy'] and a.get('position') == target, 90)
    s = idle()
    if s['connected'] and bool(s['power']['manage_stack']) != bool(f['power']['manage_stack']):
        # the host takes this only with a camera connected, so before the camera goes off
        cmd('power_plan', enabled=bool(f['power']['manage_stack']))
        s = wait(lambda a: not a['busy'] and bool(a['power']['manage_stack']) == bool(f['power']['manage_stack']), 60)
    rigx.set_light(bool((f['power']['light'] or {}).get('on')))
    want_cam = bool((f['power']['camera'] or {}).get('on'))
    s = state()
    if bool((s['power']['camera'] or {}).get('on')) != want_cam:
        cmd('power', device='camera', on=want_cam)
        s = wait(lambda a: not a['busy'] and bool((a['power']['camera'] or {}).get('on')) == want_cam, 180)
    s = idle()
    note({'event': 'restore', **rigx.brief(s)})
    check = {'plan': (s['plan'], p), 'f': ((s.get('exposure') or {}).get('f_number'), exposure_found(f)['f_number']),
             'shutter': ((s.get('exposure') or {}).get('shutter'), exposure_found(f)['shutter']),
             'shots': (s['shots_per_plane'], f['shots_per_plane']), 'manage': (s['power']['manage_stack'], f['power']['manage_stack'])}
    for k, (a, b) in check.items():
        print(k, 'OK' if a == b else 'DIFFERS', '' if a == b else (a, b))


def reload():
    f = json.loads(FOUND.read_text())
    p = f['plan']
    s = idle()
    cmd('settings', step=p['step'], settle_ms=p['settle_ms'], approach=p['approach'], capture_timeout_s=p['capture_timeout_s'])
    idle()
    cmd('subject', subject=p['subject'])
    idle()
    rigx.set_shots(f['shots_per_plane'])
    cmd('highlight', highlight=p['highlight'])
    idle()
    cmd('error_correction', enabled=bool(f['error_correction']), max_retakes=(f.get('retakes') or {}).get('max', 2))
    idle()
    set_marks(p['start'], p['end'])
    a = idle()
    for k in ('plan', 'roi', 'shots_per_plane', 'start_set', 'end_set', 'error_correction'):
        print(k, 'OK' if a[k] == f[k] else ('DIFFERS', a[k], f[k]))


if __name__ == '__main__':
    op = sys.argv[1]
    if op == 'found':
        found()
    elif op == 'run':
        run(*map(int, sys.argv[2:7]), sys.argv[7])
    elif op == 'sentinel':
        sentinel(sys.argv[2], sys.argv[3])
    elif op == 'restore':
        restore()
    elif op == 'reload':
        reload()
    elif op == 'state':
        print(json.dumps(rigx.brief(state()), indent=1))
