"""Damage that the author did not plant, by the program strehl-history as a person has it."""
from kit import *
EXE = {'head': HEAD, 'main': MAIN}[sys.argv[1] if len(sys.argv) > 1 else 'head']
OUT = R / 'tmp' / f'damage-{time.time_ns()}'; OUT.mkdir()
ST = OUT / 'state'
def fresh(name):
    d = OUT / name; d.mkdir()
    tifffile.imwrite(d / 'p.tiff', np.full((60, 90, 3), 9000, 'u2'), photometric='rgb')
    return d, d / 'p.strehl-edits.json', d / 'p.strehl-history.jsonl'
def write(edits, settings):      # the settings file as a window saves it, without side files
    s = {k: v for k, v in settings.items() if k not in ('relief', 'relief_bare', 'ground_spots', 'key_areas', 'plate')}
    edits.write_text(json.dumps(s), 'utf-8')
def base(name, n=8, hold=True):
    d, e, h = fresh(name)
    for i in range(1, n + 1):
        g = step(EXE, e, ST, lambda s: s['global'].update({('tint', 'contrast', 'shadows')[i % 3]: float(i)}), person=i % 2 == 0 or (hold and i > 4), name=f's{i}'); assert 'refused' not in g, g
        if i == 4 and hold:
            g = model(EXE, e, ST, 'hold', True, name='mine', place={'shape': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.1, .1]}}); assert 'refused' not in g, g
    now = model(EXE, e, ST, 'settings'); write(e, now['settings'])
    return d, e, h, now['settings']
def see(name, d, e, h, want=None, put=None):
    if put is not None: h.write_bytes(put)
    if put is not None and os.environ.get('BOTH'): h.with_name('p.strehl-history.spare.jsonl').write_bytes(put)
    was = h.read_bytes() if h.exists() else None
    r = model(EXE, e, ST, 'settings')
    say(f'\n== {name}'); say('  closed', r.get('refused') or r.get('read_only')); say('  noticed', r.get('noticed'))
    g = model(EXE, e, ST, 'shut out', True)
    say('  shut out', g.get('refused') or g.get('shut_out'))
    after = h.read_bytes() if h.exists() else None
    if 'refused' in g: say('  file untouched by the refusal', after == was)
    r = model(EXE, e, ST, 'settings')
    if want is not None and 'settings' in r: say('  stands as before the damage', r['settings'] == want)
    say('  open again', (r.get('refused') or r.get('read_only')) or 'yes'); say('  noticed', r.get('noticed'))
    keep = [p for p in d.iterdir() if '.damaged-' in p.name]
    say('  kept whole', [p.read_bytes() == was for p in keep])
    g = step(EXE, e, ST, lambda s: s['global'].update(tint=77.), True, name='goes on'); say('  a step goes on', g.get('refused') or 'yes')
    a = step(EXE, e, ST, lambda s: s['global'].update(tint=78.), name='an agent'); say('  the hold still holds against an agent', a.get('refused', 'NO, it went in')[:60])
    return r
W = lambda h: h.read_bytes().split(b'\n')[:-1]
J = lambda L: b'\n'.join(L) + b'\n'
def newer(line, needs=99):
    o = json.loads(line); o.pop('check'); o['needs'] = needs; o['new_thing'] = {'a': 1}
    b = json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()[:-1]
    return b + b',"check":"' + hashlib.sha256(b).hexdigest()[:16].encode() + b'"}'
C = sys.argv[2:] 
def case(name):
    def go(f):
        if not C or name in C: f(name)
    return go
@case('last line cut in half, no line end (a power cut)')
def _(n): d, e, h, s = base('a1'); L = W(h); see(n, d, e, h, s, J(L[:-1]) + L[-1][:len(L[-1])//2])
@case('last line cut in half, with a line end')
def _(n): d, e, h, s = base('a2'); L = W(h); see(n, d, e, h, s, J(L[:-1] + [L[-1][:len(L[-1])//2]]))
@case('cut in half in the middle, the rest of the file gone')
def _(n): d, e, h, s = base('a3'); L = W(h); see(n, d, e, h, s, J(L[:5]) + L[5][:len(L[5])//2])
@case('two writers: one line written into the middle of another')
def _(n): d, e, h, s = base('a4'); L = W(h); k = len(L[6])//2; see(n, d, e, h, s, J(L[:6] + [L[6][:k] + L[7] , L[6][k:]] + L[8:]))
@case('two writers: two whole lines of one number, different, both followed')
def _(n):
    d, e, h, s = base('a5'); L = W(h); o = json.loads(L[-1]); o.pop('check'); o['changes'][0]['now'] = 55.0; b = json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()[:-1]
    see(n, d, e, h, s, J(L + [b + b',"check":"' + hashlib.sha256(b).hexdigest()[:16].encode() + b'"}']))
@case('a line of a newer form in the middle')
def _(n): d, e, h, s = base('a6'); L = W(h); L[5] = newer(L[5]); see(n, d, e, h, s, J(L))
@case('a newer line and a damaged line')
def _(n): d, e, h, s = base('a7'); L = W(h); L[5] = newer(L[5]); L[3] = L[3][:30]; see(n, d, e, h, s, J(L))
@case('a newer line that is damaged too')
def _(n): d, e, h, s = base('a8'); L = W(h); L[5] = newer(L[5]).replace(b'new_thing', b'new_th\xff\xfe'); see(n, d, e, h, s, J(L))
@case('zero length')
def _(n): d, e, h, s = base('b1'); see(n, d, e, h, s, b'')
@case('zeros for all of it')
def _(n): d, e, h, s = base('b2'); k = h.stat().st_size; see(n, d, e, h, s, bytes(k))
@case('zeros for the last block')
def _(n): d, e, h, s = base('b3'); t = h.read_bytes(); k = len(t)*2//3; see(n, d, e, h, s, t[:k] + bytes(len(t) - k))
@case('line 0 spoilt')
def _(n): d, e, h, s = base('b4'); L = W(h); L[0] = L[0][:50]; see(n, d, e, h, s, J(L))
@case('an editor wrote it: Windows line ends and a mark in front')
def _(n): d, e, h, s = base('b5'); see(n, d, e, h, s, b'\xef\xbb\xbf' + h.read_bytes().replace(b'\n', b'\r\n'))
@case('the hold is spoilt')
def _(n):
    d, e, h, s = base('b6'); L = W(h); i = next(i for i, l in enumerate(L) if b'"do":"hold"' in l); L[i] = L[i][:-60]; see(n, d, e, h, s, J(L))
    g = step(EXE, e, ST, lambda q: q.setdefault('heals', []).append({'center': [.5, .5], 'radius': [.01, .01], 'source_offset': [.3, 0.], 'enabled': True}), name='agent in the held place'); say('  an agent in the place that was held', g.get('refused') or 'goes in')
@case('the hold is spoilt so that its word cannot be read')
def _(n):
    d, e, h, s = base('b7'); L = W(h); i = next(i for i, l in enumerate(L) if b'"do":"hold"' in l); L[i] = b'{"n":%d,"\xff\xff' % i; see(n, d, e, h, s, J(L))
@case('every line but the first')
def _(n): d, e, h, s = base('b8'); L = W(h); see(n, d, e, h, s, J([L[0]] + [l[:20] for l in L[1:]]))
@case('a line is gone')
def _(n): d, e, h, s = base('b9'); L = W(h); see(n, d, e, h, s, J(L[:5] + L[6:]))
@case('the shutting out itself is cut off by a power cut')
def _(n):
    d, e, h, s = base('c1'); L = W(h); L[3] = L[3][:25]; was = J(L); h.write_bytes(was); g = model(EXE, e, ST, 'shut out', True); now = h.read_bytes()
    say('\n(sizes', f'{len(was)} to {len(now)})')
    for k in (len(now)//3, len(now)*2//3, len(now)):
        for p in d.glob('*.damaged-*'): p.unlink()
        r = see(f'{n}, after {k} bytes', d, e, h, s, now[:k] + was[k:])
@case('no settings file')
def _(n): d, e, h, s = base('c2'); L = W(h); L[3] = L[3][:25]; e.unlink(); see(n, d, e, h, s, J(L))
@case('the settings file is damaged too')
def _(n): d, e, h, s = base('c3'); L = W(h); L[3] = L[3][:25]; e.write_text('{"version": 1, "glo'); see(n, d, e, h, s, J(L))
@case('the settings file was changed by another Strehl since')
def _(n):
    d, e, h, s = base('c4'); L = W(h); L[3] = L[3][:25]; q = json.loads(json.dumps(s)); q['global']['vibrance'] = 31.; write(e, q); r = see(n, d, e, h, q, J(L))
@case('several programs at once: agents add, the person shuts out')
def _(n):
    d, e, h, s = base('c5', hold=False); L = W(h); L[3] = L[3][:25]; h.write_bytes(J(L)); said = []
    def agent(k):
        for i in range(12):
            g = step(EXE, e, ST, lambda q: q['global'].update({('vibrance', 'whites', 'clarity')[k]: float(i + 1)}), by=f'agent {k}'); said.append((k, i, g.get('refused')))
    def me(k):
        time.sleep(.15 * k); g = model(EXE, e, ST, 'shut out', True); said.append(('me', k, g.get('refused') or 'done'))
    T = [threading.Thread(target=agent, args=(k,)) for k in range(3)] + [threading.Thread(target=me, args=(k,)) for k in range(4)]
    [t.start() for t in T]; [t.join() for t in T]
    say(f'\n== {n}'); say('  the person', [x for x in said if x[0] == 'me']); ok = [x for x in said if x[0] != 'me' and not x[2]]
    say('  agents', f'{len(ok)} of 36 steps in; refusals {sorted({(x[2] or "")[:90] for x in said if x[0] != "me" and x[2]})}')
    r = model(EXE, e, ST, 'report'); t = [json.loads(l) for l in W(h)]
    say('  numbers whole', [x['n'] for x in t] == list(range(len(t)))); say('  read only, noticed', (r.get('read_only'), r.get('noticed')))
    say('  steps of agents in the file', sum(x['do'] == 'step' and (x['by'].get('name') or '').startswith('agent ') for x in t)); say('  kept files', len(list(d.glob('*.damaged-*'))))
