"""Round four, point 3. The switch OFF: a damaged history, main's programs beside the head's. What is said, and what is written?"""
import sys; sys.argv = [sys.argv[0], 'head']
src = open(r'G:\strehl-work\tb-review-history-on\probes\shut3.py', encoding='utf-8').read(); exec(src.split("other = {'hold'")[0].split('"""', 2)[2])
WHOLE = J(L); G = J([*L[:4], L[4] + L[5], *L[6:]]); S = lambda *k: J([l[:len(l) // 2] + (b'' if i == len(L) - 1 else b'\n') * (not l[:len(l) // 2].endswith(b'\n')) if i in k else l for i, l in enumerate(L)])
CASES = {'whole': (WHOLE, WHOLE), 'whole, no second copy': (WHOLE, None), 'a step spoilt, second whole': (S(3), WHOLE), 'a step spoilt, no second': (S(3), None), 'the hold spoilt, second whole': (S(5), WHOLE), 'the hold spoilt, no second': (S(5), None),
         'the line end before the hold lost, second whole': (G, WHOLE), 'the same, no second': (G, None), 'line 0 spoilt, second whole': (S(0), WHOLE), 'line 0 spoilt, no second': (S(0), None), 'the line end after line 0 lost': (L[0] + J(L[1:]), None),
         'the last line cut short': (WHOLE[:-40], None), 'the first emptied, second whole': (b'', WHOLE), 'both emptied': (b'', b''), 'two damaged together, no second': (S(3, 4), None)}
import re
CASES = {k: v for k, v in CASES.items()}
def clean(x): return re.sub(r'"(at|check|prev|stood|from_check)": ?("[0-9a-f]*"|\d+)', r'"\1":0', json.dumps(x) if not isinstance(x, str) else x).replace('damaged-', 'damaged-')
def run_(exe, name, first, second, on):
    global N; N = globals().get('N', 0) + 1; d = OUT / f'o{N}' ; d.mkdir(); e, h = d / 'p.strehl-edits.json', d / 'p.strehl-history.jsonl'; shutil.copy(d0 / 'p.tiff', d); shutil.copy(e0, e); h.write_bytes(first)
    if second is not None: spare(h).write_bytes(second)
    o = {'report': clean(model(exe, e, ST, 'report', on=on)), 'settings': clean(model(exe, e, ST, 'settings', on=on)), 'can': None}
    o['an agent steps'] = clean(step(exe, e, ST, lambda s: s['global'].update(tint=77.), name='an agent', on=on)); o['after the step'] = {p.name: clean(p.read_text('utf-8', 'replace')) for p in sorted(d.iterdir()) if 'history' in p.name}
    shutil.rmtree(d); d.mkdir(); shutil.copy(d0 / 'p.tiff', d); shutil.copy(e0, e); h.write_bytes(first); second is not None and spare(h).write_bytes(second)
    o['shut out'] = clean(model(exe, e, ST, 'shut out', True, on=on)); o['after the shutting out'] = {p.name: clean(p.read_text('utf-8', 'replace')) for p in sorted(d.iterdir()) if 'history' in p.name}; return {k: str(v).replace(f'o{N}', 'o') for k, v in o.items()}
for name, (a, b) in ({} if "two" in __import__("os").environ.get("ONLY", "") else CASES).items():
    m, h_ = (run_(x, name, a, b, False) for x in (MAIN, HEAD)); D = [k for k in m if m[k] != h_[k]]
    say(f'{"same     " if not D else "DIFFERENT"} {name}', D or ''); [say(f'     {w} {k}', re.sub(r'\\\\+', '/', x[k])[:420]) for k in D if k == 'shut out' for w, x in (('main', m), ('head', h_))]
    for k in D:
        if k in ('report', 'settings', 'an agent steps'): [say(f'     {w} {k}', x[k][-300:]) for w, x in (('main', m), ('head', h_))]
a, b = CASES['two damaged together, no second']; m, h_ = (run_(x, 'two', a, b, False) for x in (MAIN, HEAD)); K = 'after the shutting out'; u, v = m[K], h_[K]; i = next(i for i in range(len(u)) if u[i] != v[i]); say('two damaged: main', u[i - 200:i + 200]); say('two damaged: head', v[i - 200:i + 200])
