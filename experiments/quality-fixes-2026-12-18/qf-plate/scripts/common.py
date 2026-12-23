"""Lane qf-plate, the proofs. Everything is scratch: copies of the three trial photographs' folders, LOCALAPPDATA, a
catalogue of those runs only, capture settings with a dead end (127.0.0.1:9). The library is only read."""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-plate')
from lock import QUIET, avail, held  # noqa: E402,F401

W = pathlib.Path('C:/strehl-scratch/impl/qf-plate/proof')
TRIAL = pathlib.Path('C:/strehl-scratch/impl/qf-plates')
LIB = pathlib.Path('<library>')
REL = pathlib.Path('C:/strehl-scratch/impl/qf-plate/bin/2')
C24 = pathlib.Path('C:/strehl-scratch/impl/qf-c24/package/c24')
CTL = 'C:/strehl-scratch/impl/wt/qf-plate/scripts/strehl-control.py'
SETTINGS = pathlib.Path('C:/strehl-scratch/impl/qf-clidevelop/settings-copy')
MINCAT = 'C:/strehl-scratch/impl/wt/qf-c24/experiments/quality-fixes-2026-12-18/qf-restack/scripts/mincatalog.py'
RUN = {'green-gold-scarab': 'strehl-1797767951276-29528-0', 'glitter-weevil': 'strehl-1797683000194-2892-1',
       'green-scarab': 'strehl-1797682068740-2892-0'}
PUB = {'green-gold-scarab': '<published>/green-gold-scarab-result-HDR (2).avif',
       'glitter-weevil': '<published>/glitter-weevil-result-HDR (4).avif',
       'green-scarab': '<published>/green-scarab-result-HDR (2).avif'}
WORDS = {'artist': '<name>', 'copyright': '<copyright>'}
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
ENV['LOCALAPPDATA'] = ENV['XDG_STATE_HOME'] = str(W / 'local')
BELOW = 0x4000


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def say(*a):
    line = ' '.join(str(x) for x in a)
    with open(W / 'proof.log', 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


def develop(exe, args, out):
    out = pathlib.Path(out)
    out.unlink(missing_ok=True)
    t = time.time()
    p = subprocess.run([str(exe), 'develop'] + [str(a) for a in args] + ['--out', str(out)], env=ENV, capture_output=True,
                       text=True, encoding='utf-8', errors='replace', creationflags=BELOW)
    with open(W / 'develop.log', 'a', encoding='utf-8') as f:
        f.write('\n$ %s develop %s --out %s\nexit %d\n%s%s\n' % (exe, ' '.join(map(str, args)), out, p.returncode, p.stdout, p.stderr))
    say('develop', out.name, 'exit', p.returncode, '%.0f s' % (time.time() - t), p.stderr[-300:] if p.returncode else '')
    if p.returncode:
        raise SystemExit(p.returncode)
    return out


def ctl(exe, session, *args, timeout=120):
    r = subprocess.run([sys.executable, '-I', CTL, '--exe', str(exe), '--session-file', str(session), '--timeout',
                        str(min(timeout, 300)), *[str(a) for a in args]], capture_output=True, text=True, env=ENV,
                       timeout=timeout + 120, creationflags=BELOW)
    return r.returncode, r.stdout, r.stderr


def modify_date(path):
    m = re.search(rb'(\d{4}):(\d\d):(\d\d) (\d\d):(\d\d):(\d\d)', pathlib.Path(path).read_bytes()[:1 << 20])
    return None if not m else '%s-%s-%sT%s:%s:%s' % tuple(x.decode() for x in m.groups())


class Desk:
    """One headless desktop of `exe` on a scratch catalogue of `copies`, driven through strehl-control.py."""

    def __init__(self, tag, exe, copies, exports):
        self.exe, self.dir = exe, W / 'desk' / tag
        self.dir.mkdir(parents=True)
        self.session, self.copies, self.exports = self.dir / 'ready.json', copies, exports
        self.catalog = catalog(self.dir / 'cat', copies, exports)

    def __enter__(self):
        for d in (self.exports, W / 'local'):
            d.mkdir(parents=True, exist_ok=True)
        rc, o, e = ctl(self.exe, self.session, 'launch', '--grant', self.copies, '--grant', self.exports, '--output-dir',
                       self.dir / 'out', '--catalog', self.catalog, '--capture-settings', self.dir / 'cat' / 'capture.json',
                       timeout=180)
        if rc:
            raise RuntimeError('launch %d %s %s' % (rc, o[-400:], e[-400:]))
        self.pid = json.loads(self.session.read_text(encoding='utf-8'))['pid']
        return self

    def __exit__(self, *_):
        rc, o, e = ctl(self.exe, self.session, 'shutdown', timeout=60)
        import psutil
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
        say('call', json.dumps(command)[:200], 'exit', rc, o.strip()[-500:] if rc else '')
        if ok and rc:
            raise RuntimeError('call failed')
        return rc, o

    def wait(self, want, limit=300, label=''):
        t = time.time()
        while time.time() - t < limit:
            _, s = self.snap()
            if want(s):
                return s
            time.sleep(1.5)
        raise RuntimeError('timed out: ' + label)

    def open(self, name):
        i = stack_of(self.catalog, name)
        self.call({'operation': 'select_stack', 'id': i})
        return self.wait(lambda s: s.get('photo_ready') and s.get('active_stack') == i, label='open ' + name)

    def export_ticked(self):
        self.call({'operation': 'export_ticked_presets'})
        time.sleep(4)
        s = self.wait(lambda s: not s['export_capabilities']['station'].get('running'), 700, 'export')
        st = s['export_capabilities']['station']
        say('export:', st.get('result'), st.get('error'))
        return st


def catalog(d, copies, exports):
    """A scratch catalogue folder: the copied runs, the owner's presets with every destination moved, the words."""
    d.mkdir(parents=True)
    names = [n for n in RUN.values() if (copies / n).exists()]
    r = subprocess.run([sys.executable, '-I', MINCAT, str(SETTINGS / 'projects.json'), str(copies), str(d / 'c.projects.json'), *names],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)
    p = json.loads((SETTINGS / 'export-presets.json').read_text(encoding='utf-8'))
    p['destinations'] = {k: str(exports) for k in p.get('destinations', {})}
    p['names'] = {}
    (d / 'export-presets.json').write_text(json.dumps(p, indent=2), encoding='utf-8')
    (d / 'studio.json').write_text(json.dumps(WORDS), encoding='utf-8')
    (d / 'capture.json').write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
                                                'receiver_config': str(d / 'receiver.json')}), encoding='utf-8')
    return d / 'c.projects.json'


def stack_of(cat, name):
    d = json.loads(pathlib.Path(cat).read_text(encoding='utf-8'))
    return next(n['id'] for n in d['nodes'] if any(RUN[name] in str(r) for r in n.get('revisions') or []))


def geometry(name):
    """The trial's frame as set_plate gives it: centre and size in the photograph's pixels, the picture's turn."""
    g = json.loads((TRIAL / 'work' / 'geom.json').read_text())[name]
    x, y = g['centre']
    if g['turns']:
        x, y = 9504 - y, x
    return {'center': [x, y], 'size': g['frame'], 'turn_deg': -(90 * g['turns'] + g['angle'])}
