"""Round five, F11: a sixth of the same family. shut5.py [main]: glued lines, pieces at the end, a first line cut short. Is a hold, or a whole history, ever lost without a word? Texts without a line end at their end, unless said."""
src = open(r'G:\strehl-work\tb-review-history-on\probes\shut4.py', encoding='utf-8').read(); exec(src.split("if 'fuzz' not in A:")[0].split('"""', 2)[2])
import re as _re
B = [l.rstrip(b'\r\n') for l in L]; half = lambda i, n=None: B[i][:n or len(B[i]) // 2]; nochk = _re.sub(rb',"check":"[0-9a-f]+"}$', b'}', B[5]); P5 = J(L[:5])
def far_end(what, first, second=None, folder=False):
    """The whole history is away but for a piece."""
    global bad, N; N += 1; d = OUT / f'c{N}'; d.mkdir(); e, h = d / 'p.strehl-edits.json', d / 'p.strehl-history.jsonl'; shutil.copy(d0 / 'p.tiff', d); shutil.copy(e0, e); h.write_bytes(first); second is not None and spare(h).write_bytes(second)
    if folder: (d / 'p.strehl-history').mkdir(); (d / 'p.strehl-history' / ('a' * 64)).write_bytes(b'pixels')
    r = [model(EXE, e, ST, c) for c in ('report', 'settings', 'begin')]; g = step(EXE, e, ST, lambda s: s['global'].update(tint=77.), name='an agent'); after = model(EXE, e, ST, 'report'); w = json.dumps([r, after]); ok = 'is gone' in w or 'cannot be read' in w or 'hold' in w; bad += not ok
    say(f'{"ok   " if ok else "SEE  "} {what}', f'report {str(r[0])[:150]} | the agent {"goes in" if "done" in g else str(g)[:120]} | afterwards noticed {after.get("noticed")}')
for n, two in (('none', None), ('the same', 1)):
    t = lambda b: b if two else None
    for what, f in {'the hold and a tiny piece `{"n":6`': P5 + B[5] + b'{"n":6', 'the hold and `{`': P5 + B[5] + b'{', 'the hold and other bytes': P5 + B[5] + b'xx', 'the hold and a piece without its front': P5 + B[5] + B[6][30:90], 'the hold without a check, glued to a piece': P5 + nochk + half(6), 'the hold without a check, glued behind a step': P5[:-1] + nochk,
                    'half of a step glued to half of the hold': J(L[:4]) + half(4) + half(5), 'the hold glued between two halves': J(L[:4]) + half(4) + B[5] + half(6), 'the hold, a lone CR, a piece': P5 + B[5] + b'\r' + half(6), 'lone CR for every line end, and a piece': b'\r'.join(B[:6]) + b'\r' + half(6),
                    'the hold but for its last sign (a power cut leaves this too)': P5 + B[5][:-1], 'the hold but for its line end': P5 + B[5], 'the hold twice, the second one cut': P5 + B[5] + half(5), 'the hold and a piece of a line of long ago': P5 + B[5] + half(2), 'the hold and a piece with a far number': P5 + B[5] + half(9),
                    'the hold and a piece, a line end, blank lines': P5 + B[5] + half(6) + b'\n\n\n', 'the hold and a piece, then the next line of the same number, glued too': P5 + B[5] + half(6) + B[6]}.items(): one(f'{what}; second {n}', f, t(f))
one('the first ends before the hold; the second: the hold glued to a piece', P5, P5 + B[5] + half(6)); one('the first ends before the hold; the second: a step glued to half of the hold', J(L[:4]), J(L[:4]) + B[4] + half(5)); one('the first ends within the hold; the second: the hold glued to a piece', P5 + half(5), P5 + B[5] + half(6)); one('the first is empty; the second glued as a whole, with a piece', b'', b''.join(B[:6]) + half(6))
one('the first ends before the hold and went on; the second: the hold without a check, glued', P5 + signed(json.loads(L[6]) | {'n': 5, 'prev': json.loads(L[4])['check']}) + b'\n', P5[:-1] + nochk + b'\n')
say('-- all but a piece of the first line is away')
for folder in (False, True):
    for n, two in (('none', None), ('the same', half(0)), ('empty', b'')): far_end(f'half of line 0, second {n}, {"kept pixels lie there" if folder else "nothing else there"}', half(0), two, folder)
far_end('only `{"n":0,`, second none, kept pixels lie there', b'{"n":0,', None, True); far_end('half of line 0 and a line end, kept pixels', half(0) + b'\n', None, True); far_end('zeros alone, kept pixels', b'\0' * 500, None, True); far_end('blank lines alone, kept pixels', b'\n\n', None, True)
say('all', f'{N}, to see {bad}')
