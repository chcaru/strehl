"""Lane qf-keyarea: a scratch desktop. Copies of two runs, LOCALAPPDATA, a catalogue of those runs only, capture settings with a
dead end (127.0.0.1:9). The library is only read; every desktop is driven through scripts/strehl-control.py."""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
from lock import held, avail  # noqa: F401
S = pathlib.Path('C:/strehl-scratch/impl/qf-keyarea'); G = pathlib.Path('G:/strehl-work/qf-keyarea/desk')
WT = pathlib.Path('C:/strehl-scratch/impl/wt/qf-keyarea')
LIB = pathlib.Path('<library>')
C24 = pathlib.Path('C:/strehl-scratch/impl/qf-c24/package/c24')
SETTINGS = pathlib.Path('C:/strehl-scratch/impl/qf-clidevelop/settings-copy')
MINCAT = WT / 'experiments/quality-fixes-2026-12-18/qf-restack/scripts/mincatalog.py'
RUN = {'dragonfly': '<run>', 'weevil': '<run>'}
WORDS = {'artist': 'A. N. Photographer', 'copyright': '(c) A. N. Photographer'}
NEW, OLD = S / 'new-ui.exe', C24 / 'Strehl.exe'
TODAY = pathlib.Path('C:/strehl-scratch/impl/qf-c26/package/c26/Strehl.exe')      # the installed build, for the timings
ENV = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
ENV['LOCALAPPDATA'] = ENV['XDG_STATE_HOME'] = str(S / 'local')
PRIORITY = 0x4000      # below normal; the timings set it to normal (0x20). A desktop inherits it from the client that starts it
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def say(*a):
    line = ' '.join(str(x) for x in a)
    with open(S / 'log/desk.txt', 'a', encoding='utf-8') as f: f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(line, flush=True)
def ctl(exe, session, *args, timeout=120):
    r = subprocess.run([sys.executable, '-I', str(WT / 'scripts/strehl-control.py'), '--exe', str(exe), '--session-file', str(session), '--timeout',
                        str(min(timeout, 300)), *map(str, args)], capture_output=True, text=True, env=ENV, timeout=timeout + 120, creationflags=PRIORITY)
    return r.returncode, r.stdout, r.stderr
def copy_run(base, photo, edits=None, areas=None, relief=None):
    """A fresh copy of a run's pictures and records, never its RAWs; its edits, or others, and a key areas' file."""
    run = pathlib.Path(base) / RUN[photo]; run.mkdir(parents=True)
    for p in (LIB / RUN[photo]).iterdir():
        if p.is_file(): shutil.copyfile(p, run / p.name)
    if edits: (run / 'result.strehl-edits.json').write_text(json.dumps(edits, indent=2), encoding='utf-8')
    if areas: (run / 'result.strehl-key-areas.json').write_text(json.dumps(areas, indent=2), encoding='utf-8')
    if relief is not None: (run / 'result.strehl-relief.json').write_text(json.dumps(dict(format=1, relief=relief)))
    return run
def catalog(d, copies, exports, ticked=()):
    d = pathlib.Path(d); d.mkdir(parents=True)
    names = [n for n in RUN.values() if (pathlib.Path(copies) / n).exists()]
    r = subprocess.run([sys.executable, '-I', str(MINCAT), str(SETTINGS / 'projects.json'), str(copies), str(d / 'c.projects.json'), *names], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr)
    p = json.loads((SETTINGS / 'export-presets.json').read_text(encoding='utf-8'))
    p['destinations'] = {k: str(exports) for k in p.get('destinations', {})}; p['names'] = {}
    for q in p['presets']: q['enabled'] = q['name'] in ticked
    (d / 'export-presets.json').write_text(json.dumps(p, indent=2), encoding='utf-8')
    (d / 'studio.json').write_text(json.dumps(WORDS), encoding='utf-8')
    (d / 'capture.json').write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8', 'receiver_config': str(d / 'receiver.json')}), encoding='utf-8')
    return d / 'c.projects.json'
def stack_of(cat, photo):
    d = json.loads(pathlib.Path(cat).read_text(encoding='utf-8'))
    return next(n['id'] for n in d['nodes'] if any(RUN[photo] in str(r) for r in n.get('revisions') or []))
class Desk:
    def __init__(self, tag, exe, copies, exports, ticked=()):
        self.exe, self.dir = exe, G / 'state' / ('%s-%d' % (tag, int(time.time()))); self.dir.mkdir(parents=True)
        self.session, self.copies, self.exports = self.dir / 'ready.json', copies, exports
        pathlib.Path(exports).mkdir(parents=True, exist_ok=True); (S / 'local').mkdir(exist_ok=True)
        self.catalog = catalog(self.dir / 'cat', copies, exports, ticked)
    def __enter__(self):
        rc, o, e = ctl(self.exe, self.session, 'launch', '--grant', self.copies, '--grant', self.exports, '--output-dir', self.dir / 'out',
                       '--catalog', self.catalog, '--capture-settings', self.dir / 'cat' / 'capture.json', timeout=180)
        if rc: raise RuntimeError('launch %d %s %s' % (rc, o[-400:], e[-400:]))
        self.pid = json.loads(self.session.read_text(encoding='utf-8'))['pid']; say('launched', pathlib.Path(self.exe).name, 'pid', self.pid)
        return self
    def __exit__(self, *_):
        rc, o, e = ctl(self.exe, self.session, 'shutdown', timeout=60)
        import psutil
        for _ in range(60):
            if not psutil.pid_exists(self.pid): break
            time.sleep(1)
        else:
            psutil.Process(self.pid).kill(); say('stopped by its pid', self.pid)      # only the scratch desktop this script started
        say('shutdown exit', rc)
    def snap(self):
        rc, o, e = ctl(self.exe, self.session, 'snapshot')
        if rc: raise RuntimeError('snapshot %d %s %s' % (rc, o[-300:], e[-300:]))
        d = json.loads(o)['data']; return d['revision'], d['result']
    def call(self, command, ok=True):
        for _ in range(8):
            rev, _s = self.snap(); req = self.dir / 'request.json'
            req.write_text(json.dumps({'expected_revision': rev, 'command': command}), encoding='utf-8')
            rc, o, e = ctl(self.exe, self.session, 'call', '--request', req)
            if not (rc and 'revision' in (o + e)): break
        say('call', json.dumps(command)[:110], 'exit', rc, (o + e).strip()[-400:] if rc else '')
        if ok and rc: raise RuntimeError('call failed')
        return rc, o
    def wait(self, want, limit=300, label=''):
        t = time.time()
        while time.time() - t < limit:
            _, s = self.snap()
            if want(s): return s
            time.sleep(1.5)
        raise RuntimeError('timed out: ' + label)
    def open(self, photo):
        i = stack_of(self.catalog, photo); self.call({'operation': 'select_stack', 'id': i})
        return self.wait(lambda s: s.get('photo_ready') and s.get('active_stack') == i, label='open ' + photo)
