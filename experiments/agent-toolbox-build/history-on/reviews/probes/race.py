"""First steps at once: some are refused (they carry a wrong 'seen'), others are right. Is a right one lost, or the file torn?"""
from kit import *
OUT = R / 'tmp' / f'race-{time.time_ns()}'; OUT.mkdir(); ST = OUT / 'st'; env(ST, True)
EXE = HEAD if sys.argv[1:] != ['main'] else MAIN; bad = 0; tally = {}
for turn in range(25):
    d = OUT / str(turn); d.mkdir(); tifffile.imwrite(d / 'p.tiff', np.full((40, 60, 3), 9000, 'u2'), photometric='rgb'); e = d / 'p.strehl-edits.json'; said = []
    base = model(EXE, OUT / 'none.strehl-edits.json', ST, 'settings').get('settings') or {}
    def wrong(k): s = json.loads(json.dumps(base)); s.setdefault('global', {})['tint'] = 1.; said.append(('wrong', model(EXE, e, ST, 'step', settings=s, by={'kind': 'agent', 'name': f'w{k}'}, seen=0, seen_check='x', **{'from': 0, 'from_check': 'x'}).get('refused')))
    def right(k):
        for _ in range(8):
            g = step(EXE, e, ST, lambda s: s['global'].update({('contrast', 'whites', 'shadows')[k]: 5.}), by=f'r{k}')
            said.append(('right', g.get('refused')));
            if 'refused' not in g: return
    T = [threading.Thread(target=f, args=(k,)) for k in range(3) for f in (wrong, right)]; [t.start() for t in T]; [t.join() for t in T]
    r = model(EXE, e, ST, 'settings'); g = r['settings']['global']; ok = all(g[k] == 5. for k in ('contrast', 'whites', 'shadows')) and not r.get('read_only') and not r.get('noticed')
    bad += not ok
    for w, why in said: tally[(w, (why or 'in')[:110])] = tally.get((w, (why or 'in')[:110]), 0) + 1
    if not ok: say(f'turn {turn}', (g['contrast'], g['whites'], g['shadows'], r.get('read_only'), r.get('noticed')))
say('turns where a right step is missing or the file is not whole', f'{bad} of 25'); [say('  ', f'{v} x {k}') for k, v in tally.items()]
