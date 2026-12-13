"""Review of hold-state (32d3885bb): further attacks, reusing attacks.py's set-up.
usage: python -I more.py <e2e-holds.py> <bin dir> <out> <case...>
  silent-byhand   B stands Heating; its check then never answers (sleeps 60 s; killed at its 20 s
                  limit); the heater is put back by hand; Start. Time to the first shot, the appliance
                  during the stack, and what the journal says.
  stall-T         B stands; B's process is suspended, Start is sent, B is resumed after T s. Then, 20 s
                  later, a second Start. What each Start says, the notices, and the appliance.
  cost-C          standing hold with a C s check: Start to first shot, three runs ('dead' for a killed
                  holder, 'none' for no hold at all).
"""
import ctypes, importlib.util, json, os, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0]] + sys.argv[1:4] + []  # attacks.py reads argv[1:4] at import
spec = importlib.util.spec_from_file_location('attacks', os.path.join(HERE, 'attacks.py'))
A = importlib.util.module_from_spec(spec)
CASES = os.environ['CASES'].split()
spec.loader.exec_module(A)
c8a, read, heating, notices = A.c8a, A.read, A.heating, A.notices
ntdll = ctypes.WinDLL('ntdll')
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p


def suspend(p, on):
    h = k32.OpenProcess(0x0800, False, p.pid)
    (ntdll.NtSuspendProcess if on else ntdll.NtResumeProcess)(ctypes.c_void_p(h))
    k32.CloseHandle(ctypes.c_void_p(h))


def journal_holds(h):
    j = A.journal(h)
    if not j:
        return []
    shots, ev = 0, []
    for e in j[-1]:
        if e['event'] in ('capture_complete', 'capture_buffered'):
            shots += 1
        elif e['event'].startswith('hold'):
            ev.append((shots, e['event'], {k: e['data'].get(k) for k in
                                           ('adopted', 'outcome', 'reason', 'from_plane', 'ended', 'held')
                                           if e['data'].get(k) is not None}))
    return ev


def start_and_wait(h, limit=90):
    t = time.time()
    try:
        h.command({'op': 'start'})
    except Exception as e:
        return dict(refused=str(e)[-200:])
    while time.time() - t < limit:
        s = h.state()
        if s.get('completed', 0) >= 1:
            return dict(first_shot_s=round(time.time() - t, 2))
        if s['phase'] in ('stopped', 'complete', 'fault') and not s['busy'] and time.time() - t > 2:
            return dict(ended_s=round(time.time() - t, 2), message=s.get('message', '')[:220])
        time.sleep(0.1)
    return dict(timeout=limit)


def stop(h):
    try:
        h.command({'op': 'stop'})
    except Exception:
        pass
    h.until('stopped', lambda s: not s['busy'] and s['phase'] != 'capturing', 120)


def silent_byhand(case):
    h, folder, st, out = A.setup(case)
    b = c8a.start_agent(A.BIN, h, folder)
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'connect'}); A.plan(h); A.stood(h)
        open(st + '.check-s', 'w').write('60')
        open(st, 'w').write('running')  # put back by hand while the check is silent
        r = dict(case=case, **start_and_wait(h, 120))
        time.sleep(5)
        s = h.state()
        r.update(appliance_during=read(st), host=(heating(s) or {}).get('state'), phase=s['phase'],
                 notices=notices(s))
        stop(h)
        r['journal'] = journal_holds(h)
        return r
    finally:
        A.cleanup(h, (b,), out)


def stall(case, secs):
    h, folder, st, out = A.setup(case)
    b = c8a.start_agent(A.BIN, h, folder)
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'connect'}); A.plan(h); A.stood(h)
        time.sleep(2)
        suspend(b, True)
        threading.Timer(secs, lambda: suspend(b, False)).start()
        r = dict(case=case, first=start_and_wait(h, 60))
        time.sleep(3)
        s = h.state()
        r.update(after_first=dict(appliance=read(st), host=(heating(s) or {}).get('state'), phase=s['phase'],
                                  notices=notices(s)))
        if s['phase'] == 'capturing':
            stop(h)
        time.sleep(20)
        r['second'] = start_and_wait(h, 60)
        time.sleep(3)
        s = h.state()
        r.update(after_second=dict(appliance=read(st), host=(heating(s) or {}).get('state'), phase=s['phase'],
                                   notices=notices(s)))
        if s['phase'] == 'capturing':
            stop(h)
        r['journal'] = journal_holds(h)
        r['log'] = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
        return r
    finally:
        A.cleanup(h, (b,), out)


def cost(case, kind):
    times = []
    for rep in range(3):
        h, folder, st, out = A.setup(f'{case}-{rep}', holds=(kind != 'none'))
        b = c8a.start_agent(A.BIN, h, folder) if kind != 'none' else None
        try:
            if b:
                h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
            h.command({'op': 'connect'}); A.plan(h, 50)
            if kind != 'none':
                A.stood(h)
                if kind == 'dead':
                    b.kill(); b.wait()
                else:
                    open(st + '.check-s', 'w').write(kind)
                time.sleep(1)
            r = start_and_wait(h, 120)
            times.append(r.get('first_shot_s', r))
            stop(h)
        finally:
            A.cleanup(h, (b,), out)
    return dict(case=case, kind=kind, start_to_first_shot_s=times)


for name in CASES:
    try:
        if name == 'silent-byhand':
            r = silent_byhand(name)
        elif name.startswith('stall-'):
            r = stall(name, float(name.split('-', 1)[1]))
        elif name.startswith('cost-'):
            r = cost(name, name.split('-', 1)[1])
        else:
            r = dict(case=name, error='unknown')
    except Exception as e:
        r = dict(case=name, error=repr(e)[:300])
    print(json.dumps(r), flush=True)
