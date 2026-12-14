"""Fifth reading of hold-state: the rule for holds, as real processes on the demo host.

After every hold on an appliance has ended, by whatever mix of desktops, takeovers, hangs, kills
and restarts, the appliance is back in the state it had before the first of them applied, or the
owner is told plainly that it may not be. Since the eighth reading it must be back wherever a process
that can put it back is alive; only `two-pcs-kill` may end told instead.

The fixture honours tokens here (`<state>.honour-tokens`): `hold` keeps `was=<state it found>` in
its token and `release` puts back the state its token names; with no token it changes nothing.
The appliance starts `running`. Desktops A and B are two `hold-desktop-agent` instances on one
folder; "hang" suspends a process, "kill" terminates it (its watchdog then puts back its hold).

    python -I rule.py --bin <target/debug> --out <scratch> [--only <scenario>...]

Each scenario runs twice: the desktop's hold with a `check` and without one.

Prints one JSON line per scenario; exit 1 if any breaks the rule.
"""
import argparse, ctypes, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('c8a', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)
read = c8a.read
ntdll = ctypes.WinDLL('ntdll')
k32 = ctypes.WinDLL('kernel32')
k32.OpenProcess.restype = ctypes.c_void_p

# Words a notice must carry to count as telling the owner the appliance may not be as it was.
TOLD = ('may now be as that earlier hold left it', 'may not be as it was')


def suspend(p, on):
    h = k32.OpenProcess(0x0800, False, p.pid)
    (ntdll.NtSuspendProcess if on else ntdll.NtResumeProcess)(ctypes.c_void_p(h))
    k32.CloseHandle(ctypes.c_void_p(h))


def heating(s):
    return next((a for a in reversed(s['holds']['active']) if a['name'] == 'Heating'), None)


def notices(s):
    return [a['message'] for a in s['holds']['alerts'] if a['name'] == 'Heating']


def release_standing(h):
    """Release-standing, again while the host is still applying (it refuses then)."""
    end = time.time() + 60
    while True:
        try:
            return h.command({'op': 'hold_release_standing'})
        except RuntimeError as e:
            if 'being applied' not in str(e) or time.time() > end:
                raise
            time.sleep(0.5)


def settled(s):
    """No hold on Heating is applied or being applied as far as the host knows."""
    busy = [a for a in s['holds']['active'] if a['name'] == 'Heating' and a['state'] in ('held', 'releasing')]
    asked = [r for r in s['holds'].get('desktop_requests', []) if r['name'] == 'Heating' and r['action'] == 'hold']
    return not busy and not asked and s['phase'] != 'capturing'


def scenario(bins, out, name, checked):
    out = os.path.join(out, name + ('' if checked else '-no-check'))
    h = c8a.Host(bins, os.path.join(out, 'host'),
                 [dict(name='Heating', route='command', on='desktop', on_fail='continue', max_minutes=30)], 'helper')
    folder, st = c8a.desktop_folder(bins, out, 'desktop', hold='Heating')
    if not checked:
        with open(os.path.join(folder, 'holds.json')) as f:
            file = json.load(f)
        for e in file['holds']:
            e['check'] = []
        with open(os.path.join(folder, 'holds.json'), 'w') as f:
            json.dump(file, f)
    with open(st, 'w') as f:
        f.write('running')
    open(st + '.honour-tokens', 'w').close()
    h.start()
    a = c8a.start_agent(bins, h, folder)
    b = None
    steps = []
    try:
        h.until('A', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        if name.startswith('silent-'):
            # Thirteenth reading: A's standing hold; its check then never
            # answers within its limit (10 s). At Start the hold is held
            # again: through A (alive), through B (A dead), or it fails
            # (this host goes on when a hold fails: marked, with a notice).
            h.command({'op': 'hold_stand', 'names': []})
            h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
            time.sleep(1)
            with open(st + '.slow-check', 'w') as f:
                f.write('60')
            if name == 'silent-dead':
                b = c8a.start_agent(bins, h, folder)
                h.until('B', lambda s: sum(1 for x in s['holds']['entries'] if x.get('desktop_connected')) >= 1, 60)
                time.sleep(2)
                a.kill(); a.wait()
            if name == 'silent-fail':
                open(st + '.fail-hold', 'w').close()
            h.command({'op': 'connect'})
            s = h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
            here = s['position']
            h.command({'op': 'mark', 'start': True})
            h.command({'op': 'focus', 'target': here + 399})
            h.until('moved', lambda s: s['position'] == here + 399 and not s['busy'], 60)
            h.command({'op': 'mark', 'start': False})
            t = time.time()
            h.command({'op': 'start'})
            if name == 'silent-fail':
                s = h.until('going on unheld', lambda s: s['completed'] >= 2, 180)
                steps.append(('went on after holding again failed', round(time.time() - t, 1), read(st), notices(s)))
            else:
                # Without a check nothing is silent: a living holder's hold is
                # taken over (one `hold`); A dead, it goes on again through B.
                again = 2 if (checked or name == 'silent-dead') else 1
                h.until('held again', lambda s: read(st + '.log').count('hold was=') >= again and read(st) == 'held', 180)
                steps.append(('held again', round(time.time() - t, 1), read(st)))
                h.until('shooting', lambda s: s['completed'] >= 2, 180)
                steps.append(('first planes', round(time.time() - t, 1), read(st)))
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        elif '-window-' in name:
            # Tenth reading (the review's case): A's standing hold; B already
            # connected; A killed; N s later (before the host's 15 s) B is
            # asked for the hold. It must go on through B, not be taken as on.
            after = int(name.rsplit('-', 1)[1])
            b = c8a.start_agent(bins, h, folder)
            h.until('B', lambda s: sum(1 for x in s['holds']['entries'] if x.get('desktop_connected')) >= 1, 60)
            h.command({'op': 'hold_stand', 'names': []})
            h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
            if name.startswith('capture'):
                h.command({'op': 'connect'})
                s = h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
                here = s['position']
                h.command({'op': 'mark', 'start': True})
                h.command({'op': 'focus', 'target': here + 399})
                h.until('moved', lambda s: s['position'] == here + 399 and not s['busy'], 60)
                h.command({'op': 'mark', 'start': False})
            back = name.startswith('back')
            if back:
                suspend(a, True)  # lost, but alive: it comes back
            else:
                a.kill(); a.wait()
            t = time.time()
            time.sleep(after)
            # The newest Heating record held, its desktop not lost, and the
            # host no longer applying (release-standing is refused meanwhile).
            on_by_b = lambda s: read(st) == 'held' and (heating(s) or {}).get('state') == 'held' \
                and not (heating(s) or {}).get('desktop_lost') and (heating(s) or {}).get('outcome') == 'held'
            if name.startswith('release'):
                # Release-standing inside the window: the heater must come back
                # (A's helper, or the release), and nothing may be left that
                # refuses the next hold.
                release_standing(h)
                h.until('released', lambda s: (heating(s) or {}).get('state') in ('released', 'unknown', 'dismissed', None), 90)
                time.sleep(20)
                steps.append(('released in the window', round(time.time() - t, 1), read(st), notices(h.state())))
                h.command({'op': 'hold_stand', 'names': []})
                h.until('next stand takes', lambda s: read(st + '.log').count('hold was=') >= 2 and read(st) == 'held', 90)
                steps.append(('the next stand took', read(st)))
                release_standing(h)
            elif back:
                # B asks for the hold in the window; then A comes back.
                h.command({'op': 'hold_stand', 'names': []})
                h.until('put on through B', lambda s: read(st + '.log').count('hold was=') >= 2, 60)
                suspend(a, False)
                time.sleep(15)
                steps.append(('A back, B holds', read(st), notices(h.state())))
                release_standing(h)
            elif name.startswith('stand'):
                h.command({'op': 'hold_stand', 'names': []})
                s = h.until('put on again', lambda s: read(st + '.log').count('hold was=') >= 2 and on_by_b(s), 60)
                steps.append(('stood again', round(time.time() - t, 1), read(st)))
                release_standing(h)
            else:
                h.command({'op': 'start'})
                s = h.until('capture held again', lambda s: s['completed'] >= 2
                            and read(st + '.log').count('hold was=') >= 2 and read(st) == 'held', 120)
                steps.append(('capture put it on again', round(time.time() - t, 1), read(st)))
                h.command({'op': 'stop'})
                h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        elif name in ('stand-over-lost', 'capture-over-lost'):
            # Rig, candidate 3: A's standing hold, A closed (killed: its helper
            # puts the heater back), the host showing it unknown; B then asks
            # for the hold. It must go on through B, and come off to running.
            h.command({'op': 'hold_stand', 'names': []})
            h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
            a.kill(); a.wait()
            h.until('unknown', lambda s: (heating(s) or {}).get('state') == 'unknown', 60)
            steps.append(('A closed, host unknown', read(st)))
            b = c8a.start_agent(bins, h, folder)
            h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 60)
            on_by_b = lambda s: read(st) == 'held' and any(
                x['name'] == 'Heating' and x['state'] == 'held' and x.get('desktop') and not x.get('desktop_lost')
                for x in s['holds']['active'])
            if name == 'stand-over-lost':
                h.command({'op': 'hold_stand', 'names': []})
                h.until('put on through B', on_by_b, 60)
                steps.append(('stood through B', read(st), notices(h.state())))
                release_standing(h)
            else:
                h.plan_and_start(400)
                h.until('capture held through B', lambda s: s['completed'] >= 3 and on_by_b(s), 120)
                steps.append(('capture held through B', read(st), notices(h.state())))
                h.command({'op': 'stop'})
                h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        elif name.startswith('night3'):
            # Rig night 3: a stack through A; A closed mid-stack (killed: its
            # watchdog puts it back); the notice dismissed from B; one
            # ordinary stack through B; the host restarts; then the next
            # step's standing hold must apply, not be refused.
            h.plan_and_start(400)
            h.until('capture held', lambda s: s['completed'] >= 3 and read(st) == 'held', 90)
            a.kill(); a.wait()
            h.until('unknown', lambda s: (heating(s) or {}).get('state') == 'unknown', 60)
            b = c8a.start_agent(bins, h, folder)
            h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 60)
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
            h.command({'op': 'hold_dismiss', 'name': 'Heating'})
            steps.append(('A closed mid-stack, dismissed', read(st), notices(h.state())))
            # The second stack: connected already, so plan and start only.
            s = h.until('ready', lambda s: s['phase'] in ('ready', 'stopped') and not s['busy'])
            here = s['position']
            h.command({'op': 'mark', 'start': True})
            h.command({'op': 'focus', 'target': here + 399})
            h.until('moved', lambda s: s['position'] == here + 399 and not s['busy'], 60)
            h.command({'op': 'mark', 'start': False})
            h.command({'op': 'start'})
            h.until('second stack held', lambda s: s['completed'] >= 3 and read(st) == 'held', 90)
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
            h.until('released', settled, 60)
            steps.append(('ordinary stack through B', read(st), notices(h.state())))
            if name == 'night3':
                h.kill(); time.sleep(1); h.start()
            h.until('B again', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 60)
            steps.append(('host restarted', read(st), notices(h.state())))
            h.command({'op': 'hold_stand', 'names': []})
            s = h.until('stood', lambda s: (heating(s) or {}).get('outcome') in ('held', 'failed')
                        and (heating(s) or {}).get('state') != 'releasing', 60)
            stood = heating(s)
            steps.append(('standing hold', read(st), stood.get('outcome'), stood.get('failure')))
            release_standing(h)
            if stood.get('outcome') != 'held':
                raise RuntimeError('the standing hold was refused: ' + str(stood.get('failure')))
        elif name == 'plain':
            h.plan_and_start(400)
            h.until('capture held', lambda s: s['completed'] >= 3 and read(st) == 'held', 90)
            steps.append(('capture held through A', read(st)))
        else:
            h.command({'op': 'hold_stand', 'names': []})
            h.until('standing', lambda s: (heating(s) or {}).get('state') == 'held', 60)
            steps.append(('A applied, standing', read(st)))
            suspend(a, True)
            if name.startswith('restart'):
                time.sleep(2)
                h.kill(); time.sleep(1); h.start()
                steps.append(('host restarted while A hung', read(st), notices(h.state())))
            if name.startswith('two-pcs'):
                # B on another PC: its own records folder (and helper), the
                # same appliance.
                b_folder, _ = c8a.desktop_folder(bins, out, 'desktop-b', hold='Heating')
                with open(os.path.join(folder, 'holds.json')) as f:
                    same = f.read()
                with open(os.path.join(b_folder, 'holds.json'), 'w') as f:
                    f.write(same)
                if name.endswith('normal'):
                    with open(st + '.normal', 'w') as f:
                        f.write('running')
                b = c8a.start_agent(bins, h, b_folder)
            else:
                b = c8a.start_agent(bins, h, folder)
            h.until('B', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']), 60)
            if name.startswith('dismiss') or name.startswith('two-pcs') or name == 'release-now':
                h.until('unknown', lambda s: (heating(s) or {}).get('state') == 'unknown', 60)
                if name == 'release-now':
                    h.command({'op': 'hold_release_lost', 'name': 'Heating'})
                    time.sleep(8)
                    s = h.state()
                    steps.append(('Release now through B (no token)', read(st), (heating(s) or {}).get('state'),
                                  notices(s)))
                else:
                    h.command({'op': 'hold_dismiss', 'name': 'Heating'})
                    steps.append(('dismissed', read(st), (heating(h.state()) or {}).get('state')))
            h.plan_and_start(400)
            s = h.until('capture held', lambda s: s['completed'] >= 3 and read(st) == 'held', 90)
            steps.append(('capture running', read(st), (heating(s) or {}).get('state'),
                          'by B' if (heating(s) or {}).get('desktop') not in (None,) else ''))
            if name.endswith('kill') or name.startswith('two-pcs'):
                suspend(a, False); a.kill(); a.wait()
                steps.append(('A killed mid-capture', read(st)))
            else:
                suspend(a, False)
                steps.append(('A woke mid-capture', read(st)))
            time.sleep(20)
            steps.append(('20 s later', read(st), (heating(h.state()) or {}).get('state')))
        if not name.startswith('night3') and not name.endswith('-over-lost') and '-window-' not in name \
                and not name.startswith('silent-'):
            h.command({'op': 'stop'})
            h.until('stopped', lambda s: s['phase'] == 'stopped' and not s['busy'], 120)
        h.until('every hold ended', settled, 120)
        time.sleep(60)  # past a woken desktop's release after another's, its confirmation, retries
        s = h.state()
        final, told = read(st), [m for m in notices(s) if any(t in m for t in TOLD)]
        # Eighth reading: where a process that can put the appliance back is
        # alive, it must be back. Only in two-pcs-kill can nothing put back
        # the state from before (the first hold's token was spent under the
        # second, which found it held, and the program puts nothing back with
        # no token): there the owner must be told.
        ok = final == 'running' or (name == 'two-pcs-kill' and bool(told))
        log = [l.split(' ', 1)[1] for l in read(st + '.log').splitlines()]
        records = sorted(os.listdir(os.path.join(folder, 'holds'))) if os.path.isdir(os.path.join(folder, 'holds')) else []
        return dict(scenario=name, check=checked, passed=ok, final=final, told=told, notices=notices(s), steps=steps,
                    fixture_log=log, records_left=records)
    finally:
        for p in (a, b):
            if p is not None:
                try:
                    suspend(p, False)
                except Exception:
                    pass
                if p.poll() is None:
                    p.kill(); p.wait()
        if h.proc.poll() is None:
            h.kill()
        # The agents' watchdog helpers outlive them while records remain.
        subprocess.run(['powershell', '-NoProfile', '-Command',
                        "Get-CimInstance Win32_Process -Filter \"Name='hold-desktop-agent.exe'\" | "
                        f"Where-Object {{ $_.CommandLine -like '*{out}*' }} | "
                        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)


ALL = ['plain', 'release-now', 'dismiss', 'dismiss-kill', 'restart', 'restart-kill', 'night3', 'night3n',
       'two-pcs-kill', 'two-pcs-kill-normal', 'stand-over-lost', 'capture-over-lost',
       *[f'{what}-window-{n}' for what in ('stand', 'capture', 'release', 'back') for n in (0, 1, 3, 10)],
       'silent-live', 'silent-dead', 'silent-fail']
# Every case runs with the desktop's `check` and without one (eleventh
# reading: the window cases too; they ran with a check only before).

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--bin', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--check', choices=('both', 'yes', 'no'), default='both',
                    help='run the variants with a check, without one, or both')
    args = ap.parse_args()
    failed = False
    for name in args.only or ALL:
        for checked in {'both': (False, True), 'yes': (True,), 'no': (False,)}[args.check]:
            try:
                r = scenario(os.path.abspath(args.bin), os.path.abspath(args.out), name, checked)
            except Exception as e:
                r = dict(scenario=name, check=checked, passed=False, error=str(e))
            failed |= not r['passed']
            print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)
