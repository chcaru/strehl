"""Review of hold-state (9fd29ca44): the restart case as real processes on the demo host.
Desktop A applies the standing hold and hangs; the host restarts; desktop B (a second instance on
the same folder) connects; a capture applies the hold through B; A wakes mid-capture; Stop.
usage: python -I restart.py <src root> <bin dir> <out>"""
import ctypes, importlib.util, json, os, sys, time

SRC, BIN, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
spec = importlib.util.spec_from_file_location(
    'c8a', os.path.join(SRC, 'experiments', 'frontier-impl-2026-12-10', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)
read = c8a.read
ntdll = ctypes.WinDLL('ntdll')
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p


def suspend(p, on):
    h = k32.OpenProcess(0x0800, False, p.pid)
    (ntdll.NtSuspendProcess if on else ntdll.NtResumeProcess)(ctypes.c_void_p(h))
    k32.CloseHandle(ctypes.c_void_p(h))


def heating(s):
    return next((a for a in reversed(s['holds']['active']) if a['name'] == 'Heating'), None)


h = c8a.Host(BIN, os.path.join(OUT, 'host'),
             [dict(name='Heating', route='command', on='desktop', on_fail='continue', max_minutes=30)], 'helper')
folder, st = c8a.desktop_folder(BIN, OUT, 'desktop', hold='Heating')
h.start()
a = c8a.start_agent(BIN, h, folder)
b = None
steps = []
try:
    h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
    h.command({'op': 'hold_stand', 'names': []})
    h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
    steps.append(('A applied, standing', read(st)))
    suspend(a, True)
    time.sleep(2)
    h.kill(); time.sleep(1); h.start()
    steps.append(('host restarted while A hung', read(st), heating(h.state())))
    b = c8a.start_agent(BIN, h, folder)
    h.until('B connected', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 60)
    h.plan_and_start(400)
    s = h.until('capture held', lambda s: s['completed'] >= 3 and read(st) == 'held', 90)
    steps.append(('capture applied it through B', read(st), (heating(s) or {}).get('state')))
    suspend(a, False)
    t = time.time(); seen = []
    while time.time() - t < 40:
        s = h.state()
        seen.append((round(time.time() - t), read(st), (heating(s) or {}).get('state')))
        time.sleep(4)
    steps.append(('A woke mid-capture', seen))
    h.command({'op': 'stop'})
    h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
    time.sleep(40)  # past A's 30 s and any sweep
    s = h.state()
    steps.append(('40 s after Stop', read(st), heating(s), s['holds']['alerts']))
    log = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
    print(json.dumps(dict(steps=steps, fixture_log=log, records=sorted(os.listdir(os.path.join(folder, 'holds')))
                          if os.path.isdir(os.path.join(folder, 'holds')) else []), indent=1))
finally:
    for p in (a, b):
        if p is not None:
            try:
                suspend(p, False)
            except Exception:
                pass
            if p.poll() is None:
                p.kill()
    h.kill()
