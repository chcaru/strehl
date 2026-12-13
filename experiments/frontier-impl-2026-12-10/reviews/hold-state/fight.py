"""Review of hold-state (rig re-test fix): desktop A applies a standing hold and hangs; desktop B
(a second instance on the same folder) runs "Release now"; a capture then applies the hold
through B; A wakes mid-capture. Does A undo the capture's hold?
usage: python -I fight.py <src root> <bin dir> <out>"""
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
    time.sleep(3)
    b = c8a.start_agent(BIN, h, folder)
    h.until('unknown', lambda s: (heating(s) or {}).get('state') == 'unknown', 60)
    time.sleep(6)
    steps.append(('A hung, host unknown, B connected', read(st)))
    h.command({'op': 'hold_release_lost', 'name': 'Heating'})
    s = h.until('released by B', lambda s: (heating(s) or {}).get('ended') == 'by_hand', 60)
    steps.append(('Release now through B', read(st), heating(s).get('state')))
    h.plan_and_start(400)
    s = h.until('capture held', lambda s: s['completed'] >= 3 and read(st) == 'held', 90)
    steps.append(('capture applied it again', read(st), (heating(s) or {}).get('state'),
                  'by desktop', (heating(s) or {}).get('desktop')))
    suspend(a, False)
    t = time.time()
    flips = []
    while time.time() - t < 45:
        s = h.state()
        flips.append((round(time.time() - t), read(st), (heating(s) or {}).get('state'), s['phase']))
        time.sleep(3)
    steps.append(('A woke mid-capture', flips[::2]))
    h.command({'op': 'stop'})
    h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
    time.sleep(3)
    steps.append(('after stop', read(st), heating(h.state())))
    log = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
    print(json.dumps(dict(steps=steps, fixture_log=log), indent=1))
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
