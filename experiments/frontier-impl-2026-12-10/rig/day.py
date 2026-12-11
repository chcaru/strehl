"""The rig lane's day session of 2026-12-10: a thin layer over the frontier round's driver
(experiments/frontier-2026-12-10/rig/fr.py), with captures kept in C:/strehl-scratch/impl/rig/caps and
captures.json there.

    python day.py up                                  camera on and connected, lamp left as it is, managed power off
    python day.py singles TAG POS F ISO N T [note]    N single RAWs at one position (lamp on first)
    python day.py groups TAG POS F ISO N T1 [T2 ...]  N rounds of four-shot groups at one position
    python day.py dark TAG POS F ISO N T              lamp off, N single RAWs, lamp left off
    python day.py product START END STEP F ISO T [RUNG [SHORTER]] [every=N] tag=TAG
    python day.py move TAG                            move finished captures of TAG from D: to the caps folder
    python day.py load                                host CPU load over 2 s, percent
"""
import ctypes
import json
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
DRV = HERE.parent.parent / 'frontier-2026-12-10' / 'rig'
sys.path.insert(0, str(DRV))
import fr  # noqa: E402
import night  # noqa: E402
import rigx  # noqa: E402
from rigx import cmd, log, note, state, wait  # noqa: E402

KEEP = pathlib.Path('C:/strehl-scratch/impl/rig/caps')
KEEP.mkdir(parents=True, exist_ok=True)
fr.KEEP = KEEP
fr.CAPS = KEEP / 'captures.json'


class FT(ctypes.Structure):
    _fields_ = [('lo', ctypes.c_uint32), ('hi', ctypes.c_uint32)]


def _times():
    i, k, u = FT(), FT(), FT()
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
    v = lambda f: (f.hi << 32) | f.lo  # noqa: E731
    return v(i), v(k), v(u)


def load(seconds=2.0):
    a = _times()
    time.sleep(seconds)
    b = _times()
    idle, kern, user = (b[j] - a[j] for j in range(3))
    tot = kern + user
    return round(100.0 * (tot - idle) / tot, 1) if tot else None


def heater_mode():
    try:
        rc, r = night.heater('read')
        return r
    except Exception as e:  # noqa: BLE001
        return {'error': repr(e)}


def up():
    s = state()
    note({'event': 'day-up-before', **rigx.brief(s)})
    if not (s['power']['camera'] or {}).get('on'):
        cmd('power', device='camera', on=True)
        note({'event': 'camera', 'on': True})
    time.sleep(2)
    s = wait(lambda a: not a['busy'], 180)
    if not s['connected']:
        cmd('connect')
        s = wait(lambda a: a['connected'] and not a['busy'], 180)
    s = wait(lambda a: a.get('connected') and not a['busy'] and (a.get('exposure') or {}).get('f_number'), 120)
    if not night.CONNECTED.exists():
        night.CONNECTED.write_text(json.dumps(s, indent=1))
        note({'event': 'connected_as_found', **rigx.brief(s)})
    if s['power']['manage_stack']:
        cmd('power_plan', enabled=False)
        s = wait(lambda a: not a['busy'] and not a['power']['manage_stack'], 60)
        note({'event': 'manage-power', 'enabled': False})
    s = rigx.settled()
    print(json.dumps(rigx.brief(s), indent=1))
    return s


def run(tag, positions, f, iso, codes, shots, what, lamp=True, **extra):
    ld = load(1.0)
    heat = heater_mode() if extra.pop('read_heater', True) else None
    row = fr.run_positions(tag, positions, f, iso, codes, shots, what, lamp=lamp, host_load_pct=ld,
                           heater=heat, lamp_on_requested=lamp, **extra)
    print(json.dumps({k: row.get(k) for k in ('tag', 'folder', 'wall_seconds', 'local', 'host_load_pct')}), flush=True)
    return row


if __name__ == '__main__':
    op, a = sys.argv[1], sys.argv[2:]
    night.night_start()
    if op == 'up':
        up()
    elif op == 'load':
        print(load())
    elif op == 'singles':
        tag, pos, f, iso, n, t = a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), float(a[5])
        code = fr.code_for(t)
        run(tag, [pos] * n, f, iso, [code] * n, 1, a[6] if len(a) > 6 else '%d single RAWs at one position' % n)
    elif op == 'groups':
        tag, pos, f, iso, n = a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4])
        codes = [fr.code_for(float(v)) for v in a[5:]] * n
        run(tag, [pos] * len(codes), f, iso, codes, 4, '%d rounds of %s s four-shot groups at one position' % (n, a[5:]))
    elif op == 'dark':
        tag, pos, f, iso, n, t = a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4]), float(a[5])
        code = fr.code_for(t)
        run(tag, [pos] * n, f, iso, [code] * n, 1, 'lamp off, %d single RAWs' % n, lamp=False)
    elif op == 'move':
        fr.move(a[0])
    elif op == 'adopt':
        # rows that `fr.py product ... tag=TAG` wrote to the driver's own captures.json: copy into ours, then move
        src = json.loads((rigx.SCRATCH / 'captures.json').read_text())['captures']
        mine = json.loads(fr.CAPS.read_text()) if fr.CAPS.exists() else {'captures': []}
        have = {r['folder'] for r in mine['captures']}
        extra = dict(x.split('=', 1) for x in a[1:])
        for r in src:
            if r['tag'] == a[0] and r['folder'] and r['folder'] not in have:
                r.update(extra)
                mine['captures'].append(r)
        fr.CAPS.write_text(json.dumps(mine, indent=1))
        fr.move(a[0])
    else:
        raise SystemExit(__doc__)
