"""Round three, point 3. Is "the history is gone" ever said where nothing was lost? By the program strehl-history, the setting on."""
from kit import *
OUT = R / 'tmp' / f'wolf-{time.time_ns()}'; OUT.mkdir(); ST = OUT / 'state'; (OUT / 'store').mkdir()
os.environ.update({k: v for k, v in env(ST, True).items() if k not in ('USERPROFILE', 'HOME')} | {'BENCH_HISTORY': str(HEAD / 'strehl-history.exe'), 'BENCH_STORE': str(OUT / 'store'), 'STREHL_EDIT_HISTORY': 'on'})
sys.path.insert(0, str(WT / 'scripts'))
from bench import history as bh
def files(e): b = e.name.removesuffix('.strehl-edits.json'); return e.with_name(b + '.strehl-history.jsonl'), e.with_name(b + '.strehl-history.spare.jsonl'), e.with_name(b + '.strehl-history')
def photo(name, layer=True):
    run = made(OUT / name / 'run'); e = run / 'result.strehl-edits.json'
    (run / 'strehl-keeps.json').write_text('{"format": 2, "settings_number": 3, "said_by": "a person"}', 'utf-8')
    step(HEAD, e, ST, lambda s: s['global'].update(exposure=.2), True, name='mine')
    if layer: put(run, name)
    e.exists() or e.write_text(json.dumps({'version': 1, 'global': {}}))
    return run, e
def put(run, name, **k):
    class P(bh.Kept): settings_file, folder, author, size, turn = run / 'result.strehl-edits.json', run, 'agent r', (900, 600), 0
    P.name = name
    return bh.layer(P(), np.full((80, 80, 3), .8, 'f4'), at=(500, 260), after='curve', marks=['drawn'], name='a patch', **k)
def said(e, on=True):
    r = model(HEAD, e, ST, 'report', on=on); return any('is gone' in n for n in r.get('noticed') or []), r.get('noticed') or r.get('refused') or r.get('none')
wrong = 0
def case(name, e, want, on=True):
    global wrong
    got, r = said(e, on); wrong += got != want; say(f'{"ok   " if got == want else "SEE  "} {"lost  " if want else "intact"} {"said  " if got else "silent"} {name}', '' if got == want else str(r)[:260])
run, e = photo('a')
case('a photograph with a layer, as it stands', e, False)
for f in files(e)[:1]: b = f.read_bytes(); f.unlink(); case('only the first away: all of it is in the second', e, False); f.write_bytes(b)
s = files(e)[1]; b = s.read_bytes(); s.unlink(); case('only the second away', e, False); s.write_bytes(b); s.write_bytes(b''); case('only the second emptied', e, False); s.write_bytes(b)
f = OUT / 'a2'; shutil.copytree(run, f); case('the whole folder copied', f / 'result.strehl-edits.json', False)
f = OUT / 'renamed'; shutil.copytree(run, f)
for p in list(f.iterdir()):
    if p.name.startswith('result'): p.rename(p.with_name(p.name.replace('result', 'result.v2', 1)))
case('every file renamed together', f / 'result.v2.strehl-edits.json', False)
made(OUT / 'z/run'); (f / 'result.strehl-edits.json').write_text('{"version": 1, "global": {}}'); case('another photograph whose name begins the same (result beside result.v2)', f / 'result.strehl-edits.json', False)
f = OUT / 'saved-as'; f.mkdir()
for n in ('result.tiff', 'result.strehl-edits.json'): shutil.copy(run / n, f)
case('only the picture and its settings copied', f / 'result.strehl-edits.json', False)
# the beginning is refused after its pixels were kept
run, e = photo('never', False); [p.unlink() for p in files(e)[:2]]
try: put(run, 'never', strength=9.)
except Exception as why: say('  a refused layer', str(why)[:140])
say('  what it left', [(p.name, p.is_file() and p.stat().st_size) for p in run.iterdir() if 'history' in p.name]); case('a first layer that was refused', e, False)
# the setting off: no second copy is kept; then on
run, e = photo('offon', False); [p.unlink() for p in files(e)[:2]]; step(HEAD, e, ST, lambda s: s['global'].update(tint=3.), True, on=False); case('made with the setting off, now on', e, False)
# a person shuts out damage: copies are put aside; then all goes on
run, e = photo('mended'); h, s, k = files(e); t = h.read_bytes().split(b'\n'); t[1] = t[1][:40]
for p in (h, s): p.write_bytes(b'\n'.join(t))
model(HEAD, e, ST, 'shut out', True); case('damage shut out by its person', e, False)
# held by another program for a moment (a backup): both files cannot be read, but they are there
import ctypes; from ctypes import wintypes as w
C = ctypes.windll.kernel32.CreateFileW; C.restype = w.HANDLE; C.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
hs = [C(str(p), 0x80000000, 0, None, 3, 0, None) for p in files(e)[:2]]; case('both files held by another program', e, False); [ctypes.windll.kernel32.CloseHandle(w.HANDLE(x)) for x in hs]
# many look while others begin
stop, cries, looks = [0], [], [0]; run, e = photo('race', False); run2, _ = photo('race-pixels'); shutil.copytree(files(run2 / e.name)[2], files(e)[2])
def look():
    while not stop[0]:
        g, r = said(e); looks[0] += 1
        if g: cries.append(r)
T = [threading.Thread(target=look) for _ in range(4)]; [p.unlink(missing_ok=True) for p in files(e)[:2]]; files(e)[0].write_bytes(b''); [t.start() for t in T]
for i in range(40):
    q = [threading.Thread(target=lambda j=j: (step(HEAD, e, ST, lambda s: s['global'].update(tint=float(j)), True) if i % 2 else model(HEAD, e, ST, 'step', settings={'version': 1, 'global': {}}, by={'kind': 'agent', 'name': 'x'}, seen=7, seen_check='0123456789abcdef', **{'from': 7, 'from_check': '0123456789abcdef'}))) for j in (1, 2)]; [t.start() for t in q]; [t.join() for t in q]
    if i % 2: files(e)[1].unlink(missing_ok=True); files(e)[0].write_bytes(b'')
stop[0] = 1; [t.join() for t in T]; wrong += bool(cries); say(f'{"SEE  " if cries else "ok   "} forty beginnings, half of them refused, and {looks[0]} looks', f'{len(cries)} cries')
# and where it was lost
run, e = photo('lost'); q = model(HEAD, e, ST, 'settings'); OLD = {'seen': q['last'], 'seen_check': q['check'], 'from': q['last'], 'from_check': q['check']}; [p.unlink() for p in files(e)[:2]]; s = json.loads(e.read_text('utf-8')); s.pop('layers', 0); s['version'] = 1; e.write_text(json.dumps(s)); case('both away', e, True); case('the same, the setting off', e, False, on=False)
g = model(HEAD, e, ST, 'step', settings=json.loads(e.read_text('utf-8')) | {'layers': []}, by={'kind': 'agent', 'name': 'x'}, **OLD); say('  an agent goes on from the line that it saw last', str(g)[:120]); say('  what the refused step left', [(p.name, p.is_file() and p.stat().st_size) for p in run.iterdir() if 'history' in p.name]); case('both away, and then an agent asked with the line that it saw last', e, True)
run, e = photo('lost2'); [p.unlink() for p in files(e)[:2]]; step(HEAD, e, ST, lambda s: s['global'].update(tint=3.), name='good'); case('both away, then an agent\'s step went in', e, True)
step(HEAD, e, ST, lambda s: s['global'].update(tint=4.), True); case('and then a person\'s', e, True)
say('\nto see', wrong)
