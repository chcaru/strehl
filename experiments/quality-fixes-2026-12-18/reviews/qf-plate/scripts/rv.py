"""Review lane qf-review-plate: helpers. Everything is scratch: copies of runs, LOCALAPPDATA, a small catalogue, capture
settings with a dead end (127.0.0.1:9). The library and the author's folders are only read."""
import contextlib
import ctypes
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

W = pathlib.Path('C:/strehl-scratch/impl/qf-review-plate')
LIB = pathlib.Path(os.environ['STREHL_REVIEW_LIBRARY'])
NEW = pathlib.Path('C:/strehl-scratch/impl/qf-plate/bin/2')
C24 = pathlib.Path('C:/strehl-scratch/impl/qf-c24/package/c24')
NCLI, NUI = NEW / 'strehl.exe', NEW / 'strehl-ui.exe'
OCLI, OUI = C24 / 'strehl-cli.exe', C24 / 'Strehl.exe'
CTL = 'C:/strehl-scratch/impl/wt/qf-review-plate/scripts/strehl-control.py'
SETTINGS = W / 'settings'
MINCAT = 'C:/strehl-scratch/impl/wt/qf-c24/experiments/quality-fixes-2026-12-18/qf-restack/scripts/mincatalog.py'
P = 'strehl-1795715293316-42828-0'          # the author did not use it: dark key, Adaptive, exposure 1.02
GOLD = 'strehl-1797767951276-29528-0'       # the owner's usual develop (contrast 20, vibrance 50, saturation 10)
WEEVIL = 'strehl-1797683000194-2892-1'
KEEP = ('master.tiff', 'result.tiff', 'result.strehl-edits.json', 'region-recipe.json', 'render.log', 'evidence.strehl', 'live.strehl',
        'result.four-shot-groups.json', 'result.partial.depth.json', 'result.partial.depth.tif', 'highlight-report.jsonl')
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
ENV['LOCALAPPDATA'] = ENV['XDG_STATE_HOME'] = str(W / 'local')
BELOW = 0x4000
L = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, Q, QUIET = L / 'gpu.lock', L / 'queue', L / 'quiet.flag'
PRE = ['--export-presets', SETTINGS / 'export-presets.json', '--preset']

if not SETTINGS.exists():
    SETTINGS.mkdir(parents=True)
    for n in ('export-presets.json', 'develop-presets.json', 'projects.json'):
        shutil.copyfile('C:/strehl-scratch/impl/qf-clidevelop/settings-copy/' + n, SETTINGS / n)
(W / 'local').mkdir(exist_ok=True)


class MS(ctypes.Structure):
    _fields_ = [('l', ctypes.c_uint32), ('load', ctypes.c_uint32)] + [(k, ctypes.c_uint64) for k in 'abcdefg']


def avail():
    m = MS()
    m.l = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.b / 2 ** 30


def alive(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = ctypes.c_uint32()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(h)
    return code.value == 259


def waiting():
    out = []
    for p in sorted(Q.glob('*.txt')):
        tail = p.stem.rsplit('-', 1)[-1]
        if tail.isdigit() and int(tail) > 100 and not alive(int(tail)):
            continue
        out.append(p.name)
    return out


@contextlib.contextmanager
def held(what, need_gb=14.0):
    while QUIET.exists():
        time.sleep(20)
    ticket = Q / ('%s-qf-review-plate-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), os.getpid()))
    ticket.write_text('qf-review-plate %s pid %d\n' % (what, os.getpid()))
    got = False
    try:
        while True:
            if waiting()[:1] == [ticket.name] and not QUIET.exists() and not LOCK.exists() and avail() >= need_gb:
                try:
                    LOCK.mkdir()
                    got = True
                    (LOCK / 'owner.txt').write_text('qf-review-plate %s pid %d %s\n' % (what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                    if QUIET.exists():
                        (LOCK / 'owner.txt').unlink()
                        LOCK.rmdir()
                        got = False
                    else:
                        break
                except FileExistsError:
                    pass
            time.sleep(4)
        ticket.unlink(missing_ok=True)
        yield
    finally:
        ticket.unlink(missing_ok=True)
        if got:
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def say(*a):
    line = ' '.join(str(x) for x in a)
    with open(W / 'review.log', 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


RES = W / 'result.json'


def keep(key, value):
    out = json.loads(RES.read_text(encoding='utf-8')) if RES.exists() else {}
    out[key] = value
    RES.write_text(json.dumps(out, indent=1), encoding='utf-8')
    say(key, json.dumps(value)[:1800])


def develop(exe, args, out, ok=True, env=None):
    """One `develop`; returns the file. Watches the memory line (stops its own child under 10 GB)."""
    import psutil
    out = pathlib.Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    t = time.time()
    cmd = [str(exe), 'develop'] + [str(a) for a in args] + ['--out', str(out)]
    p = subprocess.Popen(cmd, env={**ENV, **(env or {})}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                         creationflags=BELOW)
    peak, stopped, proc = 0, False, psutil.Process(p.pid)
    while p.poll() is None:
        try:
            peak = max(peak, proc.memory_info().peak_wset)
        except psutil.Error:
            pass
        if avail() < 10:
            p.kill()          # only this child
            stopped = True
        time.sleep(0.2)
    text = p.stdout.read()
    with open(W / 'develop.log', 'a', encoding='utf-8') as f:
        f.write('\n$ %s\nexit %d\n%s\n' % (' '.join(cmd), p.returncode, text))
    develop.last = {'exit': p.returncode, 's': round(time.time() - t, 1), 'peak_gb': round(peak / 2 ** 30, 2), 'text': text, 'stopped': stopped}
    say('develop', pathlib.Path(exe).parent.name, out.parent.name + '/' + out.name, 'exit', p.returncode, '%.1f s' % (time.time() - t),
        '%.1f GB' % (peak / 2 ** 30), text[-300:] if p.returncode else '')
    if p.returncode and ok:
        raise SystemExit(p.returncode)
    return out


def ctl(exe, session, *args, timeout=120):
    r = subprocess.run([sys.executable, '-I', CTL, '--exe', str(exe), '--session-file', str(session), '--timeout', str(min(timeout, 300)),
                        *[str(a) for a in args]], capture_output=True, text=True, env=ENV, timeout=timeout + 120, creationflags=BELOW)
    return r.returncode, r.stdout, r.stderr


def modify_date(path):
    m = re.search(rb'(\d{4}):(\d\d):(\d\d) (\d\d):(\d\d):(\d\d)', pathlib.Path(path).read_bytes()[:1 << 20])
    return None if not m else '%s-%s-%sT%s:%s:%s' % tuple(x.decode() for x in m.groups())


def copy_run(name, to):
    d = to / name
    d.mkdir(parents=True, exist_ok=True)
    for n in KEEP:
        if (LIB / name / n).exists() and not (d / n).exists():
            shutil.copyfile(LIB / name / n, d / n)
    return d


def catalog(d, copies, exports, words=None):
    d.mkdir(parents=True)
    names = [p.name for p in copies.iterdir() if p.is_dir()]
    r = subprocess.run([sys.executable, '-I', MINCAT, str(SETTINGS / 'projects.json'), str(copies), str(d / 'c.projects.json'), *names],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)
    p = json.loads((SETTINGS / 'export-presets.json').read_text(encoding='utf-8'))
    p['destinations'] = {k: str(exports) for k in p.get('destinations', {})}
    p['names'] = {}
    (d / 'export-presets.json').write_text(json.dumps(p, indent=2), encoding='utf-8')
    (d / 'studio.json').write_text(json.dumps(words or {'artist': 'x', 'copyright': 'x'}), encoding='utf-8')
    (d / 'capture.json').write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
                                                'receiver_config': str(d / 'receiver.json')}), encoding='utf-8')
    return d / 'c.projects.json'


class Desk:
    """One headless desktop of `exe` on a scratch catalogue of `copies`, driven through strehl-control.py. `cat` reuses one."""

    def __init__(self, tag, exe, copies, exports, cat=None):
        self.exe, self.dir = exe, W / 'desk' / ('%s-%d' % (tag, int(time.time())))
        self.dir.mkdir(parents=True)
        self.session, self.copies, self.exports = self.dir / 'ready.json', copies, exports
        self.catalog = cat or catalog(self.dir / 'cat', copies, exports)

    def __enter__(self):
        self.exports.mkdir(parents=True, exist_ok=True)
        rc, o, e = ctl(self.exe, self.session, 'launch', '--grant', self.copies, '--grant', self.exports, '--output-dir', self.dir / 'out',
                       '--catalog', self.catalog, '--capture-settings', self.catalog.parent / 'capture.json', timeout=180)
        if rc:
            raise RuntimeError('launch %d %s %s' % (rc, o[-400:], e[-400:]))
        self.pid = json.loads(self.session.read_text(encoding='utf-8'))['pid']
        return self

    def __exit__(self, *_):
        import psutil
        rc, o, e = ctl(self.exe, self.session, 'shutdown', timeout=60)
        for _ in range(60):
            if not psutil.pid_exists(self.pid):
                break
            time.sleep(1)
        else:
            psutil.Process(self.pid).kill()      # only the scratch desktop this script started, by its pid
            say('stopped by its pid', self.pid)
        say('shutdown exit', rc)

    def snap(self):
        rc, o, e = ctl(self.exe, self.session, 'snapshot')
        if rc:
            raise RuntimeError('snapshot %d %s %s' % (rc, o[-300:], e[-300:]))
        d = json.loads(o)['data']
        return d['revision'], d['result']

    def call(self, command, ok=True):
        for attempt in range(8):
            rev, _ = self.snap()
            req = self.dir / 'request.json'
            req.write_text(json.dumps({'expected_revision': rev, 'command': command}), encoding='utf-8')
            rc, o, e = ctl(self.exe, self.session, 'call', '--request', req)
            if rc and 'revision' in (o + e) and attempt < 7:
                continue
            break
        say('call', json.dumps(command)[:160], 'exit', rc, (o.strip() + e.strip())[-400:] if rc else '')
        if ok and rc:
            raise RuntimeError('call failed')
        return rc, o + e

    def wait(self, want, limit=300, label=''):
        t = time.time()
        while time.time() - t < limit:
            _, s = self.snap()
            if want(s):
                return s
            time.sleep(1.0)
        raise RuntimeError('timed out: ' + label)

    def open(self, name):
        d = json.loads(pathlib.Path(self.catalog).read_text(encoding='utf-8'))
        i = next(n['id'] for n in d['nodes'] if any(name in str(r) for r in n.get('revisions') or []))
        self.call({'operation': 'select_stack', 'id': i})
        return self.wait(lambda s: s.get('photo_ready') and s.get('active_stack') == i, label='open ' + name)

    def export_ticked(self):
        self.call({'operation': 'export_ticked_presets'})
        time.sleep(4)
        s = self.wait(lambda s: not s['export_capabilities']['station'].get('running'), 800, 'export')
        st = s['export_capabilities']['station']
        say('export:', st.get('result'), st.get('error'))
        return st


def edits(run):
    return json.loads((run / 'result.strehl-edits.json').read_text(encoding='utf-8'))
