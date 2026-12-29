"""Round five, point 7: Rust and another language at one lock. Counts, waits, refusals; no clock times.
  fair5.py test <head|old> <runs> <at once>     the one test, test_both_at_once, so many times
  fair5.py person <head|old> <writers> <secs>   scripts that write in a loop with Windows' own waiting lock, and a person by the tool, then by the desktop"""
import os; os.environ.setdefault('GUARD_GB', '2.5')
from kit import *
import importlib.util, statistics as st_
from concurrent.futures import ThreadPoolExecutor
what, who, n, m = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); EXE = {'head': HEAD, 'old': MAIN}[who]; TEST = WT / 'scripts/test-history-file.py'
SITE = {'PYTHONPATH': str(R / 'round5/site'), 'GUARD_ALL_GB': '2.5', 'PYTHONDONTWRITEBYTECODE': '1'}
def stat(x): return f'{len(x)} times; in the middle {st_.median(x):.2f} s, the longest {max(x):.1f} s' if x else 'none'
if what == 'test':
    def one(_):
        t = time.time(); p = subprocess.run([sys.executable, str(TEST), 'TwoWriters.test_both_at_once'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=os.environ | SITE | {'BENCH_HISTORY': str(EXE / 'strehl-history.exe')}); return p.returncode, time.time() - t, p.stdout + p.stderr
    with ThreadPoolExecutor(m) as P: r = list(P.map(one, range(n)))
    bad = [x for x in r if x[0]]; say(f'test_both_at_once, {who}, {n} runs, {m} at once: failed', len(bad)); say('  a run took', stat([x[1] for x in r]))
    for x in bad[:3]: say('   ', ' | '.join(l.strip() for l in x[2].splitlines() if l.strip())[-420:])
    sys.exit()
spec = importlib.util.spec_from_file_location('second', TEST); second = importlib.util.module_from_spec(spec); spec.loader.exec_module(second)
OUT = R / 'tmp' / f'fair-{time.time_ns()}'; OUT.mkdir(parents=True)
LOOP = "import importlib.util,sys,pathlib,time\ns=importlib.util.spec_from_file_location('second',sys.argv[1]);t=importlib.util.module_from_spec(s);s.loader.exec_module(t)\nend=time.time()+float(sys.argv[4]);n=0\nwhile time.time()<end:\n n+=1;t.slide(pathlib.Path(sys.argv[2]),sys.argv[3],(n%180)/2)\nprint(n)"
def writers(h, secs): return [subprocess.Popen([sys.executable, '-c', LOOP, str(TEST), str(h), s, str(secs)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=os.environ | SITE) for s in ('shadows', 'whites', 'blacks', 'vibrance')[:n]]
def end(W, h, e, mine, state):
    o = [w.communicate() for w in W]; by = [int(a) if a.strip().isdigit() else b[-200:] for a, b in o]; L = [json.loads(l) for l in h.read_text('utf-8').splitlines()]; r = model(EXE, e, state, 'report')
    say('  the scripts wrote', by); say('  lines', f'{len(L)}, numbers in a row {[l["n"] for l in L] == list(range(len(L)))}, of the person\'s accepted steps all there {mine <= len(L) - 1 - sum(x for x in by if isinstance(x, int))}, noticed {r.get("noticed")}, read only {r.get("read_only")}')
def loop(do, until):
    took, no = [], []
    while time.time() < until:
        t = time.time(); why = do(len(took) + len(no)); d = time.time() - t
        (no if why else took).append((d, why) if why else d); time.sleep(.2)
    return took, no
# by the tool, as the person
run = made(OUT / 'tool', 90, 60); e = run / 'result.strehl-edits.json'; h = run / 'result.strehl-history.jsonl'; s = OUT / 'state'; step(EXE, e, s, lambda q: q['global'].update(exposure=.1), True); W = writers(h, m); time.sleep(2)
def tool(i):
    g = step(EXE, e, s, lambda q: q['global'].update(contrast=(i % 90) + 1.), True); return None if 'done' in g else g.get('refused', str(g))[:200]
a, b = loop(tool, time.time() + m - 3); say(f'{who}: {n} scripts write in a loop for {m} s; a person\'s step by the tool'); say('  accepted', stat(a)); say('  refused', f'{len(b)} {sorted({w for _, w in b})[:2]} after {stat([d for d, _ in b])}'); end(W, h, e, len(a), s)
# by the desktop
k = OUT / 'desk'; run = made(k / 'run', 300, 200); (k / 'state').mkdir(); e = run / 'result.strehl-edits.json'; h = run / 'result.strehl-history.jsonl'
with Desk(EXE, run, k / 'state', on=True) as d:
    d.do('set_adjustments', adjustments={'exposure': .1}); time.sleep(2); W = writers(h, m); time.sleep(2); took, lost = [], []; t0 = time.time(); i = 0
    def lines_():
        for l in h.with_name('result.strehl-history.spare.jsonl').read_text('utf-8', errors='replace').splitlines():
            try: yield json.loads(l)
            except ValueError: pass
    ours = lambda: sum('/relief' in (c['at'] for c in l.get('changes', [])) for l in lines_())
    while time.time() < t0 + m - 5:
        i += 1; had = ours(); t = time.time(); g = d.do('set_relief', strength=(i % 90 + 1) / 100)
        while ours() == had and time.time() - t < 45 and not g.get('error'): time.sleep(.05)
        (took if ours() > had else lost).append(time.time() - t); ours() > had or say('   not there:', json.dumps(g)[:300])
    W2 = [w.wait() for w in W]; z = d.snap(); say(f'{who}: the same, a step at the desktop'); say('  written', stat(took)); say('  not written', stat(lost)); say('  what the window says of it', (z.get('error'), str(z.get('history', {}).get('closed'))[:200], [str(q.get('text', q))[:160] for q in z.get('notices', [])][-3:]))
end(W, h, e, len(took), k / 'state')
