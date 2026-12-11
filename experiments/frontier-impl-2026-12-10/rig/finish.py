"""The day session's restore by hand, verified by reading back.

    python finish.py

Heater as found; the plan's start and end marks as found (55760 / 56780 today: set by focusing there
and marking); the host's settings as found (night.restore: exposure, highlight ladder, step, settle,
approach, timeout, subject, ROI, error correction, shots, lens position, managed power); lamp and camera
off (night.safe). Prints every reading.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
DRV = HERE.parent.parent / 'frontier-2026-12-10' / 'rig'
sys.path.insert(0, str(DRV))
import night  # noqa: E402
import rigx  # noqa: E402


def main():
    found = json.loads(night.FOUND.read_text())
    p0 = found['plan']
    rc, r = night.heater('restore')
    print('HEATER', rc, r)
    rigx.settled()
    for target, is_start in ((p0['start'], True), (p0['end'], False)):
        rigx.settled()
        rigx.cmd('focus', target=target)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == target, 120)
        rigx.cmd('mark', start=is_start)
        rigx.idle()
    s = rigx.idle()
    print('MARKS', s['plan']['start'], s['plan']['end'], 'want', p0['start'], p0['end'])
    night.restore()
    s = rigx.idle()
    print('AFTER RESTORE', json.dumps(rigx.brief(s)))
    s = night.safe()
    b = rigx.brief(s)
    print('AFTER SAFE', json.dumps(b))
    checks = [('lamp off', b['light_on'] is False and (b['light_w'] or 0) < 1.0),
              ('camera off', b['camera_on'] is False and (b['camera_w'] or 0) < 1.0),
              ('managed power', b['manage'] == found['power']['manage_stack']),
              ('start', b['start'] == p0['start']), ('end', b['end'] == p0['end']), ('step', b['step'] == p0['step']),
              ('highlight', b['highlight'] == p0['highlight']), ('error correction', b['ec'] == found['error_correction'])]
    rc, r = night.heater('read')
    f = json.loads(night.HEATER_FOUND.read_text())['found']
    checks.append(('heater mode', r and r['selected_mode'] == f['selected_mode']))
    checks.append(('heater target', r and r['target_c'] == f['target_c']))
    for k, ok in checks:
        print('CHECK', k, 'OK' if ok else 'DIFFERS')
    print('HEATER READ', r)


if __name__ == '__main__':
    main()
