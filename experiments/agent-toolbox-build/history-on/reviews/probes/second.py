"""A second WHOLE line of one number, a hold of the person's from another program: what does the shutting out say of it? And: both files lost with no window open."""
exec(open(r'G:\strehl-work\tb-review-history-on\probes\damage.py', encoding='utf-8').read().split("C = sys.argv[2:]")[0])
spare = lambda h: h.with_name('p.strehl-history.spare.jsonl')
for who, x in (('round two', HEAD), ('round one', R / 'bin/head')):
    EXE = HEAD; d, e, h, s = base('two-' + who.replace(' ', '')); L = W(h); o = json.loads(L[5]); assert o['do'] == 'hold'; o.pop('check'); last = json.loads(L[-1]); o['n'] = last['n']; o['prev'] = last['prev']
    b = json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()[:-1]; two = b + b',"check":"' + hashlib.sha256(b).hexdigest()[:16].encode() + b'"}'
    h.write_bytes(J(L + [two])); spare(h).unlink(); EXE = x
    r = model(EXE, e, ST, 'settings'); say(f'\n== a second line {last["n"]}, a hold, whole; the program of {who}'); say('  closed', r.get('read_only')[:110]); g = model(EXE, e, ST, 'shut out', True); say('  shut out', g.get('refused') or g['shut_out'])
EXE = HEAD
for n, f in (('both files gone', lambda h: (h.unlink(), spare(h).unlink())), ('both empty', lambda h: (h.write_bytes(b''), spare(h).write_bytes(b''))), ('both cut at the same line', lambda h: [p.write_bytes(J(W(h)[:4])) for p in (spare(h), h)]),
             ('only the first gone', lambda h: h.unlink()), ('only the second gone', lambda h: spare(h).unlink())):
    d, e, h, s = base('lost-' + n.replace(' ', '')); was = json.loads(e.read_text('utf-8')); f(h); r = model(HEAD, e, ST, 'report'); a = step(HEAD, e, ST, lambda s: s['global'].update(tint=78.), name='an agent')
    say(f'\n== {n}'); say('  report', {k: r.get(k) for k in ('last', 'noticed', 'refused')}); say('  settings of the photograph as before', json.loads(e.read_text('utf-8')) == was); say('  an agent over the held place', a.get('refused', 'WENT IN')[:70]); q = model(HEAD, e, ST, 'report'); say('  said afterwards', q.get('noticed'))
