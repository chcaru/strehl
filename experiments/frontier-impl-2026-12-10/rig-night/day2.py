"""Lane rig-day2 (2026-12-11): the rig's end state, the direct plug switch, and the settings the owner keeps.

    python day2.py plug camera|light [on|off|read]   the Shelly plug directly (Switch.GetStatus / Switch.Set),
                                                     verified by its device id; prints output and watts only
    python day2.py settings                          the host's settings as the brief lists them (marks 55760 /
                                                     56780 when the camera is connected, step 8, error correction
                                                     on with at most 2, managed power on, the subject outline with
                                                     reference 22642, the highlight ladder found on 2026-12-10)
    python day2.py read                              host settings, plugs and thermostat, one line each

STREHL_RIG_SCR points at the scratch. Never prints a key, an address or the thermostat's pairing data.
"""
import json
import pathlib
import sys
import time
import urllib.request

import nl
from nl import night, rigx

BENCH_ROLES = nl.rigx.bench.roles        # {'camera': {'id', 'ip'}, 'light': {...}} (bench.py, already in the tree)
SUBJECT_FROM = pathlib.Path('C:/strehl-scratch/impl/rig/caps/stack-1796992721446-8919/manifest.json')
TARGET = {'start': 55760, 'end': 56780, 'step': 8, 'settle_ms': 500, 'approach': 128, 'capture_timeout_s': 120,
          'highlight': {'every': 2, 'first_plane': 1, 'last_plane': 4294967295, 'react': True, 'shorter': 65736,
                        'shots': 4, 'shutter': 65556},
          'error_correction': True, 'max_retakes': 2, 'manage_stack': True, 'reference_focus': 22642}

# Night 7 (2026-12-16): the owner's settings change with the subject (the weevil's marks are 23850 / 25206), so the
# target is the session's own as-found read whenever it exists; the constants above are the beetle's, kept for
# sessions without one. The subject outline then comes from found.json too (the old manifest is not read).
_FOUND = nl.SCR / 'found.json'
if _FOUND.exists():
    _f = json.loads(_FOUND.read_text())
    _p = _f['plan']
    TARGET = {'start': _p['start'], 'end': _p['end'], 'step': _p['step'], 'settle_ms': _p['settle_ms'],
              'approach': _p['approach'], 'capture_timeout_s': _p['capture_timeout_s'], 'highlight': _p.get('highlight'),
              'error_correction': bool(_f.get('error_correction')), 'max_retakes': (_f.get('retakes') or {}).get('max'),
              'manage_stack': bool(_f['power']['manage_stack']),
              'reference_focus': (_p.get('subject') or {}).get('reference_focus')}
    SUBJECT_FROM = pathlib.Path('C:/nonexistent-night7')


def _rpc(role, method, params=''):
    ip = BENCH_ROLES[role]['ip']
    with urllib.request.urlopen('http://%s/rpc/%s%s' % (ip, method, params), timeout=6) as r:
        return json.load(r)


def plug(role, op='read'):
    info = _rpc(role, 'Shelly.GetDeviceInfo')
    if info.get('id') != BENCH_ROLES[role]['id']:
        raise RuntimeError('the %s plug answered with another device id: not switched' % role)
    if op in ('on', 'off'):
        _rpc(role, 'Switch.Set', '?id=0&on=%s' % ('true' if op == 'on' else 'false'))
        time.sleep(1.5)
    st = _rpc(role, 'Switch.GetStatus', '?id=0')
    out = {'role': role, 'op': op, 'output': st.get('output'), 'watts': st.get('apower'), 'unix_ms': int(time.time() * 1000)}
    nl.event('plug-direct', **out)
    return out


def subject():
    # 2026-12-14: the manifest this was read from was deleted (caps disposal); the session's as-found read
    # (found.json, taken before any change) carries the same outline.
    if SUBJECT_FROM.exists():
        s = json.loads(SUBJECT_FROM.read_text())['plan']['subject']
    else:
        s = json.loads((nl.SCR / 'found.json').read_text())['plan']['subject']
    assert s['reference_focus'] == TARGET['reference_focus']
    return s


def settings():
    t = TARGET
    s = rigx.idle()
    rigx.cmd('settings', step=t['step'], settle_ms=t['settle_ms'], approach=t['approach'], capture_timeout_s=t['capture_timeout_s'])
    rigx.idle()
    rigx.cmd('highlight', highlight=t['highlight'])
    rigx.idle()
    rigx.cmd('subject', subject=subject())
    rigx.idle()
    s = rigx.state()
    if not s.get('error_correction') or (s.get('retakes') or {}).get('max') != t['max_retakes']:
        rigx.cmd('error_correction', enabled=True, max_retakes=t['max_retakes'])
        rigx.idle()
    s = rigx.state()
    if s['connected']:
        for target, is_start in ((t['start'], True), (t['end'], False)):
            rigx.settled()
            rigx.cmd('focus', target=target)
            rigx.wait(lambda q: not q['busy'] and q.get('position') == target, 300)
            rigx.cmd('mark', start=is_start)
            rigx.idle()
    s = rigx.state()
    if not s['power']['manage_stack']:
        rigx.cmd('power_plan', enabled=True)
        rigx.wait(lambda a: not a['busy'] and a['power']['manage_stack'], 60)
    return read()


def read():
    s = rigx.state()
    p = s['plan']
    out = {'phase': s['phase'], 'connected': s['connected'], 'start': p.get('start'), 'end': p.get('end'),
           'start_set': s.get('start_set'), 'end_set': s.get('end_set'), 'step': p.get('step'),
           'settle/approach/timeout': [p.get('settle_ms'), p.get('approach'), p.get('capture_timeout_s')],
           'highlight_ok': p.get('highlight') == TARGET['highlight'], 'subject': (p.get('subject') or {}).get('reference_focus'),
           'error_correction': s.get('error_correction'), 'max_retakes': (s.get('retakes') or {}).get('max'),
           'manage_stack': s['power']['manage_stack'], 'camera_on': (s['power']['camera'] or {}).get('on'),
           'light_on': (s['power']['light'] or {}).get('on'), 'holds': [e.get('name') for e in ((s.get('holds') or {}).get('entries') or [])],
           'held': (s.get('holds') or {}).get('active')}
    return out


if __name__ == '__main__':
    op = sys.argv[1]
    nl.beat('day2 ' + op)
    if op == 'plug':
        print(json.dumps(plug(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'read')))
    elif op == 'settings':
        print(json.dumps(settings()))
    elif op == 'read':
        print(json.dumps(read()))
        r = nl.tread('day2 read')
        print(json.dumps({k: r[k] for k in ('mode', 'state', 'target_c', 'indoor_c')}))
        for role in ('camera', 'light'):
            print(json.dumps(plug(role)))
    else:
        raise SystemExit(__doc__)
