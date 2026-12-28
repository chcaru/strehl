"""What no test holds in round two's code, in use: a second copy that is cut itself, zeros longer than what comes back, a line of another chain in the second copy."""
exec(open(r'G:\strehl-work\tb-review-history-on\probes\damage.py', encoding='utf-8').read().split("C = sys.argv[2:]")[0])
EXE = HEAD; spare = lambda h: h.with_name('p.strehl-history.spare.jsonl')
def turn(n, first, second):
    d, e, h, s = base('e-' + re.sub(r'\W', '', n)); L = W(h); h.write_bytes(first(L)); spare(h).write_bytes(second(L)); r = model(EXE, e, ST, 'settings'); say(f'\n== {n}'); say('  read', (r.get('last'), r.get('read_only'), r.get('noticed')))
    if r.get('read_only'): g = model(EXE, e, ST, 'shut out', True); say('  shut out', g.get('refused') or g['shut_out'])
    g = step(EXE, e, ST, lambda s: s['global'].update(tint=77.), True, name='goes on'); say('  a step goes on', g.get('refused') or 'yes'); t = h.read_bytes(); ok = True
    try: N = [json.loads(l)['n'] for l in t.splitlines()]
    except ValueError as x: N, ok = str(x), False
    say('  every line reads, in order', ok and N == list(range(len(N)))); say('  no zeros left', b'\0' not in t); say('  both alike', t == spare(h).read_bytes()); say('  settings as before but for the step', {k: v for k, v in model(EXE, e, ST, 'settings')['settings']['global'].items() if v} )
turn('the second copy ends in half a line', lambda L: J(L[:4]), lambda L: J(L[:8]) + L[8][:40]); turn('the second copy has no last line end', lambda L: J(L[:4]), lambda L: J(L)[:-1])
turn('zeros, far more than the file was', lambda L: J(L[:4]) + bytes(20000), lambda L: J(L))
def other(L, i=6):
    o = json.loads(L[i]); o.pop('check'); o['name'] = 'of another chain'; b = json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()[:-1]; return b + b',"check":"' + hashlib.sha256(b).hexdigest()[:16].encode() + b'"}'
turn('line 6 spoilt, and another line 6 in the second copy', lambda L: J(L[:6] + [L[6][:50]] + L[7:]), lambda L: J(L[:6] + [other(L)] + L[7:]))
