"""Lane qf-rigsessions, session 2 (2026-12-20): the lamp's steadiness without hands (hunt log Q9), under one standing hold.

    python s2.py found | deadman watch STALE HH:MM | launch | up | end | move | after | heat | beat   (as s1.py)
    python s2.py camset              ISO 100, 1 s, f/8, four-shot, lens 59523; read back
    python s2.py light               the lamp on through the host, once; its plug's own timer armed (7200 s)
    python s2.py stand               the Heating hold stood through the test desktop; prints held/settle/until
    python s2.py lamp TAG            the desktop's lamp check (twenty single RAWs, deleted by the product); report saved
    python s2.py run END_HHMM        (detached) one four-shot survey group at 59523 every 60 s until END or STOP-RUN;
                                     the lamp plug's watts before and after each group; rows to repeat.jsonl
    python s2.py release             the stand released through the product (the desktop runs the hold program)
    python s2.py status              one line: phase, holds, plugs, repeat rows

Session 1's rules hold: the thermostat is written only through the installed heating-hold.py; no key, address or
credential printed. Env as s1.py; the scratch is C:/strehl-scratch/impl/qf-rigsessions/s2.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

BASE = pathlib.Path('C:/strehl-scratch/impl/qf-rigsessions/s2')
os.environ.setdefault('STREHL_RIG_SCR', str(BASE / 's'))
os.environ.setdefault('STREHL_RIG_KEEP', str(BASE / 'caps'))
os.environ.setdefault('DESK_EXE', str(BASE / 'bin' / 'Strehl.exe'))
os.environ.setdefault('DESK_SESSION', str(BASE / 's' / 'desk' / 'T.json'))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'session1'))
import s1  # noqa: E402
from s1 import nl, rigx, desk, say, plug, brief, holds_brief, S  # noqa: E402

s1.BASE = BASE
s1.LOCAL = BASE / 'local'
POS = 59523
ROWS = S / 'repeat.jsonl'


def camset():
    s = rigx.settled()
    rigx.set_aperture(800)
    rigx.set_exposure(100, 655370)
    rigx.set_shots(4)
    rigx.settled()
    if s.get('position') != POS:
        rigx.cmd('focus', target=POS)
        rigx.wait(lambda q: not q['busy'] and q.get('position') == POS, 120)
    s = rigx.state()
    b = brief(s)
    ok = (b['iso'], b['shutter'], b['f'], b['shots'], b['position']) == (100, 655370, 800, 4, POS)
    say('camset', json.dumps({k: b[k] for k in ('iso', 'shutter', 'f', 'shots', 'position')}), 'ok', ok)


def light():
    assert s1.deadman_armed(), 'the dead-man is not armed'
    rigx.set_light(True)
    time.sleep(2)
    say('light', json.dumps(s1.arm('light', 7200)))
    (S / 'lamp-lit.txt').write_text('%.3f\n' % time.time())


def stand():
    rc, r, err = desk.cmd({'op': 'hold_stand', 'names': ['Heating']})
    say('stand exit', rc, (json.dumps(r) if not isinstance(r, str) else r)[:300], err[-200:])
    t0 = time.time()
    while time.time() - t0 < 90:
        h = holds_brief(rigx.state())
        if any(a['state'] == 'held' for a in h['active']):
            break
        time.sleep(3)
    say('stand', json.dumps(h))


def lamp(tag):
    rc, r, err = desk.op('check_lamp')
    say('lamp check', tag, 'exit', rc, (json.dumps(r) if not isinstance(r, str) else r)[:300], err[-200:])
    t0 = time.time()
    last = None
    while time.time() - t0 < 150:
        nl.beat('lamp')
        j = desk.snapshot()
        lc = (desk.capture(j).get('tools') or {}).get('lamp_check')
        last = lc
        txt = json.dumps(lc)
        if lc and ('rms' in txt or 'steady' in txt.lower()) and not (isinstance(lc, dict) and lc.get('running')):
            break
        time.sleep(5)
    (S / ('lamp-check-%s.json' % tag)).write_text(json.dumps(last, indent=1))
    say('lamp check', tag, json.dumps(last)[:900])


def release():
    here = pathlib.Path(s1.RN)
    r = subprocess.run([sys.executable, str(here / 'desk.py'), 'helper', 'hold', 'release-standing'],
                       capture_output=True, text=True, env=dict(os.environ), timeout=150)
    say('release-standing', r.stdout.strip()[-300:], r.stderr.strip()[-200:])
    t0 = time.time()
    while time.time() - t0 < 90:
        h = holds_brief(rigx.state())
        if not any(a['state'] in ('held', 'releasing') for a in h['active']):
            break
        time.sleep(3)
    say('released', json.dumps(h), json.dumps(s1.heat()))


def run(end_hhmm):
    hh, mm = map(int, end_hhmm.split(':'))
    t = time.localtime()
    end = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, hh, mm, 0, 0, 0, -1))
    heart = nl.Heart()
    stop = S / 'STOP-RUN'
    i = 0
    say('run begins until', end_hhmm)
    while time.time() < end and not stop.exists():
        t0 = time.time()
        nl.beat('run %d' % i)
        row = {'i': i, 'unix_start': t0}
        try:
            # 13:24 on 2026-12-20: a direct plug read just before a group collided with the host's own plug read,
            # which timed out and faulted the host. The watts now come from the host's own reads of the plug.
            row['w_before'] = ((rigx.state().get('power') or {}).get('light') or {}).get('watts')
            rec, s = rigx.positions_run([POS], kind='survey', timeout=600)
            row.update(folder=rec['folder'], wall_s=rec['wall_seconds'], unix_end=time.time(),
                       state={k: rec['state'].get(k) for k in ('iso', 'shutter', 'f', 'shots', 'position', 'light_on')})
            time.sleep(2)
            row['w_after'] = ((rigx.state().get('power') or {}).get('light') or {}).get('watts')
        except Exception as e:  # noqa: BLE001
            row['error'] = repr(e)[:300]
            # 13:35: the host faults on its own plug reads; a reconnectable fault with no exposure doubt is
            # recovered, and the run stops at once if the lamp was cut (the series would be broken).
            try:
                s = rigx.state()
                f = s.get('failure') or {}
                if s['phase'] == 'fault' and f.get('can_reconnect') and not f.get('exposure_uncertain'):
                    rigx.cmd('recover', acknowledge_uncertain=False)
                    rigx.wait(lambda a: not a['busy'] and a['phase'] != 'fault', 120)
                    row['recovered'] = True
                if not ((rigx.state().get('power') or {}).get('light') or {}).get('on'):
                    row['lamp_cut'] = True
            except Exception as e2:  # noqa: BLE001
                row['recover_error'] = repr(e2)[:200]
        with ROWS.open('a') as f:
            f.write(json.dumps(row) + '\n')
        if row.get('lamp_cut'):
            say('run stops: the lamp was cut')
            break
        i += 1
        while time.time() - t0 < 60 and time.time() < end and not stop.exists():
            nl.beat('run wait')
            time.sleep(2)
    heart.stop = True
    say('run ends after', i, 'groups')


def status():
    s = rigx.state()
    b = brief(s)
    h = holds_brief(s)
    rows = [json.loads(x) for x in ROWS.read_text().splitlines()] if ROWS.exists() else []
    errs = sum(1 for r in rows if 'error' in r)
    last = rows[-1] if rows else {}
    print(time.strftime('%H:%M:%S'), b['phase'], b['message'][:60], '| holds',
          [(a['state'], a['until_unix_ms']) for a in h['active']], 'alerts', len(h['alerts']),
          '| rows', len(rows), 'errors', errs, 'last w', last.get('w_before'), last.get('w_after'),
          '| mem', s1.mem_avail_gb(), '| out', sorted(p.name for p in (S / 'out').iterdir()) if (S / 'out').exists() else None)


if __name__ == '__main__':
    op, a = sys.argv[1], sys.argv[2:]
    fns = {'camset': camset, 'light': light, 'stand': stand, 'release': release, 'status': status,
           'found': s1.found, 'launch': s1.launch, 'up': s1.up, 'end': s1.end, 'move': s1.move, 'after': s1.after}
    if op in fns:
        fns[op]()
    elif op == 'lamp':
        lamp(a[0])
    elif op == 'run':
        run(a[0])
    elif op == 'deadman':
        s1.deadman(a)
    elif op == 'heat':
        print(json.dumps(s1.heat()))
    elif op == 'beat':
        nl.beat(' '.join(a) or 'manual')
    else:
        raise SystemExit(__doc__)
