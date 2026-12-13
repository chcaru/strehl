"""Review of hold-state (afb290bbd), process level on the demo host.
usage: python -I attacks.py <e2e-holds.py> <bin dir> <out> <case...>
  window-stand-N    B stands Heating; B killed; N s later desktop C sends hold_stand
  window-capture-N  the same with a capture started N s after the kill
  slow-S            B stands Heating with a `check` that takes S s; then a capture starts with B alive
  byhand            B stands Heating; the appliance is put back by hand (running); a capture starts
  costs             Start to first shot: no hold / a hold applied at Start / a standing hold taken over
The appliance is slowhold.py (restores what its token says; `check` reads the state)."""
import importlib.util, json, os, subprocess, sys, time

E2E, BIN, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
spec = importlib.util.spec_from_file_location('c8a', E2E)
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)
read = c8a.read
HERE = os.path.dirname(os.path.abspath(__file__))
PROG = [sys.executable, os.path.join(HERE, 'slowhold.py')]


def heating(s):
    return next((a for a in reversed(s['holds']['active']) if a['name'] == 'Heating'), None)


def notices(s):
    return [a['message'][:110] for a in s['holds']['alerts'] if a['name'] == 'Heating']


def journal(h):
    out = []
    root = os.path.join(h.folder, 'journals')
    for d in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        p = os.path.join(root, d, 'events.jsonl')
        if os.path.exists(p):
            out.append([json.loads(l) for l in open(p, encoding='utf-8')])
    return out


def setup(case, holds=True, on_fail='stop'):
    out = os.path.join(OUT, case)
    entries = [dict(name='Heating', route='command', on='desktop', on_fail=on_fail, max_minutes=90)] if holds else []
    h = c8a.Host(BIN, os.path.join(out, 'host'), entries, 'helper')
    folder = os.path.join(out, 'desktop'); os.makedirs(folder, exist_ok=True)
    st = os.path.join(folder, 'state')
    open(st, 'w').write('running')
    json.dump({'holds': [dict(name='Heating', hold=PROG + ['hold', st], release=PROG + ['release', st],
                              check=PROG + ['check', st], timeout_s=20)]},
              open(os.path.join(folder, 'holds.json'), 'w'))
    h.start()
    return h, folder, st, out


def cleanup(h, procs, out):
    for p in procs:
        if p is not None and p.poll() is None:
            p.kill(); p.wait()
    if h.proc.poll() is None:
        h.kill()
    subprocess.run(['powershell', '-NoProfile', '-Command',
                    "Get-CimInstance Win32_Process -Filter \"Name='hold-desktop-agent.exe'\" | "
                    f"Where-Object {{ $_.CommandLine -like '*{out}*' }} | "
                    "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)


def plan(h, planes=200):
    s = h.until('ready', lambda s: s['phase'] in ('ready', 'stopped', 'complete') and not s['busy'], 60)
    if not s.get('connected', True) or s['phase'] == 'disconnected':
        h.command({'op': 'connect'})
    s = h.until('ready', lambda s: s['phase'] in ('ready', 'stopped', 'complete') and not s['busy'], 60)
    here = s['position']
    h.command({'op': 'mark', 'start': True})
    h.command({'op': 'focus', 'target': here + planes - 1})
    h.until('moved', lambda s: s['position'] == here + planes - 1 and not s['busy'], 60)
    h.command({'op': 'mark', 'start': False})


def stood(h):
    h.command({'op': 'hold_stand', 'names': []})
    h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)


def window(case, kind, n):
    h, folder, st, out = setup(case)
    b = c8a.start_agent(BIN, h, folder); c = None
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'connect'})
        plan(h)
        stood(h)
        b.kill(); b.wait()
        appliance_after_kill = read(st)
        c = c8a.start_agent(BIN, h, folder)
        time.sleep(n)
        t = time.time()
        res = dict(case=case, appliance_after_kill=appliance_after_kill)
        if kind == 'stand':
            try:
                h.command({'op': 'hold_stand', 'names': []})
            except Exception as e:
                res['stand_refused'] = str(e)[-160:]
            time.sleep(20)
            s = h.state()
            res.update(appliance_20s=read(st), host=(heating(s) or {}).get('state'), notices=notices(s))
        else:
            try:
                h.command({'op': 'start'})
            except Exception as e:
                res['start_refused'] = str(e)[-160:]
            time.sleep(25)
            s = h.state()
            res.update(appliance_25s=read(st), host=(heating(s) or {}).get('state'), phase=s['phase'],
                       completed=s.get('completed'), notices=notices(s))
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: not s['busy'] and s['phase'] != 'capturing', 120)
            j = journal(h)[-1] if journal(h) else []
            shots = 0; ev = []
            for e in j:
                if e['event'] in ('capture_complete', 'capture_buffered'):
                    shots += 1
                elif e['event'].startswith('hold'):
                    ev.append((shots, e['event'], {k: e['data'].get(k) for k in
                                                   ('adopted', 'outcome', 'reason', 'from_plane', 'ended', 'held')
                                                   if e['data'].get(k) is not None}))
            res['journal'] = ev
        res['log'] = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
        return res
    finally:
        cleanup(h, (b, c), out)


def slow(case, secs):
    h, folder, st, out = setup(case)
    open(st + '.check-s', 'w').write(str(secs))
    b = c8a.start_agent(BIN, h, folder)
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'connect'})
        plan(h)
        stood(h)
        time.sleep(3)
        t = time.time()
        res = dict(case=case)
        try:
            h.command({'op': 'start'})
        except Exception as e:
            res['start_refused'] = str(e)[-200:]
        end = time.time() + 60
        while time.time() < end:
            s = h.state()
            if s.get('completed', 0) >= 1 or s['phase'] in ('stopped', 'complete', 'fault', 'ready') and not s['busy'] and time.time() - t > 3:
                break
            time.sleep(0.2)
        res['start_to_first_shot_or_end_s'] = round(time.time() - t, 1)
        s = h.state()
        res.update(phase=s['phase'], message=s.get('message', '')[:200], appliance=read(st),
                   host=(heating(s) or {}).get('state'), notices=notices(s))
        if s['phase'] == 'capturing':
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: not s['busy'] and s['phase'] != 'capturing', 120)
        res['log'] = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
        return res
    finally:
        cleanup(h, (b,), out)


def byhand(case):
    h, folder, st, out = setup(case)
    b = c8a.start_agent(BIN, h, folder)
    try:
        h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.command({'op': 'connect'})
        plan(h)
        stood(h)
        open(st, 'w').write('running')  # the owner puts the heating back by hand
        res = dict(case=case)
        try:
            h.command({'op': 'start'})
        except Exception as e:
            res['start_refused'] = str(e)[-200:]
        time.sleep(15)
        s = h.state()
        res.update(appliance_15s=read(st), host=(heating(s) or {}).get('state'), phase=s['phase'],
                   message=s.get('message', '')[:160], notices=notices(s))
        try:
            h.command({'op': 'stop'})
        except Exception as e:
            res['stop'] = str(e)[-80:]
        h.until('stopped', lambda s: not s['busy'] and s['phase'] != 'capturing', 120)
        time.sleep(5)
        s = h.state()
        res.update(appliance_after=read(st), notices_after=notices(s))
        res['log'] = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
        return res
    finally:
        cleanup(h, (b,), out)


def costs(case):
    res = dict(case=case)
    for kind in ('none', 'fresh', 'standing'):
        times = []
        for rep in range(3):
            h, folder, st, out = setup(f'{case}-{kind}-{rep}', holds=(kind != 'none'))
            b = c8a.start_agent(BIN, h, folder) if kind != 'none' else None
            try:
                if b:
                    h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
                h.command({'op': 'connect'})
                plan(h, 50)
                if kind == 'standing':
                    stood(h); time.sleep(2)
                t = time.time()
                h.command({'op': 'start'})
                h.until('first shot', lambda s: s.get('completed', 0) >= 1, 120)
                times.append(round(time.time() - t, 2))
                h.command({'op': 'stop'})
                h.until('stopped', lambda s: not s['busy'] and s['phase'] != 'capturing', 120)
            finally:
                cleanup(h, (b,), out)
        res[kind] = times
    return res


for name in sys.argv[4:]:
    try:
        if name.startswith('window-'):
            _, kind, n = name.split('-')
            r = window(name, kind, float(n))
        elif name.startswith('slow-'):
            r = slow(name, float(name.split('-', 1)[1]))
        elif name == 'byhand':
            r = byhand(name)
        elif name.startswith('costs'):
            r = costs(name)
        else:
            r = dict(case=name, error='unknown case')
    except Exception as e:
        r = dict(case=name, error=repr(e)[:300])
    print(json.dumps(r), flush=True)
