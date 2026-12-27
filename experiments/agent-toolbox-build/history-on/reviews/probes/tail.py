"""A file cut short: is the person told that lines, a hold among them, are gone?"""
exec(open(r'G:\strehl-work\tb-review-history-on\probes\damage.py').read().split("C = sys.argv[2:]")[0])
for what, f in {'cut in the middle of line 5 (the hold)': lambda L: J(L[:5]) + L[5][:40], 'cut clean after line 4': lambda L: J(L[:5]), 'zero length': lambda L: b'', 'zeros': lambda L: b'\0' * 4000}.items():
    d, e, h, s = base(re.sub(r'\W', '', what)); h.write_bytes(f(W(h))); r = model(EXE, e, ST, 'report'); b = h.read_bytes()
    say(f'== {what}'); say('  report', {k: v for k, v in r.items() if k in ('torn', 'noticed', 'read_only', 'refused', 'new_here')}); say('  text', (r.get('text') or '')[:500]); say('  the settings that the file holds stand', model(EXE, e, ST, 'settings').get('settings', {}).get('global') == s['global'])
    g = step(EXE, e, ST, lambda s: s['global'].update(tint=1.), name='an agent'); say('  an agent, over the place that was held', g.get('refused') or 'goes in'); say('  kept copies', [p.name for p in d.iterdir() if 'damaged' in p.name]); r = model(EXE, e, ST, 'report'); say('  after it: noticed', r.get('noticed'))
