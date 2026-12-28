"""Relief on the subject, and rule 56: old photograph in the new program, new photograph in main's."""
from kit import *
OUT = R / 'tmp' / f'relief-{time.time_ns()}'; OUT.mkdir()
def heal(x, y): return {'center': [x, y], 'radius': [.012, .018], 'source_offset': [.05, .02], 'enabled': True}
def state(): s = OUT / f'st-{time.time_ns()}'; s.mkdir(); return s
def files(run): return {p.name: (p.read_text('utf-8') if 'relief' in p.name else sha(p)) for p in sorted(run.glob('result.strehl*')) if p.is_file()}
def session(exe, run, on, acts=(), name=None):
    out = {}
    with Desk(exe, run, state(), on) as d:
        s = d.snap(); out['opened'] = {'relief': s['relief'], 'held': s['relief_held'], 'error': s.get('error'), 'heals': len(s['development'].get('heals', []))}
        for op, f in acts: g = d.do(op, **f); out.setdefault('acts', []).append((op, g.get('error') or 'ok'))
        time.sleep(2.5)
        if on: out['history'] = {k: v for k, v in d.snap()['history'].items() if k in ('why_not', 'note', 'noticed') and v}
        if name: out['png'] = d.export(name, 'png'); out['png'] = out['png'] if isinstance(out['png'], str) else sha(out['png'])
    return out
# an old photograph, made by main's desktop with the setting off: Relief, a region, two covers
old = made(OUT / 'old'); 
with Desk(MAIN, old, state()) as d:
    d.do('set_relief', strength=.8); d.do('set_adjustments', adjustments={'exposure': .3})
    rec = d.snap()['development'] | {'heals': [heal(.4, .45)]}; say('make', d.do('set_develop', recipe=rec).get('error') or 'ok'); time.sleep(2)
say('old: its files', files(old))
def copy(src, n): t = OUT / n; shutil.copytree(src, t); return t
say('A. the old photograph'); refs = {}
for n, exe, on in (('main, off', MAIN, False), ('head, off', HEAD, False), ('head, on', HEAD, True)):
    t = copy(old, 'A-' + n.replace(', ', '-')); before = files(t); r = session(exe, t, on, name='x'); refs[n] = r['png']; say(f'  {n}', r); say('    files as they were', files(t) == before or {k: v for k, v in files(t).items() if before.get(k) != v})
say('  the same picture in all three', len(set(refs.values())) == 1)
# the CLI on the same settings
def cli(exe, run, n):
    o = OUT / f'{n}.png'; r = subprocess.run([str(exe / 'strehl.exe'), 'develop', '--help'], capture_output=True, text=True, env=env(state(), False)); return r.stdout
say('B. the person sets Relief anew with the history on')
new = copy(old, 'new'); say('  head, on', session(HEAD, new, True, [('set_relief', {'strength': .6})], 'bare')); say('  files', files(new))
say('  last lines', [{k: v for k, v in json.loads(l).items() if k in ('n', 'do', 'needs', 'changes')} for l in (new / 'result.strehl-history.jsonl').read_text('utf-8').splitlines()[-2:]])
r = model(HEAD, new / 'result.strehl-edits.json', state(), 'report'); say('  the report says', [l for l in r.get('text', json.dumps(r)).split('\n') if 'relief' in l.lower()][:4] if isinstance(r, dict) else r)
say('C. that photograph in main\'s program'); 
for n, exe, on, acts in (('main off, only opened', MAIN, False, []), ('main off, a slider', MAIN, False, [('set_adjustments', {'adjustments': {'contrast': 4.}})]), ('main off, Relief set to .5', MAIN, False, [('set_relief', {'strength': .5})]),
                         ('main off, Relief off and .5', MAIN, False, [('set_relief', {'strength': 0.}), ('set_relief', {'strength': .5})]), ('main off, Relief off', MAIN, False, [('set_relief', {'strength': 0.})]), ('main ON', MAIN, True, []), ('head off, only opened', HEAD, False, []), ('head off, Relief .5', HEAD, False, [('set_relief', {'strength': .5})])):
    t = copy(new, 'C-' + re.sub(r'\W+', '-', n)); r = session(exe, t, on, acts, 'x'); say(f'  {n}', r); say('    Relief file', (t / 'result.strehl-relief.json').read_text('utf-8').replace('\n', '') if (t / 'result.strehl-relief.json').exists() else [p for p in files(t) if 'elief' in p])
    if 'main off' in n and acts: r = session(HEAD, t, True, [], 'y'); say('    then opened by the head, on', r)
