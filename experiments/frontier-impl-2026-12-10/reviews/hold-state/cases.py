"""Review of lane hold-state: cases the author did not run.
usage: python -I cases.py <e2e-holds.py> <bin dir> <out> <case...>
  slow      the desktop alive but silent 25 s (process suspended) during a capture, then resumed
  settle    the desktop killed during the hold's settle wait
  secondpc  two desktops define the hold; the one holding it hangs (suspended); the other answers
  relaunch  one desktop hangs (suspended) and a second instance on the same folder starts
"""
import ctypes, importlib.util, json, os, sys, time

E2E, BIN, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
spec = importlib.util.spec_from_file_location('c8a', E2E)
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)
read = c8a.read
ntdll = ctypes.WinDLL('ntdll')
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p


def suspend(p, on):
    h = k32.OpenProcess(0x0800, False, p.pid)  # PROCESS_SUSPEND_RESUME
    (ntdll.NtSuspendProcess if on else ntdll.NtResumeProcess)(ctypes.c_void_p(h))
    k32.CloseHandle(ctypes.c_void_p(h))


def heating(s):
    return next((a for a in reversed(s['holds']['active']) if a['name'] == 'Heating'), None)


def releases(st):
    return [l for l in read(st + '.log').splitlines() if ' release arg=' in l]


def journal(h):
    out = []
    for root, _, files in os.walk(os.path.join(h.folder, 'journals')):
        if 'events.jsonl' in files:
            for line in open(os.path.join(root, 'events.jsonl'), encoding='utf-8'):
                e = json.loads(line)
                if e['event'].startswith('hold') or e['event'] in ('capture_complete', 'capture_buffered'):
                    out.append((e['event'], e['data'].get('reason') or e['data'].get('ended') or e['data'].get('held') or e['data'].get('from_plane')))
    return out


def host(name, settle=0):
    h = c8a.Host(BIN, os.path.join(OUT, name + '-host'),
                 [dict(name='Heating', route='command', on='desktop', on_fail='continue', max_minutes=30, settle_s=settle)],
                 'helper')
    return h


def slow():
    h = host('slow')
    folder, st = c8a.desktop_folder(BIN, OUT, 'slow-desktop', hold='Heating')
    h.start(); agent = c8a.start_agent(BIN, h, folder)
    try:
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.plan_and_start(planes=600)
        h.until('planes', lambda s: s['completed'] >= 3 and read(st) == 'held', 60)
        suspend(agent, True); t = time.time()
        time.sleep(float(os.environ.get('STALL_S', '25')))
        during = (heating(h.state()) or {}).get('state')
        appliance_during = read(st)
        suspend(agent, False)
        seen = []
        end = time.time() + 40
        while time.time() < end:
            s = h.state()
            seen.append((round(time.time() - t), (heating(s) or {}).get('state'), read(st), s['phase']))
            time.sleep(2)
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        time.sleep(3)
        s = h.state()
        return dict(case='slow desktop (25 s silent, then back)', host_during=during, appliance_during=appliance_during,
                    after_resume=seen[::3], phase_after=s['phase'], alerts=s['holds']['alerts'],
                    release_runs=len(releases(st)), journal=journal(h)[-8:])
    finally:
        if agent.poll() is None: agent.kill()
        h.kill()


def settle():
    h = host('settle', settle=60)
    folder, st = c8a.desktop_folder(BIN, OUT, 'settle-desktop', hold='Heating')
    h.start(); agent = c8a.start_agent(BIN, h, folder)
    try:
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.plan_and_start(planes=200)
        h.until('settling', lambda s: read(st) == 'held' and (s.get('starting') or {}).get('stage') == 'hold', 60)
        t = c8a.now_ms(); agent.kill(); agent.wait()
        released = c8a.wait_released(st, 30)
        time.sleep(20)
        s1 = h.state()
        shown = (heating(s1) or {}).get('state')
        h.until('shooting', lambda s: s['completed'] >= 3, 120)
        h.command({'op': 'stop'})
        h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        time.sleep(3)
        s = h.state()
        j = journal(h)
        return dict(case='desktop killed in the settle wait', appliance_released_after_ms=(c8a.release_ms(st) or 0) - t if released else None,
                    host_shown_20s_later=shown, phase=s['phase'], alerts=[a['message'][:60] for a in s['holds']['alerts']],
                    marks=[x for x in j if x[0] == 'hold_marked'], summary=[x for x in j if x[0] in ('hold_released', 'holds')],
                    first_shot_index=next((i for i, x in enumerate(j) if x[0] in ('capture_complete', 'capture_buffered')), None),
                    mark_index=next((i for i, x in enumerate(j) if x[0] == 'hold_marked'), None))
    finally:
        if agent.poll() is None: agent.kill()
        h.kill()


def hung_with_other(name, same_folder):
    h = host(name)
    folder_a, st = c8a.desktop_folder(BIN, OUT, name + '-desktop-a', hold='Heating')
    h.start(); a = c8a.start_agent(BIN, h, folder_a)
    b = None
    try:
        h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'hold_stand', 'names': []})
        h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
        if same_folder:
            folder_b = folder_a
        else:
            # A second PC: its own folder and file, the same hold name and program.
            folder_b = os.path.join(OUT, name + '-desktop-b'); os.makedirs(folder_b, exist_ok=True)
            json.dump(json.load(open(os.path.join(folder_a, 'holds.json'))), open(os.path.join(folder_b, 'holds.json'), 'w'))
        if not same_folder:
            b = c8a.start_agent(BIN, h, folder_b); time.sleep(6)
        suspend(a, True)  # desktop A hangs, its hold applied
        if same_folder:
            time.sleep(3); b = c8a.start_agent(BIN, h, folder_b)  # the user starts another instance
        t = time.time()
        timeline = []
        time.sleep(20)
        # Leaving Capture: release the standing holds while A hangs.
        h.command({'op': 'hold_release_standing'})
        end = time.time() + 30
        while time.time() < end:
            s = h.state()
            timeline.append((round(time.time() - t), (heating(s) or {}).get('state'), bool(s['holds']['alerts']), read(st)))
            time.sleep(3)
        s = h.state()
        return dict(case=name + ' (release standing while A hangs)', appliance=read(st), host_state=(heating(s) or {}).get('state'),
                    host_ended=(heating(s) or {}).get('ended'),
                    host_released_at=(heating(s) or {}).get('released_at_unix_ms'),
                    alerts=s['holds']['alerts'], timeline=timeline[::2])
    finally:
        for p in (a, b):
            if p is not None:
                try:
                    suspend(p, False)
                except Exception:
                    pass
                if p.poll() is None: p.kill()
        h.kill()


CASES = dict(slow=slow, settle=settle, secondpc=lambda: hung_with_other('secondpc', False),
             relaunch=lambda: hung_with_other('relaunch', True))
for name in sys.argv[4:]:
    try:
        r = CASES[name]()
    except Exception as ex:
        r = dict(case=name, error=repr(ex))
    print(json.dumps(r), flush=True)
