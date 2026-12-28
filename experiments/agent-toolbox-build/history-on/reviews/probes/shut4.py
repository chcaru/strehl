"""Round four, F8. shut4.py [main] [fuzz <n>]: line ends lost in ways of my own, then wounds by chance. Is a hold that stood ever lost without a word?"""
import sys
import random
src = open(r'G:\strehl-work\tb-review-history-on\probes\shut3.py', encoding='utf-8').read(); A = sys.argv[1:]; sys.argv = [sys.argv[0], 'main' if 'main' in A else 'head']
exec(src.split("other = {'hold'")[0].split('"""', 2)[2]); bad = 0; N = 0; MIX = ('\r\n' in L[0].decode('utf-8', 'replace'))
HOLDS = [json.loads(l)['n'] for l in L if json.loads(l)['do'] in ('hold', 'limit')]; say('holds', HOLDS); WHOLE = J(L)
def one(name, first, second=None, quiet=False, person_lost=True):
    global N, bad; N += 1; d = OUT / f'c{N}'; d.mkdir(); e, h = d / 'p.strehl-edits.json', d / 'p.strehl-history.jsonl'; shutil.copy(d0 / 'p.tiff', d); shutil.copy(e0, e); h.write_bytes(first)
    if second is not None: spare(h).write_bytes(second)
    r = model(EXE, e, ST, 'settings'); closed = r.get('read_only') or r.get('refused'); g = model(EXE, e, ST, 'shut out', True) if closed else {}; told = g.get('refused') or (g.get('shut_out') or {}).get('said') or []
    a = step(EXE, e, ST, lambda s: s['global'].update(tint=77.), name='an agent'); holds = 'refused' in a and 'NO ANSWER' not in a['refused']
    words = json.dumps([told, r.get('noticed'), model(EXE, e, ST, 'report').get('noticed')]); named = any(w in words for w in ('hold', 'limit', 'is gone')); ok = holds or named; bad += not ok; same = h.read_bytes() == WHOLE
    if not quiet or not ok: say(f'{"ok   " if ok else "SEE  "} {name}', f'hold {"holds" if holds else "NOT"}, {"named" if named else "UNNAMED"}, file {"as it was" if same else "differs"}; {str(told)[:330]}'); not ok and say('      noticed', words[-400:]); not ok and say('      agent', str(a)[:200])
    if ok: shutil.rmtree(d)
    return ok, holds, same
nl = lambda i, c=b'': [*L[:i], L[i] + c + L[i + 1], *L[i + 2:]]
if 'fuzz' not in A:
    for i in range(len(L) - 1):
        for two in (WHOLE, None, J(nl(i))): one(f'line end after {i} lost, second {"whole" if two == WHOLE else "none" if two is None else "the same"}', J(nl(i)), two, quiet=True)
    say('every line end by itself', f'{N} cases, to see {bad}')
    for c, w in ((b'\r', 'a lone CR'), (b' ', 'a space'), (b'\0', 'a zero'), (b'\0' * 40, 'forty zeros'), (b',', 'a comma'), (b'\xef\xbb\xbf', 'a byte order mark')):
        for two in (WHOLE, None): one(f'{w} in the place of the line end before the hold, second {"whole" if two else "none"}', J(nl(4, c)), two)
    G = J(nl(4)); K = nl(4); one('two line ends lost, far apart, second none', J([*L[:1], L[1] + L[2], L[3], L[4] + L[5], *L[6:]])); one('all line ends lost, second whole', b''.join(L), WHOLE); one('all line ends lost, second none', b''.join(L))
    one('all line ends lost in both', b''.join(L), b''.join(L)); one('the line end lost, the second copy ends before it', G, J(L[:3])); one('the line end lost, the second copy ends within the hold', G, J(L[:5]) + L[5][:50])
    H = [*L[:6]]; one('the hold is the newest line, its line end to the step before lost, no line end at the end, second none', J(H[:4]) + L[4] + L[5]); one('the same, the hold cut short (a crash), second none', J(H[:4]) + L[4] + L[5][:-20]); one('the same, second whole up to the hold', J(H[:4]) + L[4] + L[5][:-20], J(H))
    one('the hold and a step on one line, the step cut short at the very end, second none', J(H[:5]) + L[5] + L[6][:-20]); one('the same, with a line end after it', J([*H[:5], L[5] + L[6][:-20]])); one('the hold and a torn step, second the same', *[J(H[:5]) + L[5] + L[6][:-20]] * 2)
    one('the hold and what a power cut left, then one more line of the same number', J([*L[:5], L[5] + L[6][:-20], *L[6:]])); one('the hold twice on one line', J([*L[:5], L[5] + L[5], *L[6:]])); one('the hold glued before a line of another history', J([*L[:5], L[5] + L[2], *L[6:]]))
    one('a second copy of another photograph', G, J(L).replace(b'mine', b'mind')); one('the hold spoilt, glued to its step, second the same', *[J([*L[:4], L[4] + L[5][:70], *L[6:]])] * 2); one('the hold spoilt at its front, glued behind its step, second the same', *[J([*L[:4], L[4] + L[5][9:], *L[6:]])] * 2); say('all', f'{N}, to see {bad}')
else:
    n = int(A[A.index('fuzz') + 1]); rnd = random.Random(4); C = dict(holds=0, same=0)
    def wound(b):
        b = bytearray(b)
        for _ in range(rnd.choice((1, 1, 2, 3))):
            i = rnd.randrange(len(b)); k = rnd.choice((1, 1, 1, 2, 30, 300)); w = rnd.choice(('gone', 'gone', 'other', 'more'))
            if rnd.random() < .5: ends = [j for j, c in enumerate(b) if c == 10]; i = rnd.choice(ends) if ends else i
            if w == 'gone': del b[i:i + k]
            elif w == 'other': b[i:i + k] = bytes(rnd.choice(b'x"{}\n\0 9') for _ in range(k))
            else: b[i:i] = bytes(rnd.choice(b'x"{}\n\0 9') for _ in range(k))
        return bytes(b)
    for i in range(n):
        f = wound(WHOLE); how = rnd.choice(('whole', 'none', 'same', 'own')); two = {'whole': WHOLE, 'none': None, 'same': f, 'own': wound(WHOLE)}[how]; ok, holds, same = one(f'by chance {i}, second {how}', f, two, quiet=True); C['holds'] += holds; C['same'] += same
    say('by chance', f'{n} wounds; the hold holds in {C["holds"]}, the file is as it was in {C["same"]}, to see {bad}')
