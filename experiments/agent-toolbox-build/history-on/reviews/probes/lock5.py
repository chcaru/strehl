"""Round five, the row at the file, by programs. lock5.py: who asks first, who is killed in the row, who holds and dies, who holds and stands still, the desktop beside the tool."""
from kit import *
import ctypes, random; from ctypes import wintypes as w
K = ctypes.WinDLL('kernel32', use_last_error=True); K.CreateFileW.restype = w.HANDLE; K.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
class OV(ctypes.Structure): _fields_ = [('a', ctypes.c_void_p), ('b', ctypes.c_void_p), ('o', w.DWORD), ('oh', w.DWORD), ('e', w.HANDLE)]
K.LockFileEx.argtypes = [w.HANDLE, w.DWORD, w.DWORD, w.DWORD, w.DWORD, ctypes.POINTER(OV)]; K.CloseHandle.argtypes = [w.HANDLE]
def hold(p):
    h = K.CreateFileW(str(p), 0xC0000000, 7, None, 3, 0, None); assert K.LockFileEx(h, 2, 0, 0xFFFFFFFF, 0xFFFFFFFF, ctypes.byref(OV())), ctypes.get_last_error(); return h
PIDS = open(R / 'round5/hands.pids', 'a')
OUT = R / 'tmp' / f'lock-{time.time_ns()}'; OUT.mkdir(parents=True); ST = OUT / 'state'; env(ST, True); S = ['contrast', 'shadows', 'whites', 'tint', 'vibrance', 'blacks', 'highlights', 'temperature']
def photo(n):
    run = made(OUT / n, 90, 60); e = run / 'result.strehl-edits.json'; step(HEAD, e, ST, lambda s: s['global'].update(exposure=.1), True); return run, e, run / 'result.strehl-history.jsonl'
def ask(exe, e, i, v, person=False):
    q = {'call': 'step', 'edits': str(e), 'settings': SET | {'global': SET['global'] | {S[i % 8]: v}}, 'seen': LAST['last'], 'seen_check': LAST['check'], 'from': LAST['last'], 'from_check': LAST['check']} | ({} if person else {'by': {'kind': 'agent', 'name': f'hand {i}'}})
    p = subprocess.Popen([str(exe / 'strehl-history.exe'), *(['--person'] if person else [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env(ST, True)); PIDS.write(f'{p.pid} hand {i}\n'); PIDS.flush(); p.stdin.write(json.dumps(q).encode()); p.stdin.close(); return p
def now(e): global SET, LAST; LAST = model(HEAD, e, ST, 'begin'); SET = LAST['settings']
def answer(p):
    t = p.stdout.read().decode('utf-8', 'replace'); p.wait()
    try: return json.loads(t)
    except ValueError: return {'dead': t[:200]}
def names(h): return [json.loads(l)['by']['name'] for l in h.read_text('utf-8').splitlines()[2:]]
def both(h): return h.read_bytes() == h.with_name('result.strehl-history.spare.jsonl').read_bytes()
say('== eight programs ask 250 ms apart while somebody has the file; ten times')
bad = 0
for r in range(10):
    run, e, h = photo(f'row{r}'); now(e); k = hold(h); P = []
    for i in range(8): P.append(ask(HEAD, e, i, float(i + 1))); time.sleep(.25)
    K.CloseHandle(k); A = [answer(p) for p in P]; n = names(h); ok = n == [f'hand {i}' for i in range(8)] and both(h) and not any('refused' in a for a in A); bad += not ok; ok or say('   ', (n, [a.get('refused', '')[:80] for a in A]))
say('not in the order in which they asked', f'{bad} of 10')
say('== every second one of eight is killed in the row'); run, e, h = photo('killed'); now(e); k = hold(h); P = []
for i in range(8): P.append(ask(HEAD, e, i, float(i + 1))); time.sleep(.25)
[P[i].kill() for i in (0, 2, 4, 6)]; t = time.time(); K.CloseHandle(k); A = [answer(p) for p in P]; say('who wrote', names(h)); say('seconds until the last had written', round(time.time() - t, 1)); say('both files alike', both(h))
say('== the one that has the file is killed'); run, e, h = photo('holder'); now(e)
q = subprocess.Popen([sys.executable, '-c', f'import ctypes,sys,time\nsys.argv=["x"]\n' + "exec(open(r'%s', encoding='utf-8').read().split(\"PIDS = \")[0].replace('from kit import *', ''))\nimport pathlib\nk=hold(r'%s')\nprint('has it', flush=True)\ntime.sleep(300)" % (__file__, h)], stdout=subprocess.PIPE); q.stdout.readline(); p = ask(HEAD, e, 1, 5.); time.sleep(1.5); say('waits', p.poll() is None); t = time.time(); q.kill(); a = answer(p); say('written', 'done' in a); say('seconds after the end by force', round(time.time() - t, 2))
say('== one in the row stands still (suspended), then the file is free'); nt = ctypes.WinDLL('ntdll'); run, e, h = photo('still'); now(e); k = hold(h); a = ask(HEAD, e, 0, 1.); time.sleep(.5); b = ask(HEAD, e, 1, 2.); c = ask(HEAD, e, 2, 3.); time.sleep(.5)
nt.NtSuspendProcess(w.HANDLE(int(a._handle)))
try:
    K.CloseHandle(k); t = time.time(); B, C = answer(b), answer(c); say('those behind it', [x.get('refused', 'written')[:120] for x in (B, C)]); say('after seconds', round(time.time() - t)); d = ask(HEAD, e, 3, 4.); t = time.time(); time.sleep(3)
finally: nt.NtResumeProcess(w.HANDLE(int(a._handle)))
say('it wakes: it wrote', 'done' in answer(a)); say('and the next', ('done' in answer(d), round(time.time() - t, 1))); say('the file', names(h)); say('both alike', both(h))
say('== programs that are killed at any moment, and every accepted step'); run, e, h = photo('chaos'); now(e); rnd = random.Random(5); done, dead, no = [], 0, []; L = threading.Lock()
def writer(i):
    global dead
    for j in range(25):
        p = ask(HEAD, e, i, round(rnd.random() * 90, 2)); kill = rnd.random() < .3
        if kill: time.sleep(rnd.random() * .12); p.kill()
        a = answer(p)
        with L:
            if 'done' in a: done.append(a['done']['lines'][0])
            elif 'dead' in a: dead += 1
            else: no.append(a.get('refused', str(a))[:140])
T = [threading.Thread(target=writer, args=(i,)) for i in range(8)]; [x.start() for x in T]; [x.join() for x in T]
r = model(HEAD, e, ST, 'report'); J = [json.loads(l) for l in h.read_text('utf-8').splitlines() if l.strip()]; N = [l['n'] for l in J]
say('200 asked; accepted, killed, refused', (len(done), dead, len(no), sorted(set(no))[:3])); say('accepted ones that are there once', sum(N.count(n) == 1 for n in done)); say('numbers twice', len(done) - len(set(done)) + len(N) - len(set(N))); say('in the file', len(N)); say('read only, noticed', (r.get('read_only'), r.get('noticed')))
step(HEAD, e, ST, lambda s: s['global'].update(exposure=.3), True); say('both alike after one more', both(h))
if 'desk' in sys.argv:
    say('== the desktop beside the tool: 60 steps each, at once'); run = made(OUT / 'desk/run', 300, 200); (OUT / 'desk/state').mkdir(); e = run / 'result.strehl-edits.json'; h = run / 'result.strehl-history.jsonl'; ok, no = [0, 0], []
    with Desk(HEAD, run, OUT / 'desk/state', on=True) as d:
        d.do('set_adjustments', adjustments={'exposure': .1}); time.sleep(1)
        def tool():
            for j in range(60):
                g = step(HEAD, e, ST, lambda s: s['global'].update(tint=float(j + 1)), name=f't{j}', by='tool'); ok[0] += 'done' in g; 'done' in g or no.append(g.get('refused', '')[:120])
        x = threading.Thread(target=tool); x.start()
        for j in range(60): g = d.do('set_relief', strength=(j + 1) / 100); ok[1] += not g.get('error'); g.get('error') and no.append(g['error'][:120])
        x.join(); time.sleep(3); s = d.snap()['development']; say('the desktop shows', (s['global']['tint'], s.get('relief')))
    J = [json.loads(l) for l in h.read_text('utf-8').splitlines()]; say('accepted: tool, desktop', ok); say('in the file by the tool, by the desktop', (sum(l['by']['name'] == 'tool' for l in J), sum(any(c['at'].endswith('relief') for c in l.get('changes', [])) for l in J))); say('numbers in a row', [l['n'] for l in J] == list(range(len(J)))); say('refused', sorted(set(no))[:4]); say('both alike', both(h)); g = model(HEAD, e, ST, 'settings')['settings']; say('the end', (g['global']['tint'], g.get('relief')))
