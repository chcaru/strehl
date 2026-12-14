"""Review of hold-state (bb1378353): the release-then-apply window of "held again on a silent check".
usage: CASES="..." python -I reapply.py <e2e-holds.py> <bin dir> <out>
B stands Heating (desktop `check` limit 10 s). Before Start its next check is made silent once
(slowhold.py `.check-once`), so the start's confirm gets no answer and the hold is released and
put on again. Cases:
  once            nothing else: times, journal, notices, the appliance during the stack
  dead-mid        B is killed as soon as its release has run (before the hold goes on again)
  stop-settle     settle 30 s; Stop 3 s after the hold went on again
  second-start    a second Start 3 s after the first
  holdfail-stop   the hold fails when put on again; on_fail stop
  holdfail-go     the same with on_fail continue
  relfail         the release fails (then is allowed again after 40 s); on_fail stop
  noop-silent     the check is silent throughout and `hold` exits 0 without switching the appliance
  relfail-forever its release fails for good; max_minutes 1: what the host, the agent and the appliance
                  say after the start, after 30 s and after the cap
  stand-wait-S    the stand's check takes S s; Start is sent at once after the stand (no wait for held)
  stand-stop      as stand-wait-25, with Stop 5 s after Start
  stand-fail      the stand's hold fails (after a 20 s pre-check); Start at once after the stand
  relnoop-once    silent once, and its release exits 0 without switching anything
  relnoop-twice   silent once at the start, a release that does nothing, and silent once again at the end
  relnoop-end     no silence at the start; a release that does nothing and a silent check at the end
  settle-adopt    settle 90 s; Start 5 s after the stand is held; Pause 20 s into the Start for 10 s
  settle-stop     settle 90 s; Start 5 s after the stand; Stop 20 s into the Start
  cap             max_minutes 1; Start 25 s after the stand; when the cap releases, against the stand
                  and against the hold put on again
"""
import importlib.util, json, os, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0]] + sys.argv[1:4]
saved = os.environ.get('CASES', '')
os.environ['CASES'] = ''
spec = importlib.util.spec_from_file_location('more', os.path.join(HERE, 'more.py'))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
A, c8a, read, heating, notices = M.A, M.c8a, M.read, M.heating, M.notices


def setup(name, settle_s=0, on_fail='stop', max_minutes=90, timeout_s=10):
    out = os.path.join(A.OUT, name)
    entries = [dict(name='Heating', route='command', on='desktop', on_fail=on_fail, max_minutes=max_minutes,
                    settle_s=settle_s, timeout_s=timeout_s)]
    h = c8a.Host(A.BIN, os.path.join(out, 'host'), entries, 'helper')
    folder = os.path.join(out, 'desktop'); os.makedirs(folder, exist_ok=True)
    st = os.path.join(folder, 'state')
    open(st, 'w').write('running')
    json.dump({'holds': [dict(name='Heating', hold=A.PROG + ['hold', st], release=A.PROG + ['release', st],
                              check=A.PROG + ['check', st], timeout_s=timeout_s)]},
              open(os.path.join(folder, 'holds.json'), 'w'))
    h.start()
    return h, folder, st, out


def log_lines(st):
    return [l for l in read(st + '.log').splitlines()]


def wait_log(st, text, after=0, limit=120):
    t = time.time()
    while time.time() - t < limit:
        lines = log_lines(st)
        if sum(text in l for l in lines) > after:
            return True
        time.sleep(0.1)
    return False


def hold_events(h):
    j = A.journal(h)
    if not j:
        return []
    shots, ev = 0, []
    for e in j[-1]:
        if e['event'] in ('capture_complete', 'capture_buffered'):
            shots += 1
        elif e['event'].startswith('hold'):
            ev.append((shots, e['event'], {k: e['data'].get(k) for k in
                                           ('adopted', 'outcome', 'reason', 'from_plane', 'ended', 'held',
                                            'failure', 'confirmed', 'held_at_unix_ms', 'released_at_unix_ms')
                                           if e['data'].get(k) is not None}))
    return ev


def snap(h, st):
    s = h.state()
    return dict(appliance=read(st), host=(heating(s) or {}).get('state'), phase=s['phase'],
                message=s.get('message', '')[:160], notices=notices(s))


def case(name):
    kw = dict(settle_s=30) if name == 'stop-settle' else {}
    if name == 'holdfail-go':
        kw = dict(on_fail='continue')
    if name.startswith('settle-'):
        kw = dict(settle_s=90)
    if name in ('cap', 'relfail-forever'):
        kw = dict(max_minutes=1)
    if name.startswith('stand-'):
        return stand_case(name)
    h, folder, st, out = setup(name, **kw)
    procs = [c8a.start_agent(A.BIN, h, folder)]
    r = dict(case=name)
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'connect'}); A.plan(h, 500 if name == 'cap' else 200); A.stood(h)
        stood = time.time()
        if name == 'cap':
            time.sleep(25)
        if name.startswith('settle-'):
            time.sleep(5)
            def ctl():
                time.sleep(20)
                r['at_20s'] = snap(h, st)
                if name == 'settle-stop':
                    t = time.time(); h.command({'op': 'stop'})
                    h.until('stopped', lambda s: not s['busy'] and s['phase'] != 'capturing', 60)
                    r['stop_took_s'] = round(time.time() - t, 2)
                else:
                    h.command({'op': 'pause'}); time.sleep(10)
                    r['paused'] = snap(h, st)
                    h.command({'op': 'resume'})
            threading.Thread(target=ctl, daemon=True).start()
        elif name == 'noop-silent':
            open(st + '.check-s', 'w').write('60')
            open(st + '.hold-noop', 'w').write('1')
        else:
            open(st + '.check-once', 'w').write('1')
        if name == 'relfail-forever':
            open(st + '.release-fail', 'w').write('1')
        if name in ('relnoop-once', 'relnoop-twice', 'relnoop-end'):
            open(st + '.release-noop', 'w').write('1')
        if name == 'relnoop-end' and os.path.exists(st + '.check-once'):
            os.remove(st + '.check-once')
        if name == 'relfail':
            open(st + '.release-fail', 'w').write('1')
            threading.Timer(40, lambda: os.remove(st + '.release-fail')).start()
        if name == 'dead-mid':
            def kill():
                if wait_log(st, 'release token'):
                    procs[0].kill()
                    r['killed_after_release'] = True
            threading.Thread(target=kill, daemon=True).start()
        if name.startswith('holdfail'):
            def fail():
                if wait_log(st, 'release token'):
                    open(st + '.hold-fail', 'w').write('1')
            threading.Thread(target=fail, daemon=True).start()
        if name == 'stop-settle':
            def stopper():
                if wait_log(st, 'hold was', after=1):
                    time.sleep(3)
                    r['at_stop'] = snap(h, st)
                    M.stop(h)
            threading.Thread(target=stopper, daemon=True).start()
        if name == 'second-start':
            def second():
                time.sleep(3)
                try:
                    h.command({'op': 'start'})
                    r['second'] = 'accepted'
                except Exception as e:
                    r['second'] = str(e)[-200:]
            threading.Thread(target=second, daemon=True).start()
        t0 = time.time()
        r['start'] = M.start_and_wait(h, 150)
        time.sleep(2)
        r['after_start'] = snap(h, st)
        if name == 'relnoop-once':
            os.remove(st + '.release-noop')
        if name in ('relnoop-twice', 'relnoop-end'):
            open(st + '.check-once', 'w').write('1')  # the end release's check is silent
            M.stop(h)
            time.sleep(15)
            s2 = h.state()
            r['after_end'] = dict(snap(h, st), active=[(a['name'], a['state']) for a in s2['holds']['active']],
                                  alerts=[a['message'][:160] for a in s2['holds']['alerts']])
            os.remove(st + '.release-noop')
        if name == 'cap':
            t = time.time()
            while read(st) == 'held' and time.time() - t < 120:
                time.sleep(0.2)
            r['cap_released_after_stand_s'] = round(time.time() - stood, 1)
            r['cap_released_after_start_s'] = round(time.time() - t0, 1)
            time.sleep(2)
            r['after_cap'] = snap(h, st)
        if name == 'relfail-forever':
            r['agent'] = read(os.path.join(folder, 'agent.log')).splitlines()[-1][:400]
            time.sleep(30)
            r['after_30s'] = snap(h, st)
            r['restart'] = M.start_and_wait(h, 60)
            time.sleep(40)
            r['after_cap'] = snap(h, st)
            r['active'] = [(a['name'], a['state'], a.get('failure')) for a in h.state()['holds']['active']]
            r['alerts'] = [a['message'][:200] for a in h.state()['holds']['alerts']]
            open(st + '.release-fail', 'w').close(); os.remove(st + '.release-fail')
        if name == 'relfail':
            time.sleep(45)
            r['after_45s'] = snap(h, st)
        if h.state()['phase'] == 'capturing':
            M.stop(h)
        time.sleep(12)
        r['end'] = snap(h, st)
        r['journal'] = hold_events(h)
        r['log'] = [l.split(' ', 1)[1] for l in log_lines(st)]
        return r
    finally:
        A.cleanup(h, procs, out)


def stand_case(name):
    secs = {'stand-stop': 25, 'stand-fail': 20}.get(name) or float(name.rsplit('-', 1)[1])
    h, folder, st, out = setup(name, timeout_s=60)
    procs = [c8a.start_agent(A.BIN, h, folder)]
    r = dict(case=name)
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'connect'}); A.plan(h, 200)
        open(st + '.check-s', 'w').write(str(secs))
        if name == 'stand-fail':
            open(st + '.hold-fail', 'w').write('1')
        h.command({'op': 'hold_stand', 'names': []})
        time.sleep(0.5)
        if name == 'stand-stop':
            def stopper():
                time.sleep(5)
                r['at_stop'] = snap(h, st)
                t = time.time()
                try:
                    h.command({'op': 'stop'})
                    r['stop'] = 'accepted'
                except Exception as e:
                    r['stop'] = str(e)[-200:]
                r['stop_s'] = round(time.time() - t, 2)
            threading.Thread(target=stopper, daemon=True).start()
        if name == 'stand-fail':
            pass
        r['start'] = M.start_and_wait(h, 150)
        time.sleep(2)
        r['after_start'] = snap(h, st)
        if h.state()['phase'] == 'capturing':
            M.stop(h)
        time.sleep(12)
        r['end'] = snap(h, st)
        r['journal'] = hold_events(h)
        # Does a plain Start work afterwards (the stand done, its faults gone)?
        for f in ('.hold-fail', '.check-s'):
            if os.path.exists(st + f):
                os.remove(st + f)
        r['next'] = M.start_and_wait(h, 120)
        time.sleep(2)
        r['after_next'] = snap(h, st)
        if h.state()['phase'] == 'capturing':
            M.stop(h)
        r['log'] = [l.split(' ', 1)[1] for l in log_lines(st)]
        return r
    finally:
        A.cleanup(h, procs, out)


for n in saved.split():
    try:
        res = case(n)
    except Exception as e:
        res = dict(case=n, error=repr(e)[:300])
    print(json.dumps(res), flush=True)
