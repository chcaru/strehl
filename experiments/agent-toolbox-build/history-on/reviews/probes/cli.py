"""strehl develop, and strehl-history with the setting off: main's programs and the head's, on my own questions."""
from kit import *
OUT = R / 'tmp' / f'cli-{time.time_ns()}'; OUT.mkdir(); ST = OUT / 'st'
def heal(x, y): return {'center': [x, y], 'radius': [.012, .018], 'source_offset': [.05, .02], 'enabled': True}
run = made(OUT / 'p'); e = run / 'result.strehl-edits.json'
rec = {'version': 1, 'global': {'exposure': .4, 'contrast': 12., 'highlights': -20.}, 'regions': [{'id': 'r', 'name': 'r', 'note': '', 'feather': .2, 'enabled': True, 'shape': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.2, .2]}, 'adjustments': {'exposure': .5}}],
       'hdr': {'reference_white_nits': 203., 'peak_nits': 1000., 'quality': 90, 'speed': 8}, 'heals': [heal(.4, .45), heal(.6, .52)]}
def set_(relief=None, bare=None, **more):
    e.write_text(json.dumps(rec | more)); p = run / 'result.strehl-relief.json'; p.unlink(missing_ok=True)
    if relief is not None: p.write_text(json.dumps({'format': 1, 'relief': relief} | ({'bare': bare} if bare is not None else {})))
def go(exe, n, src, *a):
    o = OUT / f'{n}'; o.unlink(missing_ok=True)
    r = subprocess.run([str(exe / 'strehl.exe'), 'develop', str(run / src), '--out', str(o), *map(str, a)], capture_output=True, text=True, encoding='utf-8', env=env(ST, False))
    t = (r.stdout + r.stderr).replace(str(OUT), 'OUT'); t = re.sub(r'[\d.]+ ?(ms|s)\b', 'T', t)
    b = o.read_bytes() if o.exists() else b''; return r.returncode, t, hashlib.sha256(b).hexdigest()[:12], b
S = ['--recipe', e, '--side-files']; same = 0; n = 0
for what, prep in {'no Relief': {}, 'Relief .8, old file': {'relief': .8}, 'Relief .8, bare false': {'relief': .8, 'bare': False}, 'Relief .8, bare TRUE': {'relief': .8, 'bare': True}, 'settings of a layer that is not there': {'layers': [{'id': '3'}]}, 'a black ground': {'relief': .3, 'backdrop': {'key': 'ground', 'enabled': True, 'threshold': 0.0005, 'softness': 0.0005}}}.items():
    set_(**prep)
    for src in ('master.tiff', 'result.tiff'):
        for name, a in (('o.png', S), ('o.tiff', S), ('o.jpg', S), ('o.avif', S), ('oh.avif', S + ['--hdr']), ('og.avif', S + ['--hdr', '--gain-map']), ('w.png', ['--recipe', e, '--without-side-files']), ('r.png', ['--recipe', e, '--relief', '.6']), ('s.png', ['--recipe', e])):
            a, b = go(MAIN, name, src, *a), go(HEAD, name, src, *a); n += 1; ok = a[:3] == b[:3]; same += ok; R0 = globals().setdefault('R0', []); R0.append((ok, a[0] == 0 and b[0] == 0, what, name, a[1][-140:] if a[0] else ''))
            if not ok: say(f'DIFFERS {what} {src} {name}', (a[0], b[0], a[2], b[2], a[1] == b[1], len(a[3]), len(b[3]))); a[1] == b[1] or say('   ', (a[1][-300:], b[1][-300:]))
say('strehl develop: pairs alike', f'{same} of {n}; both wrote a file: {sum(w for _, w, *_ in R0)}, of them alike {sum(o and w for o, w, *_ in R0)}'); say('refused by both', sorted({(w, m, t) for _, k, w, m, t in R0 if not k})[:12])
set_(relief=.8, bare=False); x = go(HEAD, 'c.png', 'master.tiff', *S); set_(relief=.8, bare=True); y = go(HEAD, 'c.png', 'master.tiff', *S); say('control: bare changes the head\'s picture where covers and a region lie', x[2] != y[2])
# the model
def talk(exe, k):
    d = OUT / f'm-{k}'; made(d, 90, 60); e = d / 'result.strehl-edits.json'; h = d / 'result.strehl-history.jsonl'; out = []
    def q(call, person=False, **m):
        r = model(exe, e, ST, call, person, on=False, **m); out.append((call, r)); return r
    def s(ch, person=False, **m): r = step(exe, e, ST, ch, person, on=False, **m); out.append(('step', r)); return r
    q('settings'); q('report'); q('undo'); q('step', settings={'nosuch': 1}); out.append(('files', sorted((p.name, p.stat().st_size) for p in d.glob('*strehl*'))))
    q('begin'); s(lambda s: s['global'].update(tint=3.)); s(lambda s: s['global'].update(tint=4.), True); s(lambda s: s.update(relief=.5)); s(lambda s: s.update(relief=.7), True); s(lambda s: s.setdefault('heals', []).append(heal(.4, .4)))
    q('hold', True, name='mine', place={'shape': {'kind': 'ellipse', 'center': [.7, .5], 'radius': [.03, .03]}}); s(lambda s: s['heals'].append(heal(.3, .3))); s(lambda s: s.update(relief=0.)); q('undo'); q('undo', True); q('keep', True, name='v'); q('layer', file='x', by={'kind': 'agent', 'name': 'a'}); q('saved'); q('report'); q('steps'); q('nosuch')
    t = h.read_text('utf-8'); L = t.splitlines(); L[3] = L[3][:40]; h.write_text('\n'.join(L) + '\n'); q('report'); q('shut out'); q('shut out', True); out.append(('files', sorted(p.name for p in d.glob('*strehl*'))))
    return out, t
V = lambda o, k: re.sub(r'"(check|prev|seen_check|from_check|at)": ?("\w*"|\d+)|"at":\d+|m-main|m-head|[0-9a-f]{16}|line \d+ column \d+', 'V', json.dumps(o, sort_keys=True))
(a, ta), (b, tb) = talk(MAIN, 'main'), talk(HEAD, 'head')
for (c, x), (_, y) in zip(a, b):
    if V(x, 0) != V(y, 0): say(f'MODEL DIFFERS on {c}', f'\n    main {V(x, 0)[:420]}\n    head {V(y, 0)[:420]}')
say('model: questions', f'{len(a)}, alike {sum(V(x, 0) == V(y, 0) for (_, x), (_, y) in zip(a, b))}'); say('the lines alike', V(ta, 0) == V(tb, 0))
say('refused', [(c, y['refused'][:80]) for c, y in b if isinstance(y, dict) and 'refused' in y])
