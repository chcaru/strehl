"""Does the window lose a step under several writers at once? Two writers count up `contrast` through the window (each sends every slider, of the look whose
number it gives), two agents of the bench count up `tint` and `whites` through strehl-history, a person's program counts up `shadows`. At the end each slider has
to be the count of the commands that were accepted. race2.py [n] : n tries of each. race2.py n stale : one window writer lies (old values, new number): it MUST lose."""
from kit import *
N = int((sys.argv[1:] or [12])[0]); STALE = 'stale' in sys.argv; OUT = R / 'tmp' / f'race2-{time.time_ns()}'; OUT.mkdir(); run = made(OUT / 'run', 600, 400); ST = OUT / 'state'; ST.mkdir(); E = run / 'result.strehl-edits.json'
count, said, L = {}, {}, threading.Lock()
def note(w, why):
    with L: said[(w, why[:90])] = said.get((w, why[:90]), 0) + 1; count[w] = count.get(w, 0) + (why == 'in')
with Desk(HEAD, run, ST, on=True) as d:
    say('desktop', d.pid)
    def window(k):
        for i in range(N):
            for _ in range(40):
                try: s = d.snap()
                except RuntimeError as x: note(f'window {k}', 'look: ' + str(x)[-80:]); continue
                g = s['development']['global']; rev = s['revision']
                if STALE and k == 1: time.sleep(1.5); rev = d.snap()['revision']
                p = ST / f'request-{k}.json'; p.write_text(json.dumps({'expected_revision': rev, 'author': f'window agent {k}', 'why': 'to count', 'command': {'operation': 'set_adjustments', 'adjustments': g | {'contrast': g.get('contrast', 0) + 1}}}), 'utf-8')
                r = d.ctl('call', '--request', p, ok=False).get('error') or 'in'; note(f'window {k}', r)
                if r == 'in': break
    def program(name, person):
        for i in range(N):
            for _ in range(40):
                r = step(HEAD, E, ST, lambda s: s['global'].update({name: s['global'].get(name, 0) + 1}), person=person, by=name).get('refused') or 'in'; note(name, r)
                if r == 'in': break
            time.sleep(.3)
    T = [threading.Thread(target=window, args=(k,)) for k in (1, 2)] + [threading.Thread(target=program, args=a) for a in (('tint', False), ('whites', False), ('shadows', True))]
    [t.start() for t in T]; [t.join() for t in T]; time.sleep(4)
    s = d.snap(); g = s['development']['global']; m = model(HEAD, E, ST, 'settings')
f = json.loads(E.read_text('utf-8'))['global']; want = {'contrast': count.get('window 1', 0) + count.get('window 2', 0)} | {k: count.get(k, 0) for k in ('tint', 'whites', 'shadows')}
for name, x in (('the window', g), ('the history', m['settings']['global']), ('the settings file', f)): say(name, {k: (x.get(k), want[k]) for k in want}); say('   nothing lost', all(abs(x.get(k, 0) - want[k]) < 1e-3 for k in want))
[say('  ', f'{v} x {k}') for k, v in sorted(said.items())]; say('noticed', m.get('noticed')); say('both files alike', (run / 'result.strehl-history.jsonl').read_bytes() == (run / 'result.strehl-history.spare.jsonl').read_bytes())
