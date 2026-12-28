"""Layers and what is left of them when a line, or its pixels, are gone. By the programs of the head."""
from kit import *
OUT = R / 'tmp' / f'layers-{time.time_ns()}'; OUT.mkdir(); ST = OUT / 'state'; (OUT / 'store').mkdir()
os.environ.update({k: v for k, v in env(ST, True).items() if k not in ('USERPROFILE', 'HOME')} | {'BENCH_HISTORY': str(HEAD / 'strehl-history.exe'), 'BENCH_STORE': str(OUT / 'store'), 'STREHL_EDIT_HISTORY': 'on'})
sys.path.insert(0, str(WT / 'scripts'))
from bench import history as bh
def photo(name):
    run = made(OUT / name / 'run'); e = run / 'result.strehl-edits.json'; h = run / 'result.strehl-history.jsonl'
    (run / 'strehl-keeps.json').write_text('{"format": 2, "settings_number": 3, "said_by": "a person"}', 'utf-8')
    class P(bh.Kept): settings_file, folder, author, size, turn = e, run, 'agent r', (900, 600), 0
    P.name = name
    S = P(); step(HEAD, e, ST, lambda s: s['global'].update(exposure=.2), True, name='mine')
    g = bh.layer(S, np.full((80, 80, 3), .8, 'f4'), at=(500, 260), after='curve', marks=['drawn'], name='a patch'); return S, run, e, h, g
def look(n, e, h):
    r = model(HEAD, e, ST, 'report'); s = json.loads(e.read_text('utf-8'))
    say(f'\n== {n}'); say('  closed', r.get('refused') or r.get('read_only')); say('  noticed', r.get('noticed')); say('  layers by the lines', [(q['id'], q['name']) for q in model(HEAD, e, ST, 'settings').get('settings', {}).get('layers', [])]); say('  layers in the file', [(q['id'], q['name']) for q in s.get('layers', [])], )
    say('  says', [l for l in json.dumps(r).split('\\n') if 'layer' in l.lower()][:3])
def window(n, run, name):
    st = OUT / f'win-{time.time_ns()}'; st.mkdir()
    with Desk(HEAD, run, st, True) as d:
        s = d.snap(); say(f'  {n}: window, layers', [q['name'] for q in s['development'].get('layers', [])]); say('    history says', {k: v for k, v in s['history'].items() if k in ('note', 'noticed', 'why_not', 'not_used', 'of_the_picture', 'unused') and v})
        f = d.export(name, 'png'); say('    export', f if isinstance(f, str) else sha(f)); 
    return f
lines = lambda h: h.read_bytes().split(b'\n')[:-1]
S, run, e, h, g = photo('one'); say('lines', [json.loads(l)['do'] + ' ' + json.loads(l).get('kind', '') for l in lines(h)])
ref = window('as laid', run, 'reference')
keep = {p: p.read_bytes() for p in run.rglob('*') if p.is_file() and 'strehl' in str(p.relative_to(run))}
def back():
    for p in run.rglob('*'):
        if p.is_file() and 'strehl' in str(p.relative_to(run)) and p not in keep: p.unlink()
    for p, b in keep.items(): p.write_bytes(b)
at = next(i for i, l in enumerate(lines(h)) if json.loads(l).get('kind') == 'layer'); pix = next((run / 'result.strehl-history').iterdir())
# 1 the program ended between the settings file and the line of the layer
h.write_bytes(b'\n'.join(lines(h)[:at]) + b'\n'); h.with_name('result.strehl-history.spare.jsonl').write_bytes(h.read_bytes()); look('crash between settings file and layer line', e, h); f = window('after it', run, 'crash'); say('  the picture is the one as laid', not isinstance(f, str) and f.read_bytes() == ref.read_bytes()); look('  and afterwards', e, h); back()
