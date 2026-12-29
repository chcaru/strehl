"""Reviewer's kit: made photographs and headless desktops with settings of their own in scratch."""
import os, sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(float(os.environ.get('GUARD_GB', '2.5')))
import base64, hashlib, json, os, re, shutil, subprocess, threading, time
from pathlib import Path
import numpy as np, psutil, tifffile
R = Path(r'G:\strehl-work\tb-review-history-on')
WT = Path(r'C:\strehl-scratch\impl\wt\tb-review-history-on')
CTL = WT / 'scripts/strehl-control.py'
HEAD, MAIN = (R / 'probes/trial-bin/head', R / 'probes/trial-bin/main') if os.environ.get('TRYOUT') else (R / os.environ.get('NEW', 'bin5/head'), R / os.environ.get('OLD', 'bin4/head'))
LINEAR = ('Strehl scene-linear master v1; RGB32Float; BT.709 primaries; D65; linear transfer; unclipped pre-tone values; '
          '1.0 is sensor-normalized reference white.')

def say(what, value=''):
    print(f'{what}{": " if value != "" else ""}{value}', flush=True)

def env(state, on):
    for d in ('local', 'roaming', 'cache', 'tmp'):
        (state / d).mkdir(parents=True, exist_ok=True)
    e = {k: v for k, v in os.environ.items() if not k.startswith(('STREHL_', 'BENCH_'))}
    e |= {'LOCALAPPDATA': str(state / 'local'), 'APPDATA': str(state / 'roaming'), 'STREHL_CACHE_DIR': str(state / 'cache'),
          'TEMP': str(state / 'tmp'), 'TMP': str(state / 'tmp'), 'USERPROFILE': str(state / 'roaming'), 'HOME': str(state / 'roaming')}
    return e | ({'STREHL_EDIT_HISTORY': 'on'} if on else {})

def made(run, w=900, h=600, linear=True):
    run.mkdir(parents=True)
    y, x = np.mgrid[:h, :w].astype('f4')
    l = np.clip(1 - np.hypot((x - w/2) / (w*.3), (y - h/2) / (h*.3)) ** 2, 0, 1) ** .5 * (.7 + .3 * np.sin(x / 6) * np.sin(y / 5)) * np.where(x > w*.55, 1, .15)
    l = np.where(np.hypot(x - w*.4, y - h*.45) < h*.012, .9, l)
    rgb = np.stack([l * 28000, l * 36000, l * 20000], -1) + 250
    tifffile.imwrite(run / 'result.tiff', rgb.clip(0, 65535).astype('u2'), photometric='rgb')
    if linear:
        tifffile.imwrite(run / 'master.tiff', ((rgb / 65535) ** 2.2).astype('f4'), photometric='rgb', metadata=None, software='Strehl scene-linear master v1', description=LINEAR)
    (run / 'render.log').write_text(f'wrote           : result.partial.tiff ({w} x {h}, 16-bit RGB, Malvar-He-Cutler demosaic)\n')
    return run

class Desk:
    def __init__(self, exe, run, state, on=False):
        self.exe, self.run, self.state, self.env, self.on = exe / 'strehl-ui.exe', run, state, env(state, on), on
        (state / 'capture.json').write_text('{}')
        (state / 'library').mkdir(exist_ok=True); (state / 'source').mkdir(exist_ok=True)
        cat = state / 'projects.json'
        cat.exists() or cat.write_text(json.dumps({'layout': {}, 'nodes': [], 'selected': None, 'next_node_id': 1, 'runs': [{
            'directory': str(run), 'source': str(state / 'source'), 'output': str(run / 'result.tiff'), 'log': str(run / 'render.log'),
            'label': 'A made picture', 'created': 1, 'status': 'Saved', 'frames': 1, 'settings': {}, 'exposure': None, 'gate': None, 'workers': 1}]}))
        self.pointer = state / f'session-{time.time_ns()}.json'
    def __enter__(self):
        self.pid = self.ctl('launch', '--open-run', self.run, '--catalog', self.state / 'projects.json', '--capture-settings',
                            self.state / 'capture.json', '--output-dir', self.state / 'library')['data']['pid']
        end = time.time() + 90
        while not self.snap()['photo_ready'] and time.time() < end: time.sleep(.3)
        time.sleep(1); return self
    def __exit__(self, *_):
        for _ in range(20):
            if not self.ctl('shutdown', ok=False).get('error'): break
            time.sleep(1)
        end = time.time() + 40
        while psutil.pid_exists(self.pid) and time.time() < end: time.sleep(.2)
        if psutil.pid_exists(self.pid): say('  DID NOT CLOSE', self.pid)
    def ctl(self, *a, ok=True):
        r = subprocess.run([sys.executable, '-I', str(CTL), '--exe', str(self.exe), '--session-file', str(self.pointer), '--timeout', '90', *map(str, a)],
                           capture_output=True, text=True, env=self.env, encoding='utf-8')
        try: got = json.loads(r.stdout)
        except ValueError: raise RuntimeError(f'{a}: {r.returncode} {r.stdout} {r.stderr}')
        if ok and r.returncode: raise RuntimeError(f'{a}: {got}')
        return got
    def snap(self):
        got = self.ctl('snapshot')['data']; return got['result'] | {'revision': got['revision']}
    def do(self, operation, **fields):
        for _ in range(20):
            ask = {'expected_revision': self.snap()['revision'], 'command': {'operation': operation} | fields}
            if self.on: ask |= {'author': 'agent r', 'why': 'to see'}
            p = self.state / 'request.json'; p.write_text(json.dumps(ask), encoding='utf-8')
            got = self.ctl('call', '--request', p, ok=False)
            if 'Workspace changed' not in (got.get('error') or '') and 'still to be done' not in (got.get('error') or ''): return got
            time.sleep(.4)
        return got
    def export(self, name, fmt, **k):
        end_ = {'jpeg': '.jpg'}.get(fmt, '.' + fmt)
        got = self.do('export', file_name=name, format=fmt, **k)
        if got.get('error'): return got['error']
        end = time.time() + 240
        while time.time() < end:
            f = next((p for d in (self.run, self.state / 'library') for p in d.rglob(name + end_)), None)
            if f and not self.snap()['export_capabilities'].get('running'):
                a = f.stat().st_size; time.sleep(1.2)
                if a and f.stat().st_size == a: return f
            time.sleep(.4)
        return 'no file came'

def model(exe, edits, state, call, person=False, on=True, **more):
    r = subprocess.run([str(exe / 'strehl-history.exe'), *(['--person'] if person else [])], text=True, capture_output=True, encoding='utf-8',
                       env=env(state, on), input=json.dumps({'call': call, 'edits': str(edits)} | more))
    try: return json.loads(r.stdout)
    except ValueError: return {'refused': f'NO ANSWER {r.returncode} {r.stdout[:200]} {r.stderr[:300]}'}

def step(exe, edits, state, change, person=False, on=True, by='bench agent', **more):
    now = model(exe, edits, state, 'begin', person, on)
    if 'refused' in now: return now
    change(now['settings'])
    end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
    who = {} if person else {'by': {'kind': 'agent', 'name': by}}
    return model(exe, edits, state, 'step', person, on, settings=now['settings'], **who, **end, **more)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()[:16]
