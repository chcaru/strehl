"""Round five, rule 56: files that an older desktop wrote, read, changed and saved by the head's, and read by the older one again. Copies in scratch; no installed program. And a history begun by the one and gone on with by the other."""
from kit import *
OUT = R / 'tmp' / f'rt-{time.time_ns()}'; OUT.mkdir(parents=True)
T = OUT / 'old'; T.mkdir(); [shutil.copy(R / f'bin/main-c36fa4aae/{n}-main-c36fa4aae.exe', T / f'{n}.exe') for n in ('strehl-ui', 'strehl-history', 'strehl')]
WHO = {'11ded62ee (before round two)': R / 'bin/main', 'c36fa4aae': T, 'main now': MAIN}; SH = {'id': 'shell', 'label': 's', 'kind': 'other', 'region': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.2, .2]}}
bad = 0
def ok(what, v, more=''):
    global bad; bad += not v; say(f'{"ok   " if v else "SEE  "} {what}', more if not v else '')
for who, old in WHO.items():
    if not (old / 'strehl-ui.exe').exists(): say('no desktop kept of', who); continue
    k = OUT / who.replace(' ', '-'); run = made(k / 'run', 600, 400); st = k / 'state'; st.mkdir(); D = lambda x: Desk(x, run, st)
    with D(old) as d:
        for op, f in (('set_adjustments', {'adjustments': {'exposure': .4, 'contrast': 9.}}), ('annotate', {'annotation': SH}), ('set_relief', {'strength': .8}), ('set_key_area', {'region_id': 'shell', 'choice': 'keep'}), ('save_edit_version', {'name': 'v'})): d.do(op, **f)
        time.sleep(3); a = d.snap()['development']
    F = lambda: {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in run.glob('result.strehl*')}; fa = F()
    with D(HEAD) as d: b = d.snap(); time.sleep(2)
    ok(f'{who}: the head opens it as it was', b['development'] == a and not b.get('error', '') or b['development'] == a, str(b.get('error'))); ok('  opening alone writes nothing', F() == fa, (fa, F()))
    with D(HEAD) as d: d.do('set_adjustments', adjustments={'tint': 5.}); time.sleep(3); c = d.snap()['development']
    with D(old) as d: e = d.snap(); g = d.do('set_adjustments', adjustments={'tint': 6.}); time.sleep(3)
    ok('  the older one reads what the head saved', e['development'] == c); ok('  and goes on', not g.get('error'), g); with_new = D(HEAD)
    with with_new as d: ok('  and the head again', d.snap()['development']['global']['tint'] == 6.)
    ok('  no history file with the setting off', not list(run.glob('*history*')))
    j = made(k / 'h', 90, 60) / 'result.strehl-edits.json'; s = k / 'hs'
    for i, exe in enumerate((old, HEAD, old, HEAD)):
        g = step(exe, j, s, lambda q: q['global'].update(tint=float(i + 1)), i != 1, name=f'{i}'); ok(f'  history: step {i} by {"the older" if exe is old else "the head"}', 'done' in g, str(g)[:200])
        if i == 1: g = model(HEAD, j, s, 'hold', True, name='mine', place={'shape': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.1, .1]}}); ok('  a hold by the head', 'refused' not in g, g)
    g = step(old, j, s, lambda q: q['global'].update(tint=9.), name='an agent'); ok('  the older one keeps the hold of the head', 'refused' in g, str(g)[:200]); r = [model(x, j, s, 'report') for x in (old, HEAD)]; ok('  both read it whole', all(q.get('read_only') is None and not q.get('noticed') for q in r), [(q.get('read_only'), q.get('noticed')) for q in r])
say('\nto see', bad)
