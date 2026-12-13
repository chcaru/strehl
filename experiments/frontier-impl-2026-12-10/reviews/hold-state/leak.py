"""Review of hold-state (ef3d8a050): a `confirm` left listed after a start, end to end.
usage: CASES="leak control" python -I leak.py <e2e-holds.py> <bin dir> <out>
  leak     B stands Heating. B is killed and started again (same folder): its start-up sweep
           puts the heater back, so B is alive and holds nothing. Start: the host asks `alive` and
           `confirm`; `alive` reads released. Stop. Then B stands Heating again, B is suspended
           20 s (the host marks it lost), resumed, and the owner dismisses the lost hold. The
           refusal and notice promise "this desktop lets it go within about 10 s".
  control  the same without the kill and restart (no start before the stall).
Reports desktop_requests after the start and the appliance 5, 15, 30 and 45 s after Dismiss.
"""
import importlib.util, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0]] + sys.argv[1:4]
spec = importlib.util.spec_from_file_location('more', os.path.join(HERE, 'more.py'))
os.environ.setdefault('CASES', '')
saved = os.environ['CASES']
os.environ['CASES'] = ''
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
A, c8a, read, heating, notices = M.A, M.c8a, M.read, M.heating, M.notices


def requests(h):
    return [(r['action'], r['name'], round(r['age_s'], 1)) for r in h.state()['holds']['desktop_requests']]


def setup(name, max_minutes):
    if max_minutes == 90:
        return A.setup(name)
    out = os.path.join(A.OUT, name)
    entries = [dict(name='Heating', route='command', on='desktop', on_fail='stop', max_minutes=max_minutes)]
    h = c8a.Host(A.BIN, os.path.join(out, 'host'), entries, 'helper')
    folder = os.path.join(out, 'desktop'); os.makedirs(folder, exist_ok=True)
    st = os.path.join(folder, 'state')
    open(st, 'w').write('running')
    json.dump({'holds': [dict(name='Heating', hold=A.PROG + ['hold', st], release=A.PROG + ['release', st],
                              check=A.PROG + ['check', st], timeout_s=20)]},
              open(os.path.join(folder, 'holds.json'), 'w'))
    h.start()
    return h, folder, st, out


def case(name):
    h, folder, st, out = setup(name, 1 if name.endswith('-1min') else 90)
    procs = [c8a.start_agent(A.BIN, h, folder)]
    r = dict(case=name)
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'connect'}); A.plan(h, 50); A.stood(h)
        if name.startswith('leak-watchdog'):
            # B's own watchdog lets the standing hold go after max_minutes (1): B alive, holding nothing.
            t0 = time.time()
            while read(st) != 'running' and time.time() - t0 < 120:
                time.sleep(0.5)
            r['watchdog_released_s'] = round(time.time() - t0, 1)
            r['after_watchdog'] = dict(appliance=read(st), host=(heating(h.state()) or {}).get('state'))
            r['start'] = M.start_and_wait(h, 60)
            time.sleep(1)
            r['requests_after_start'] = requests(h)
            M.stop(h)
            time.sleep(2)
            r['requests_after_stop'] = requests(h)
            A.stood(h)
            r['stood_at'] = time.time()
        elif name.startswith('control'):
            r['stood_at'] = time.time()
        if name == 'leak':
            procs[0].kill(); procs[0].wait()
            procs.append(c8a.start_agent(A.BIN, h, folder))
            time.sleep(4)
            r['after_restart'] = dict(appliance=read(st), host=(heating(h.state()) or {}).get('state'))
            r['start'] = M.start_and_wait(h, 60)
            time.sleep(1)
            r['requests_after_start'] = requests(h)
            M.stop(h)
            time.sleep(2)
            r['requests_after_stop'] = requests(h)
            A.stood(h)
        b = procs[-1]
        M.suspend(b, True)
        time.sleep(20)
        s = h.state()
        r['stalled'] = dict(host=(heating(s) or {}).get('state'), lost=(heating(s) or {}).get('desktop_lost'),
                            notices=notices(s))
        M.suspend(b, False)
        time.sleep(4)
        r['resumed_appliance'] = read(st)
        h.command({'op': 'hold_dismiss', 'name': 'Heating'})
        t = time.time()
        if 'stood_at' in r:
            r['dismiss_after_stand_s'] = round(t - r.pop('stood_at'), 1)
        seen = {}
        for at in (5, 15, 30, 45):
            while time.time() - t < at:
                time.sleep(0.2)
            seen[at] = read(st)
        s = h.state()
        r.update(after_dismiss=seen, host=(heating(s) or {}).get('state'), notices=notices(s),
                 requests=requests(h))
        r['log'] = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
        return r
    finally:
        A.cleanup(h, procs, out)


for n in saved.split():
    try:
        res = case(n)
    except Exception as e:
        res = dict(case=n, error=repr(e)[:300])
    print(json.dumps(res), flush=True)
