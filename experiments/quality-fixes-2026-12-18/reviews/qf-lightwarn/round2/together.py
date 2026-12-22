"""Review of qf-lightwarn, delta: the real desktop against the host's own code (bc05f10e0) on 127.0.0.1.

    python -I together.py <strehl-ui.exe> <strehl_capture test exe> <work dir> <png dir> <script name> [...]

The host side is `review-serve-tests.rs` (this review's): the host's worker, session, web server, transfer and plug code,
with the host lane's loopback stand-ins for the camera, the PC and the two plugs, limits 6 times shorter. The desktop is
the lane's build, headless, with LOCALAPPDATA, catalog, settings and receiver settings in <work>; screenshots are offscreen.
Nothing real is reached. Every second the host's own /api/state and the desktop's snapshot are read; each change of what
either says is a line of <work>/<script>.txt. Below normal priority, under the lock.
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('R', os.environ.get('RUN_RV', str(HERE / 'run-rv.py')))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
CTL = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-review-lightwarn-src2\scripts\strehl-control.py')
LOW = 0x00004000
sys.stdout.reconfigure(encoding='utf-8')

# A step: a command for the host ("!..."), a wait in seconds, a picture ("png:name[:route]"), or "until:<text>:<limit s>",
# which waits for the text in the host's state.
SCRIPTS = {
    # The plug does not answer during and after a run; the light's switch-off is owed, then paid.
    'plug': ['!stack 6', 'until:"phase":"capturing":20', 3, '!plugs gone', 'png:tg-plug-flight', 'until:may still be on:90',
             5, 'png:tg-plug-owed', 'png:tg-plug-owed-library:library', 20, '!plugs back', 25, 'png:tg-plug-paid'],
    # The PC goes away in a run: waited for, then the run ends as a fault, the camera goes off after its time.
    'pc': ['!stack 12', 'until:"phase":"capturing":20', 3, '!pc gone', 'until:waiting_for_pc:60', 3, 'png:tg-pc-wait',
           'until:"phase":"fault":90', 4, 'png:tg-pc-fault', 'until:Strehl switched the camera off:200', 5,
           'png:tg-pc-off', '!pc back', 4, '!recover', 12, 'png:tg-pc-recovered'],
    # The PC goes away and comes back within the time.
    'pcback': ['!stack 8', 'until:"phase":"capturing":20', 3, '!pc gone', 'until:waiting_for_pc:60', 5, '!pc back', 6,
               'until:"phase":"complete":90', 8],
    # A message stands at the end of a run; then the host goes silent (a restart, a cable) and does not come back.
    'silent': ['!stack 3', 'until:"phase":"capturing":20', 2, '!plugs gone', 'until:may still be on:90', 5, '!web down', 25,
               'png:tg-ended-then-silent', 40, '!web up', 12, '!plugs back', 25],
    # The same, the plugs gone early enough for the run's own switch-off to meet them.
    'silent2': ['!stack 6', 'until:"phase":"capturing":20', 1, '!plugs gone', 'until:may still be on:90', 5, '!web down', 25,
                'png:tg-ended-then-silent', 40, '!web up', 10],
    # A fault with the camera left on for its time; the host goes silent: the clock time the desktop gives.
    'clock': ['!stack 12', 'until:"phase":"capturing":20', 3, '!pc gone', 'until:camera_off_in_s":[0-9]:90', 6, '!web down',
              75, 'png:tg-clock-stale', 60, '!web up', 10],
    # A group fails with the plugs gone: failure, light kept on for the exposure, the owed switch-off, together.
    'both': ['!stack 6', 'until:"phase":"capturing":20', 3, '!group fails', 'until:"phase":"fault":60', 5,
             'png:tg-group-fails', '!plugs gone', 'until:may still be on:120', 5, 'png:tg-both', 'png:tg-both-glance:capture',
             20, '!plugs back', 30],
    # The camera stops answering in the run.
    'camera': ['!stack 6', 'until:"phase":"capturing":20', 3, '!camera silent', 'until:"phase":"(fault|disconnected)":90', 8,
               'png:tg-camera-silent', 10],
    # The PC answers, but takes 2 s for each RAW: slower than the camera (a weak Wi-Fi).
    'slow': ['!pc slow', '!stack 8', 'until:"phase":"capturing":20', 40, '!pc back', 'until:"phase":"complete":120', 3],
    # The plug's address answers as another device.
    'other': ['!stack 3', 'until:"phase":"capturing":20', 1, '!plug light other', 'until:may still be on:90', 5, '!plugs back', 20],
}


def main():
    ui, host, work, png = (pathlib.Path(a).resolve() for a in sys.argv[1:5])
    R.refuse_owner_area(work, png)
    work.mkdir(parents=True, exist_ok=True)
    png.mkdir(parents=True, exist_ok=True)
    import re
    for name in sys.argv[5:]:
        run(ui, host, work / name, png, name, SCRIPTS[name], re)


def run(ui, host, work, png, name, steps, re):
    work.mkdir()
    base = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_', 'HTTP_PROXY', 'HTTPS_PROXY'))}
    at = work / 'host'
    (at / 'temp').mkdir(parents=True)
    henv = dict(base, STREHL_REVIEW_SERVE=str(at), TEMP=str(at / 'temp'), TMP=str(at / 'temp'),
                LOCALAPPDATA=str(at / 'temp'), STREHL_REVIEW_LEFT_S='90')
    env = dict(base, LOCALAPPDATA=str(work / 'local'))
    (work / 'local').mkdir()
    ticket = R.acquire('together-' + name)
    t0 = time.time()
    out = open(work.parent / (name + '.txt'), 'w', encoding='utf-8')

    def say(*a):
        line = '%6.1f  %s' % (time.time() - t0, ' '.join(str(x) for x in a))
        print(line, flush=True)
        out.write(line + '\n')
        out.flush()
    hlog = open(work / 'host.log', 'w', encoding='utf-8')
    p = subprocess.Popen([str(host), '--exact', 'worker::review_serve_tests::review_serve_for_a_desktop', '--nocapture'],
                         env=henv, stdout=hlog, stderr=subprocess.STDOUT, creationflags=LOW)
    session = work / 'session' / 'ready.json'
    session.parent.mkdir()

    def ctl(*args, s=None, timeout=100):
        cmd = [sys.executable, '-I', str(CTL), '--exe', str(ui)] + (['--session-file', str(s)] if s else [])
        r = subprocess.run(cmd + ['--timeout', str(timeout), *args], capture_output=True, text=True, env=env,
                           timeout=timeout + 60, creationflags=LOW)
        return r.returncode, r.stdout, r.stderr
    launched = False
    try:
        while not (at / 'port.txt').exists():
            if p.poll() is not None or time.time() - t0 > 60:
                raise SystemExit('host did not start: ' + (work / 'host.log').read_text(encoding='utf-8')[-1500:])
            time.sleep(0.2)
        port = int((at / 'port.txt').read_text())
        say('host', R.sha(host)[:16], 'desktop', R.sha(ui)[:16], 'script', steps)
        settings = work / 'capture.json'
        settings.write_text(json.dumps({'controller': 'http://127.0.0.1:%d' % port, 'pairing_key': '0' * 48,
                                        'lan': '10.0.0.0/24', 'receiver_config': str(work / 'receiver.json')}))
        (work / 'receiver.runs.json').write_text('{}')
        rc, o, e = ctl('launch', '--capture', '--capture-settings', str(settings), '--catalog', str(work / 'live.projects.json'),
                       '--output-dir', str(work / 'results'), s=session)
        launched = rc == 0
        say('desktop launch', rc, e.strip()[-300:])
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        last = [None, None]

        def look():
            try:
                q = urllib.request.Request('http://127.0.0.1:%d/api/state' % port, headers={'Authorization': 'Bearer ' + '0' * 48})
                s = json.loads(opener.open(q, timeout=3).read())
                f = s.get('failure') or {}
                h = {'phase': s['phase'], 'done': '%s/%s' % (s['completed'], s['total']), 'power.error': s['power']['error'],
                     'off_in': s['power']['camera_off_in_s'] is not None, 'light': s['power']['light'].get('on', s['power']['light'].get('error')),
                     'camera': s['power']['camera'].get('on', s['power']['camera'].get('error')), 'failure': f.get('message'), 'reason': f.get('reason'),
                     'storage': [s['storage'].get('state'), s['storage'].get('message'), s['storage'].get('held_raws')]}
                raw = json.dumps(s, separators=(',', ':'))
            except Exception as x:
                h, raw = {'host': 'no answer (%s)' % type(x).__name__}, ''
            r2, o2, _ = ctl('snapshot', s=session, timeout=20)
            snap = json.loads(o2).get('data', {}).get('result', {}) if r2 == 0 else {}
            cap = snap.get('capture') or {}
            d = {'standing': [(x['title'], x['text']) for x in (cap.get('plan_view') or {}).get('standing', ['?'])],
                 'online': cap.get('online'), 'state_error': cap.get('host_state_error'), 'connection': (cap.get('connection_error') or '')[:90],
                 'notices': [(n['severity'], n['resolved'], n['text']) for n in (snap.get('notices') or [])],
                 'line': (cap.get('plan_view') or {}).get('preflight', {}).get('summary')}
            for i, (who, v) in enumerate((('HOST   ', h), ('DESKTOP', d))):
                if v != last[i]:
                    was = last[i] or {}
                    say(who, json.dumps({k: x for k, x in v.items() if was.get(k) != x or k not in was}, ensure_ascii=False))
                    last[i] = v
            return raw
        look()
        for step in steps:
            if isinstance(step, (int, float)):
                end = time.time() + step
                while time.time() < end:
                    look()
                    time.sleep(0.6)
            elif step.startswith('!'):
                with open(at / 'do.txt', 'a', newline='\n') as f:
                    f.write(step[1:] + '\n')
                time.sleep(0.4)
                said = (at / 'done.txt').read_text().splitlines()[-1:] if (at / 'done.txt').exists() else []
                say('STEP   ', step[1:], said)
            elif step.startswith('until:'):
                _, rest = step.split(':', 1)
                want, limit = rest.rsplit(':', 1)
                end = time.time() + float(limit)
                while time.time() < end:
                    if re.search(want, look()):
                        say('SEEN   ', want)
                        break
                    time.sleep(0.6)
                else:
                    say('NOT SEEN', want, 'in', limit, 's')
            else:
                _, pic, *route = step.split(':')
                extra = []
                rc, o, e = ctl('screenshot', '--route', (route or ['capture'])[0], '--capture-settings', str(settings), '--size',
                               '1680x1050', '--png', str(png / (pic + '.png')), '--catalog', str(work / (pic + '.projects.json')), *extra)
                say('PICTURE', pic, rc, e.strip()[-200:])
        look()
    finally:
        if launched:
            say('desktop shutdown', ctl('shutdown', s=session)[0])
        with open(at / 'do.txt', 'a', newline='\n') as f:
            f.write('quit\n')
        try:
            p.wait(20)
        except subprocess.TimeoutExpired:
            p.kill()  # started above, by its own handle
        say('host exit', p.returncode)
        R.release(ticket)
        out.close()


if __name__ == '__main__':
    main()
