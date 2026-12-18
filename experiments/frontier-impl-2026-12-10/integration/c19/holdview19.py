"""Candidate 19, part 2: the plan view's frame time with a hold defined (the root's last cells, item 1).

  python -I holdview19.py <out> --flag-is-mine

The real `strehl-capture-headless --demo` (c19\\bins) with one host hold, Heating (the hold fixture, a state
file; route command, settle 900 s), and a marked plan with a highlight ladder (a group of 4 every second plane and
a shorter rung). Four cases: 350 or 1,500 planes, and the hold's cap inside the plan (max_minutes 16: the cap
falls a minute after its 15-minute settle, so a cap line is formatted) or outside it (max_minutes 1440). In each
case a headless desktop first reads the plan view's cap lines (`plan-view`, not timed) to show which it is; then
nine traced offscreen renders of Capture (`scripts/strehl-control.py screenshot --capture --route capture
--input-script --frame-trace`, 1680x1050, 20 s of redraws, candidate 18's ladder script; the hold rows are drawn
in the plan column's last step on every frame, `capture-plan.rs` after_step -> `capture-holds.rs` plan_rows ->
`View::plan_cap_words`), arms interleaved on cw-off B B cw-off on on cw-off B:
  on     = c19\\package, the defaults
  cw-off = c19\\package with STREHL_CAP_WORDS=off only
  B      = c18\\package2
Per run: update time, frame cost and interval p50/p95/p99 (c18/smooth18.py trace_summary), the render's peak
working set and private, host load before and after. The quiet rule before and after each run; the idle probe
before and after each case. Every desktop and host uses scratch settings, LOCALAPPDATA and ports.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('s19', os.path.join(HERE, 'smooth19.py'))
s19 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s19)
s18, e2e, G = s19.s18, s19.e2e, s19.G
ARMS = {'on': (s19.EXE['N'], {}), 'cw-off': (s19.EXE['N'], {'STREHL_CAP_WORDS': 'off'}), 'B': (s19.EXE['B'], {})}
ORDER = ['on', 'cw-off', 'B', 'B', 'cw-off', 'on', 'on', 'cw-off', 'B']
CASES = [(350, 'in', 16), (350, 'out', 1440), (1500, 'in', 16), (1500, 'out', 1440)]


def owner_back(line):
    m = re.search(r'idle_s=([\d,]+) wow=(\d+)', line)
    return not m or int(m.group(1).replace(',', '')) < 60 or m.group(2) != '0'


def setup(base, planes, max_minutes):
    if os.path.exists(base):
        shutil.rmtree(base)
    for sub in ('settings', 'local', 'reg', 'desk', 'runs'):
        os.makedirs(os.path.join(base, sub))
    G.check('candidate 19 hold-view scratch', base)
    hold = e2e.fixture_entry(s19.BINS, 'Heating', os.path.join(base, 'fixture'))
    hold.update(settle_s=900, max_minutes=max_minutes, on_fail='continue')
    h = e2e.Host(s19.BINS, os.path.join(base, 'host'), [hold], 'helper')
    h.start()
    h.command({'op': 'connect'})
    h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
    here = h.state()['position']
    h.command({'op': 'mark', 'start': True})
    h.command({'op': 'focus', 'target': here + planes - 1})
    h.until('moved', lambda s: s['position'] == here + planes - 1 and s['phase'] in ('ready', 'complete')
            and not s['busy'], 240)
    h.command({'op': 'mark', 'start': False})
    s = h.state()
    # Shutter codes are numerator << 16 | denominator: sort the camera's list by duration, not by code.
    seconds = lambda c: (c >> 16) / max(c & 0xFFFF, 1)
    opts = sorted((s.get('exposure') or {}).get('shutter_options') or [], key=seconds)
    info = {'planned': s.get('planned'), 'shutter': (s.get('exposure') or {}).get('shutter'),
            'shutter_options': [f'{c >> 16}/{c & 0xFFFF}' for c in opts]}
    try:
        # The ladder: a group of 4 every second plane at a shorter shutter, and one shorter rung (the camera's
        # two shortest; the demo camera lists three).
        a, b = opts[1], opts[0]
        h.command({'op': 'highlight', 'highlight': {'shutter': a, 'every': 2, 'first_plane': 1,
                                                    'last_plane': 4294967295, 'shots': 4, 'shorter': b}})
        info['highlight'] = (h.state().get('plan') or {}).get('highlight')
    except Exception as e:  # noqa: BLE001
        info['highlight_error'] = str(e)[-300:]
    receiver = os.path.join(base, 'reg', 'receiver.json')
    with open(receiver, 'w') as f:
        json.dump({"bind": f"127.0.0.1:{e2e.free_port()}", "lan": "10.0.0.0/24", "key": "x" * 32,
                   "folder": os.path.join(base, 'reg', 'runs'), "compress_raw": True}, f)
    with open(os.path.join(base, 'reg', 'receiver.runs.json'), 'w') as f:
        json.dump({}, f)
    settings = os.path.join(base, 'settings', 'capture.json')
    with open(settings, 'w') as f:
        json.dump({'controller': h.url(), 'pairing_key': h.key, 'lan': '10.0.0.0/24', 'receiver_config': receiver}, f)
    return h, settings, info


def env(base, extra, launcher=False):
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
    if not launcher:
        e['LOCALAPPDATA'] = base
    e.update(extra)
    return e


def cap_words(base, settings):
    """A headless desktop (N, defaults) reads the plan view's cap lines once (not timed)."""
    e = env(base, {}, launcher=True)
    e['STREHL_RIG_SCR'] = base
    r = subprocess.run([sys.executable, os.path.join(s19.RIG, 'launch.py'), 'pv', '--scratch-local',
                        os.path.join(base, 'local'), '--exe', s19.EXE['N']], capture_output=True, text=True, env=e)
    ctl = [sys.executable, '-I', s19.CTL, '--exe', s19.EXE['N'], '--session-file',
           os.path.join(base, 'desk', 'pv.json'), '--timeout', '60']
    words = None
    try:
        end = time.time() + 30
        while time.time() < end:
            p = subprocess.run(ctl + ['plan-view'], capture_output=True, text=True, env=e)
            try:
                v = json.loads(p.stdout.strip().splitlines()[-1])
                holds = ((v.get('data') or {}).get('plan_view') or {}).get('holds') or {}
                words = {'caps': holds.get('caps'), 'entries': len(holds.get('entries') or []),
                         'strip': json.dumps((v.get('data') or {}).get('plan_view') or {})[:0]}
                if holds:
                    break
            except (ValueError, IndexError):
                pass
            time.sleep(1)
    finally:
        subprocess.run(ctl + ['shutdown'], capture_output=True, text=True, env=e)
    return {'launch_exit': r.returncode, 'words': words}


def render(arm, base, settings, d):
    exe, extra = ARMS[arm]
    os.makedirs(os.path.join(d, 'local'))
    os.makedirs(os.path.join(d, 'out'))
    script = os.path.join(d, 'script.json')
    with open(script, 'w') as f:
        json.dump(s18.LADDER_SCRIPT, f)
    cmd = [s18.BASH, s18.WITHLOCK, f'holdview19-{os.path.basename(d)}', sys.executable, '-I', s19.CTL, '--exe', exe,
           '--timeout', '240', 'screenshot', '--capture', '--route', 'capture', '--capture-settings', settings,
           '--catalog', os.path.join(d, 'shot-projects.json'), '--output-dir', os.path.join(d, 'out'),
           '--size', '1680x1050', '--png', os.path.join(d, 'end.png'), '--input-script', script,
           '--frame-trace', os.path.join(d, 'trace.json')]
    peak = s18.Peak(exe)
    with open(os.path.join(d, 'render.log'), 'w') as f:
        rc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env(os.path.join(d, 'local'), extra)).returncode
    mem = peak.result()
    tr = os.path.join(d, 'trace.json')
    return {'exit': rc, 'summary': s18.trace_summary(tr) if os.path.exists(tr) else None, 'memory': mem}


def main():
    out = os.path.abspath(sys.argv[1])
    s19.FLAG_IS_MINE = '--flag-is-mine' in sys.argv
    os.makedirs(out, exist_ok=True)
    for planes, where, max_minutes in CASES:
        name = f'p{planes}-{where}'
        before = s18.idle()[0]
        base = os.path.join(out, name)
        summary = {'case': name, 'planes': planes, 'cap': where, 'max_minutes': max_minutes, 'order': ORDER,
                   'runs': {}, 'complete': False}
        h = None
        try:
            h, settings, info = setup(base, planes, max_minutes)
            summary['host'] = info
            summary['plan_view'] = cap_words(base, settings)
            print(name, 'setup', json.dumps(info)[:300], json.dumps(summary['plan_view'])[:500], flush=True)
            for n, arm in enumerate(ORDER):
                why = s19.quiet_now()
                if why:
                    summary['stopped'] = f'run {n} not started: {why}'
                    break
                d = os.path.join(base, 'runs', f'{n:02d}-{arm}')
                load_before = s18.idle()[0]
                res = render(arm, base, settings, d)
                res.update(arm=arm, host_load={'before': load_before, 'after': s18.idle()[0]})
                why = s19.quiet_now()
                print(name, n, arm, json.dumps(res)[:400], flush=True)
                if why:
                    os.rename(d, d + '-discarded')
                    summary['stopped'] = f'run {n} discarded: {why}'
                    break
                summary['runs'][f'{n:02d}-{arm}'] = res
                s19.write(os.path.join(base, 'summary.json'), summary)
        finally:
            if h is not None:
                for p in e2e.helper_parents(os.path.join(base, 'settings', 'holds')):
                    subprocess.run(['taskkill', '/PID', str(p['pid']), '/F'], capture_output=True)
                h.kill()
        summary['complete'] = len(summary['runs']) == len(ORDER)
        after = s18.idle()[0]
        summary['idle_probe'] = {'before': before, 'after': after, 'owner_back': owner_back(after)}
        if summary['idle_probe']['owner_back']:
            summary['complete'] = False
            summary['incomplete'] = f'the owner came to the PC during the case: {after}'
        s19.write(os.path.join(base, 'summary.json'), summary)
        print(name, 'probe', json.dumps(summary['idle_probe']), 'complete', summary['complete'], flush=True)
        if not summary['complete']:
            print('STOPPED', flush=True)
            return 1
    print('DONE', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
