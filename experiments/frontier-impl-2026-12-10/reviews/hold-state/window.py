"""Review of hold-state (candidate 3 gap): the rig's sequence, and the same sequence inside the host's
15 s before it calls a desktop lost.
  rig     B stands Heating; B is killed (its watchdog puts the heater back); 20 s later desktop C sends
          hold_stand; then release-standing.
  window  the same, with C's hold_stand sent 3 s after B is killed.
  capture the window case with a capture started instead of a stand.
The appliance is the honour-tokens fixture, starting 'running'.
usage: python -I window.py <e2e-holds.py> <bin dir> <out> <case...>"""
import importlib.util, json, os, subprocess, sys, time

E2E, BIN, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
spec = importlib.util.spec_from_file_location('c8a', E2E)
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)
read = c8a.read


def heating(s):
    return next((a for a in reversed(s['holds']['active']) if a['name'] == 'Heating'), None)


def notices(s):
    return [a['message'][:90] for a in s['holds']['alerts'] if a['name'] == 'Heating']


def run(case):
    out = os.path.join(OUT, case)
    h = c8a.Host(BIN, os.path.join(out, 'host'),
                 [dict(name='Heating', route='command', on='desktop', on_fail='stop', max_minutes=30)], 'helper')
    folder, st = c8a.desktop_folder(BIN, out, 'desktop', hold='Heating')
    open(st, 'w').write('running')
    open(st + '.honour-tokens', 'w').close()
    h.start()
    b = c8a.start_agent(BIN, h, folder)
    c = None
    steps = []
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'hold_stand', 'names': []})
        h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
        steps.append(('B stood it', read(st), (heating(h.state()) or {}).get('state')))
        b.kill(); b.wait()
        time.sleep(20 if case == 'rig' else 3)
        s = h.state()
        steps.append(('B killed', read(st), (heating(s) or {}).get('state'), notices(s)))
        c = c8a.start_agent(BIN, h, folder)
        h.until('C', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 60)
        if case == 'capture':
            try:
                h.plan_and_start(400)
            except Exception as e:
                steps.append(('start refused', str(e)[-160:]))
            time.sleep(25)
            s = h.state()
            steps.append(('capture 25 s on', read(st), (heating(s) or {}).get('state'), s['phase'],
                          s.get('completed'), notices(s)))
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: s['phase'] in ('stopped', 'ready', 'complete') and not s['busy'], 120)
        else:
            reply = h.command({'op': 'hold_stand', 'names': []})
            time.sleep(25)
            s = h.state()
            steps.append(('C stood it, 25 s on', read(st), (heating(s) or {}).get('state'),
                          (heating(s) or {}).get('desktop'), notices(s)))
            h.command({'op': 'hold_release_standing'})
        time.sleep(15)
        s = h.state()
        steps.append(('released', read(st), (heating(s) or {}).get('state'), notices(s)))
        log = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
        return dict(case=case, steps=steps, log=log)
    finally:
        for p in (b, c):
            if p is not None and p.poll() is None:
                p.kill(); p.wait()
        h.kill()
        subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"Name='hold-desktop-agent.exe'\" | "
                        f"Where-Object {{ $_.CommandLine -like '*{out}*' }} | "
                        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)


for case in sys.argv[4:]:
    try:
        r = run(case)
    except Exception as e:
        r = dict(case=case, error=repr(e))
    print(json.dumps(r, indent=1), flush=True)
