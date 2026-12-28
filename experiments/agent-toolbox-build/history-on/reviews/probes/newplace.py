"""A hold, then a real render of a small made stack to a new place, asked in the desktop. newplace.py [spoil]
The engine is the strehl.exe that lies beside the desktop; the frames are made ones (the ladder aligns them)."""
from kit import *
import stackmade
OUT = R / 'tmp' / f'newplace-{time.time_ns()}'; ST = OUT / 'state'; LIB = ST / 'library'; stackmade.stack(OUT / 'frames', 10)
A = OUT / 'first'; A.mkdir()
E1 = env(ST, False) | {'STREHL_ALIGN_TILES': 'ladder', 'STREHL_DECODE_THREADS': '4'}
r = subprocess.run([str(HEAD / 'strehl.exe'), 'stack', '--srgb', '--auto-exposure', '--linear-master', str(A / 'master.tiff'), '-o', str(A / 'result.tiff'), str(OUT / 'frames')], env=E1, capture_output=True, text=True, encoding='utf-8')
(A / 'render.log').write_text(r.stdout + r.stderr, 'utf-8'); say('first render, by the engine', (r.returncode, sorted(p.name for p in A.iterdir())))
class D(Desk):
    def __init__(self, on=True):
        super().__init__(HEAD, A, ST, on); LIB.mkdir(exist_ok=True)
        self.ctl('launch', '--source', OUT / 'frames', '--catalog', ST / 'both.json', '--capture-settings', ST / 'capture.json', '--output-dir', LIB); self.pid = json.loads(self.pointer.read_text('utf-8'))['pid']
        time.sleep(6); say('a first try, to have it in the catalogue', self.do('start_stack').get('error') or 'ok'); end = time.time() + 60
        while time.time() < end and not self.snap().get('error'): time.sleep(1)
        self.__exit__(); self.pointer = ST / f'session-{time.time_ns()}.json'
        b = json.loads((ST / 'both.json').read_text('utf-8').replace('"infocus_alignment": true', '"infocus_alignment": false').replace('"infocus_alignment":true', '"infocus_alignment":false'))
        lib = json.dumps(b['runs'][0]['directory'])[1:-1]; b = json.loads(json.dumps(b).replace(lib, json.dumps(str(A))[1:-1]))
        b['runs'][0] |= {'directory': str(A), 'output': str(A / 'result.tiff'), 'log': str(A / 'render.log'), 'status': 'Saved'}; (ST / 'projects.json').write_text(json.dumps(b)); (ST / 'both.json').unlink()
def photos(): return {p.parent for p in LIB.rglob('result.tiff')}
def render(d, meanwhile=None):
    was = photos(); g = d.do('queue_stack', id=2) if 'queue' in sys.argv else d.do('start_stack')
    if g.get('error'): say('  start_stack', g['error']); return None
    if meanwhile: time.sleep(1.5); meanwhile()
    end = time.time() + 240
    while time.time() < end:
        s = d.snap(); new = photos() - was
        if new and not s.get('stack_running') and s.get('photo_ready'): time.sleep(2.5); return new.pop()
        if s.get('error'): say('  error', str(s['error'])[:300]); return None
        time.sleep(1)
    say('  no render came', {k: str(v)[:80] for k, v in d.snap().items()}); return None
def ed(p): return p / 'result.strehl-edits.json'
def his(p): return p / 'result.strehl-history.jsonl'
def ask(p, change, **k): g = step(HEAD, ed(p), ST, change, **k); return g.get('refused') or 'went in'
def over(s): s['global']['exposure'] = 1.5
def cover(x, y): return lambda s: s.update(heals=[*s.get('heals', []), {'center': [x, y], 'radius': [.01, .012], 'source_offset': [.04, .02], 'enabled': True}])
def look(p, name):
    r = model(HEAD, ed(p), ST, 'report'); s = model(HEAD, ed(p), ST, 'settings')
    say(name, {'settings': {k: v for k, v in s['settings']['global'].items() if v}, 'relief': s['settings'].get('relief'), 'heals': len(s['settings'].get('heals', [])), 'last': s['last'], 'noticed': r.get('noticed')})
    say('   lines', [(l['do'], l['by'].get('kind'), l['by'].get('name'), (l.get('name') or l.get('why') or '')[:50]) for l in map(json.loads, his(p).read_text('utf-8').splitlines())] if his(p).exists() else 'no history')
    say('   an agent over the whole picture', ask(p, over)[:160]); say('   an agent in the held place', ask(p, cover(.3, .3))[:160]); say('   an agent elsewhere', ask(p, cover(.7, .6))[:120])
with D() as d:
    a = A
    def back():
        n = json.loads((ST / 'projects.json').read_text('utf-8'))['nodes']; ids = [x['id'] for x in n if x.get('stack')]
        s = d.snap(); say('stack', (ids, str(s['active_stack'])[:200], json.dumps(s['projects'])[:900], s['stack_blocker'], str(s.get('error'))[:300]))
        for op, f in (('select_stack', {'id': (ids or [1])[0]}), ('select_run', {'stack_id': (ids or [1])[0], 'run_index': 0})):
            g = d.do(op, **f); say('  ' + op, g.get('error') or 'ok'); time.sleep(3)
    back()
    say('person: contrast', ask(a, lambda s: s['global'].update(contrast=6.), person=True)); say('agent: tint', ask(a, lambda s: s['global'].update(tint=2.)))
    g = model(HEAD, ed(a), ST, 'hold', True, place={'shape': {'kind': 'ellipse', 'center': [.3, .3], 'radius': [.08, .08]}}); say('hold', g.get('refused') or 'held')
    if 'layer' in sys.argv:
        for f in (a, LIB): (f / 'strehl-keeps.json').write_text('{"format": 2, "settings_number": 3, "said_by": "a person"}', 'utf-8')
        os.environ.update({k: v for k, v in env(ST, True).items() if k not in ('USERPROFILE', 'HOME')} | {'BENCH_HISTORY': str(HEAD / 'strehl-history.exe'), 'BENCH_STORE': str(OUT / 'store'), 'STREHL_EDIT_HISTORY': 'on'}); (OUT / 'store').mkdir()
        sys.path.insert(0, str(WT / 'scripts')); from bench import history as bh
        class P(bh.Kept): settings_file, folder, author, size, turn, name = ed(a), a, 'agent r', (1200, 800), 0, 'one'
        g = bh.layer(P(), np.full((80, 80, 3), .8, 'f4'), at=(800, 500), after='curve', marks=['drawn'], name='a patch'); say('layer', g)
    time.sleep(2.5); old = {p.name: sha(p) for p in a.iterdir() if p.is_file()}
    if 'spoil' in sys.argv:
        t = his(a).read_text('utf-8').splitlines(); n = next(i for i, l in enumerate(t) if '"do":"hold"' in l); t[n] = t[n][:40]
        for f in (his(a), a / 'result.strehl-history.spare.jsonl'): f.write_text('\n'.join(t) + '\n', 'utf-8', newline='\n')
        time.sleep(2); old = {p.name: sha(p) for p in a.iterdir() if p.is_file()}; say('spoilt line', n)
        b = render(d)
    else:
        b = render(d, lambda: say('while it runs, a person', ask(a, lambda s: s['global'].update(whites=4.), person=True)))
    say('second render', b and b.name); s = d.snap(); say('window notes', json.dumps({k: v for k, v in s['history'].items() if k != 'steps'})[:700])
    changed = [n for n, h in old.items() if (a / n).is_file() and sha(a / n) != h]; say('files of the old place that changed', changed)
    look(b, 'new place')
    say('the lines of the old place stand in the new one', his(b).read_bytes().startswith(his(a).read_bytes()[:his(a).read_bytes().index(b'"n":3')]) if his(b).exists() and 'spoil' not in sys.argv else '-')
    'spoil' in sys.argv or look(a, 'old place')
    if 'layer' in sys.argv:
        q = model(HEAD, ed(b), ST, 'report'); say('   layers in the settings file', [l.get('name') for l in json.loads(ed(b).read_text('utf-8')).get('layers', [])]); say('   steps', [(l['n'], l['do'], l.get('is'), l['says'][:90]) for l in q['lines']][-6:])
        say('   kept pixels there', sorted(p.name[:12] for p in (b / 'result.strehl-history').iterdir()) if (b / 'result.strehl-history').is_dir() else 'none'); f = d.export('new-with', 'png'); say('   export of the new place', f if isinstance(f, str) else sha(f))
        n = next(l['n'] for l in q['lines'] if l.get('kind') == 'layer' or '"a patch"' in json.dumps(l)); g = model(HEAD, ed(b), ST, 'switch', True, step=n, on=True); say('   the person switches the layer on', str(g.get('refused') or g.get('done'))[:200])
    say('   the new place, window contrast', s['development']['global']['contrast']); say('render.log', [l for l in (b / 'render.log').read_text('utf-8', 'replace').splitlines() if 'history' in l.lower()])
