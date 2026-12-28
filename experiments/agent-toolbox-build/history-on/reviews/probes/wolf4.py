"""Round four, F9. wolf4.py [main]: both files gone, and then what may come first. Is the loss still said, by the report and by the next opening? And intact ones: never."""
src = open(r'G:\strehl-work\tb-review-history-on\probes\wolf3.py', encoding='utf-8').read(); import sys; exec(src.split("run, e = photo('a')")[0].split('"""', 2)[2])
if 'main' in sys.argv: HEAD = MAIN; os.environ['BENCH_HISTORY'] = str(HEAD / 'strehl-history.exe')
X = {'by': {'kind': 'agent', 'name': 'x'}}
def lost(name):
    run, e = photo(name); q = model(HEAD, e, ST, 'settings'); [p.unlink() for p in files(e)[:2]]; s = json.loads(e.read_text('utf-8')); s.pop('layers', 0); s['version'] = 1; e.write_text(json.dumps(s))
    return run, e, {'seen': q['last'], 'seen_check': q['check'], 'from': q['last'], 'from_check': q['check']}, s
def left(run): return [(p.name[6:], p.is_file() and p.stat().st_size) for p in run.iterdir() if 'history' in p.name]
def t(name, e, want=True, extra=''): case(name, e, want); say('        ', extra) if extra else None
for name, call, more in (('an undo of an agent, refused', 'undo', {'number': 3}), ('a hold of an agent, refused', 'hold', {'name': 'h', 'place': {'shape': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.1, .1]}}}), ('a call that nobody knows', 'nonsense', {}), ('only looks: settings, report, begin', 'begin', {})):
    run, e, OLD, s = lost(call); g = model(HEAD, e, ST, call, **X, **OLD, **more); model(HEAD, e, ST, 'settings'); t(name, e, True, f'{str(g)[:150]} | {left(run)}')
run, e, OLD, s = lost('layer4')
try: put(run, 'layer4', strength=9.); g = 'went'
except Exception as w: g = str(w)
t('a layer that is refused', e, True, f'{g[:150]} | {left(run)}')
run, e, OLD, s = lost('many'); go = lambda i: model(HEAD, e, ST, 'step', settings=s | {'layers': []}, by={'kind': 'agent', 'name': f'a{i}'}, **OLD); Q = []
T = [threading.Thread(target=lambda i=i: Q.append(go(i))) for i in range(12)]; [x.start() for x in T]; [x.join() for x in T]; t('twelve agents at once with the line that they saw last, all refused', e, True, f'{sum("refused" in q for q in Q)} refused | {left(run)}')
g = step(HEAD, e, ST, lambda s: s['global'].update(tint=3.), name='good'); g = step(HEAD, e, ST, lambda s: s['global'].update(tint=4.), True); t('and then an agent and the person went on', e, True, str(g)[:100])
run, e, OLD, s = lost('person'); g = model(HEAD, e, ST, 'step', True, settings=s | {'layers': []}, **OLD); t('the person\'s own first step with an old line', e, True, f'{str(g)[:140]} | {left(run)}')
run, e, OLD, s = lost('empty'); [p.write_bytes(b'') for p in files(e)[:2]]; g = go(0); t('both emptied, then a refused step', e, True, f'{left(run)}')
run, e, OLD, s = lost('broken'); files(e)[0].write_bytes(b''); files(e)[1].write_bytes(b''); shutil.rmtree(files(e)[2]); t('a beginning broken off, and no kept pixels at all', e, True, f'{left(run)}')
run, e, OLD, s = lost('offon'); g = step(HEAD, e, ST, lambda s: s['global'].update(tint=3.), True, on=False); t('begun after the loss with the setting off, now on (the README: stays silent)', e, True, f'{left(run)}')
run, e = photo('fresh', False); [p.unlink(missing_ok=True) for p in files(e)[:2]]; OLD = {'seen': 7, 'seen_check': '0123456789abcdef', 'from': 7, 'from_check': '0123456789abcdef'}; s = {'version': 1, 'global': {}}; g = go(0); t('never had one, and a refused first step', e, False, f'{str(g)[:100]} | {left(run)}'); step(HEAD, e, ST, lambda s: s['global'].update(tint=3.), True); t('and then the person\'s', e, False)
say('\nto see', wrong)
