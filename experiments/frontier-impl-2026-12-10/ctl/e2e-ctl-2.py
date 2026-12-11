"""Lane ctl, step 2: the holds' buttons, the exposure rule, the lamp settings
and the Capture step's words, through the helper, end to end.

A headless desktop of this build against the real
`strehl-capture-headless --demo` on a port of its own, whose settings file
defines a `command` hold (its program is never run) and an `ask` hold. As
e2e-ctl.py: every exit code recorded before the output is read, LOCALAPPDATA
and the capture settings in --out, the processes it started stopped at the
end.

    python -I e2e-ctl-2.py --repo <worktree> --bin <target/debug> --out <scratch>

Prints one JSON object; exit 0 when every check passed, 1 otherwise.
"""
import argparse, importlib.util, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('ctl1', os.path.join(HERE, 'e2e-ctl.py'))
ctl1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ctl1)
c8a, Desktop, wait = ctl1.c8a, ctl1.Desktop, ctl1.wait


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--repo', required=True)
    a.add_argument('--bin', required=True)
    a.add_argument('--out', required=True)
    args = a.parse_args()
    repo, bins, out = (os.path.abspath(p) for p in (args.repo, args.bin, args.out))
    os.makedirs(os.path.join(out, 'desktop'), exist_ok=True)
    os.makedirs(os.path.join(out, 'local'), exist_ok=True)
    where = 'C:/Windows/System32/where.exe'
    host = c8a.Host(bins, os.path.join(out, 'host'), [
        {'name': 'Heater', 'route': 'command', 'on': 'host', 'hold': [where, 'SECRET-ARG'],
         'release': [where, 'SECRET-ARG'], 'timeout_s': 10},
        {'name': 'Fan', 'route': 'ask', 'line': 'Fan off?'}], 'timer')
    holds_file = os.path.join(host.folder, 'holds.json')
    file_before = open(holds_file, 'rb').read()
    settings = os.path.join(out, 'desktop', 'capture.json')
    with open(settings, 'w') as f:
        json.dump({'controller': host.url(), 'pairing_key': host.key, 'lan': '10.0.0.0/24',
                   'receiver_config': os.path.join(out, 'desktop', 'receiver.json')}, f)
    env = dict(os.environ)
    env['LOCALAPPDATA'] = os.path.join(out, 'local')
    for k in [k for k in env if k.startswith('STREHL_')]:
        del env[k]
    d = Desktop(repo, bins, out, env)
    checks, facts, pid = {}, {}, None

    def form(label, **fields):
        path = os.path.join(out, label + ".json")
        with open(path, 'w') as f:
            json.dump(fields, f)
        return path

    def entries():
        return {e['name']: e for e in host.state()['holds']['entries']}

    host.start()
    try:
        host.command({'op': 'connect'})
        host.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
        code, r = d.run('--timeout', '60', 'launch', '--capture', '--capture-settings', settings,
                        '--output-dir', os.path.join(out, 'results'))
        checks['launch'] = code == 0
        pid = r.get('data', {}).get('pid')
        d.call({'operation': 'open_capture'})
        wait('desktop sees the host', lambda: d.run('snapshot')[1]['data']['result']['capture'].get('online'))
        wait('desktop sees the holds', lambda: (d.run('plan-view')[1]['data']['plan_view'] or {}).get('holds'))

        # Controls: never a command hold, never a program, never a file hold changed.
        code, r = d.run('hold', 'define', '--hold', form('cmd', name='Pump', route='command'))
        checks['command route refused'] = code == 1 and 'Only by-hand and outlet' in (r.get('error') or '')
        code, r = d.run('hold', 'define', '--hold', form('prog', name='Pump', route='ask', hold=['calc.exe']))
        checks['a program refused'] = code in (1, 2) and 'unknown field' in (r.get('error') or '')
        code, r = d.run('hold', 'define', '--hold', form('heater', name='Heater', route='ask'), '--previous', 'Heater')
        checks['file hold not changed'] = code == 1 and 'settings file' in (r.get('error') or '')
        code, r = d.run('hold', 'remove', '--name', 'Heater')
        checks['file hold not removed'] = code == 1 and 'settings file' in (r.get('error') or '')
        code, r = d.run('hold', 'test', '--name', 'Fan')
        checks['test of a by-hand hold refused'] = code == 1

        # Made here, ordered, ticked, switched, removed.
        code, r = d.run('hold', 'define', '--hold', form('lampfan', name='Lamp fan', route='ask',
                                                          line='Lamp fan off?', settle_s=30))
        checks['define ask'] = code == 0 and wait('listed', lambda: entries().get('Lamp fan'), 10)['defined'] == 'ui'
        code, r = d.run('hold', 'earlier', '--name', 'Fan')
        checks['earlier'] = code == 0 and wait('ordered', lambda: list(entries())[0] == 'Fan', 10)
        code, r = d.run('hold', 'tick', '--name', 'Fan', '--ticked', 'on')
        checks['tick'] = code == 0 and wait('ticked', lambda: 'Fan' in host.state()['holds']['confirmed'], 10)
        code, r = d.run('hold', 'enable', '--name', 'Heater', '--enabled', 'off')
        checks['enable off'] = code == 0 and wait('off', lambda: entries()['Heater']['enabled'] is False, 10)
        code, r = d.run('plan-view')
        view = r['data']['plan_view'] or {}
        facts['plan_view_holds'] = view.get('holds')
        facts['preflight'] = view.get('preflight')
        facts['footer'] = view.get('footer')
        checks['words readable'] = (code == 0 and any(e['name'] == 'Lamp fan' for e in view['holds']['entries'])
                                    and isinstance(view['preflight']['blockers'], list)
                                    and 'SECRET-ARG' not in json.dumps(view))
        code, r = d.run('hold', 'remove', '--name', 'Lamp fan')
        checks['remove'] = code == 0 and wait('gone', lambda: 'Lamp fan' not in entries() or None, 10)
        checks['settings file unchanged'] = open(holds_file, 'rb').read() == file_before

        # C1 and C5.
        code, r = d.run('use-exposure-rule')
        checks['exposure rule refused while off'] = code == 1 and 'off' in (r.get('error') or '')
        code, r = d.run('set-lamp-setting', '--ripple-hz', '50')
        checks['50 Hz refused'] = code == 1
        code, r = d.run('set-lamp-setting', '--ripple-hz', '100', '--rung-rule', 'on')
        setting = d.tools()['lamp_check']['setting']
        checks['lamp setting'] = code == 0 and setting['ripple_hz'] == 100 and setting['rung_rule'] is True
        facts['lamp_files'] = sorted(os.listdir(os.path.join(out, 'desktop')))
    except Exception as e:
        checks['no exception'] = False
        facts['exception'] = repr(e)
    finally:
        code, r = d.run('shutdown')
        facts['shutdown'] = {'exit': code, 'error': r.get('error')}
        if pid:
            alive = lambda: str(pid) in subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'],
                                                       capture_output=True, text=True).stdout
            end = time.time() + 30
            while time.time() < end and alive():
                time.sleep(0.5)
            if alive():
                subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True)
                facts['desktop_killed'] = True
        if host.proc and host.proc.poll() is None:
            host.kill()
    passed = all(checks.values())
    print(json.dumps({'passed': passed, 'checks': checks, 'facts': facts, 'calls': d.log}, indent=1))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
