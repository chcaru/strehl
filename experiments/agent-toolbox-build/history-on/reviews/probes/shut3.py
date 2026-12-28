"""Round three, point 1. Every way that I can think of in which a line of the person's is shut out: is a lost hold ever called a piece, or not named at all?"""
exec(open(r'G:\strehl-work\tb-review-history-on\probes\damage.py', encoding='utf-8').read().split("C = sys.argv[2:]")[0])
spare = lambda h: h.with_name('p.strehl-history.spare.jsonl')
def signed(o):
    o.pop('check', None); b = json.dumps(o, separators=(',', ':'), ensure_ascii=False).encode()[:-1]
    return b + b',"check":"' + hashlib.sha256(b).hexdigest()[:16].encode() + b'"}'
EXE = MAIN if 'main' in sys.argv else HEAD; d0, e0, h0, s0 = base('model'); L = W(h0); LAST = json.loads(L[-1])['n']; say('the lines', [(json.loads(l)['n'], json.loads(l)['do']) for l in L])
other = {'hold': json.loads(L[5]), 'step': json.loads(L[4])}; assert other['hold']['do'] == 'hold'
other['limit'] = other['hold'] | {'do': 'limit'}
bad = 0
def one(name, act, text, sp=None):
    global bad
    global N; N = globals().get('N', 0) + 1; d = OUT / f'c{N}'; d.mkdir(); e, h = d / 'p.strehl-edits.json', d / 'p.strehl-history.jsonl'
    shutil.copy(d0 / 'p.tiff', d); shutil.copy(e0, e); h.write_bytes(text)
    if sp is not None: spare(h).write_bytes(sp)
    r = model(EXE, e, ST, 'settings'); g = model(EXE, e, ST, 'shut out', True); told = g.get('refused') or g['shut_out'].get('said'); t = json.dumps(told)
    closed = bool(r.get('read_only')); again = 'set it again' in t; lost = act in ('hold', 'limit')
    ok = (again if lost else True) or not closed; bad += not ok
    say(f'{"ok   " if ok else "SEE  "} {act:5} {name}', (told if closed else f'not closed; noticed {r.get("noticed")}')); return h
for act, o in other.items():
    def two(n, prev=None, **k): return signed(o | {'n': n, 'prev': json.loads(L[n])['prev']} | k)
    end = two(LAST)
    one('second whole, at the end', act, J(L + [end]))
    one('second whole, at the end, the second copy stands', act, J(L + [end]), J(L))
    one('second whole, in the middle, after', act, J(L[:4] + [two(3)] + L[4:]))
    one('second whole, in the middle, before', act, J(L[:3] + [two(3)] + L[3:]))
    one('second whole, far from its number', act, J(L[:4] + [two(7)] + L[4:]))
    one('one number three times', act, J(L[:4] + [two(3), two(3, name='third')] + L[4:]))
    for cut in (12, 40, 60, 90, len(end) - 40, len(end) - 1): one(f'second, cut after {cut} of {len(end)}', act, J(L + [end[:cut]]), J(L))
    one('second, cut at its front', act, J(L + [end[30:]]), J(L))
    one('second, a letter changed', act, J(L + [end.replace(b'"n":', b'"m":', 1)]), J(L))
    one('two on one line, whole both', act, J(L[:-1] + [L[-1] + end]), J(L))
    one('without a number, far from another line that comes back', act, J([*L[:3], end[30:], *L[3:6], L[6][:50], *L[7:]]), J(L))
    one('without a number, beside a line that comes back', act, J([*L[:6], L[6][:50], end[30:], *L[7:]]), J(L))
    one('second whole, and another line comes back', act, J([*L[:4], two(3), *L[4:6], L[6][:50], *L[7:]]), J(L))
    one('newest line of all, cut, no second copy', act, J(L + [signed(o | {'n': LAST + 1, 'prev': json.loads(L[-1])['check']})[:-25]]))
h = one('the same line twice', 'step', J(L[:5] + [L[4]] + L[5:]), J(L))
one('a piece of the standing step', 'step', J(L[:5] + [L[4][:60]] + L[5:]), J(L))
i = 5; one('a piece of the standing HOLD, that stands', 'none', J(L[:6] + [L[5][:100]] + L[6:]), J(L))
one('the damaged standing hold, spoilt in both', 'hold', J([*L[:5], L[5][:80], *L[6:]]), J([*L[:5], L[5][:80], *L[6:]]))
one('the damaged standing hold in two pieces, spoilt in both', 'hold', J([*L[:5], L[5][:80], L[5][80:], *L[6:]]), J([*L[:5], L[5][:80], L[5][80:], *L[6:]]))
say('\nto see', bad)
say('\n== real lines of Strehl, one letter of the file lost or changed; the hold is line 5')
def real(name, first, second):
    h = one(name, 'hold', first, second); a = step(EXE, h.with_name('p.strehl-edits.json'), ST, lambda s: s['global'].update(tint=78.), name='an agent')
    say('        noticed at the next opening', model(EXE, h.with_name('p.strehl-edits.json'), ST, 'report').get('noticed'))
    say('        the hold holds afterwards', 'yes: ' + a['refused'][:60] if 'refused' in a else 'NO')
G = J([*L[:4], L[4] + L[5], *L[6:]]); F = J([*L[:5], L[5] + L[6], *L[7:]])
real('the line end between a step and the hold is gone; the second copy whole', G, J(L)); real('the same in both files', G, G)
real('the line end between the hold and a step is gone; the second copy whole', F, J(L)); real('the same in both files', F, F)
real('the line end between a step and the hold is gone, and a line further on is spoilt', J([*L[:4], L[4] + L[5], *L[6:8], L[8][:60], *L[9:]]), G)
real('the hold spoilt so that no number is left, in both; line 8 spoilt in the first only', J([*L[:5], L[5][30:], *L[6:8], L[8][:60], *L[9:]]), J([*L[:5], L[5][30:], *L[6:]]))
real('three lines on one, the hold in the middle, in both', *[J([*L[:4], L[4] + L[5] + L[6], *L[7:]])] * 2)
say('\nto see, all', bad)
L5 = J([*L[:5], *L[6:]]); real('the whole line of the hold is gone, second copy whole', L5, J(L))
