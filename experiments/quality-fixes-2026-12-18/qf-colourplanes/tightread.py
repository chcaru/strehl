"""The answers to the tight pages against their key, by the limits of tight.py; and why numbers and eyes may part at a place. Nothing is folded, and the pages are read by numbers alone.

Run: python -B tightread.py count <key.json> <answers of reader 1> <answers of reader 2>
     python -B tightread.py squares <folder of the pages> <key.json>
     python -B tightread.py sheet <about.json of finished.py> <the reader's answers>
     python -B tightread.py marked <about.json of finished.py> <folder of its files>
     python -B tightread.py bare <name> <folder of the window> <fold without> <fold with> <count file> <cost.py's reading>

SHEET. The finished scarab: first the four hidden tests by the limit of finished.py, then the places by what the numbers had said of them. A place that belongs to two groups is told in both.
MARKED, thought of AFTER the answers were read, for the reader may have named another thing in the square than the light that was counted: how high the light in the very middle stands in the finished file and in both shots, by
finished.high, in its own colour, as the files show it. It says nothing of a ridge or a thread. Under 10 steps in the lower shot the light is not to be measured so.
COUNT. "3 of 4 of the partners" is a share, three quarters: 6 of the 8 partners of an animal. The right side with the shots is question d, and at a partner it is the rule's side by the numbers. For the small lights it is question c:
the side without the rule lacks the light or has it dimmer. An answer "not seen" names no side.
SQUARES, thought of AFTER the answers were read, so it explains and proves nothing. The middle 32 px of each page, through the finish as the readers saw them: the mean colour of each merge against the mean of the two shots, in
CIE L*, a*, b*. How far off in lightness alone, which is what the places were chosen by (on the scarab through a plain display and not this finish), and how far in colour alone, the length in a* and b*.
Then the same for the middle 16 px, which is the cell that the count judged, and against the sharper shot alone, as the count did: which of these turns the answer? What is left then is the display.
BARE, also thought of after the answers, and it lifts no line. Line 6 blurs by 8 px before it takes a cell of 16, so light from up to 32 px outside the cell counts, and beside a bright thing a shot may carry another glow than a
merge. The same count, the same cells, by the blur as it was (it must give line 6 again) and with no blur at all."""
import json
import pathlib
import re
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

KINDS = [(a, k) for a in ('beetle', 'scarab', 'small lights of the scarab') for k in ('harmed', 'partner')]


def answers(file):
    out = {}
    for line in pathlib.Path(file).read_text('utf-8-sig').splitlines():
        if not re.match(r'\d\d \| a:', line):
            continue
        n, a, _, c, d, e = [p.strip() for p in line.split('|')][:6]
        a, c, d, e = (p.split(':', 1)[1].strip() for p in (a, c, d, e))
        side, plain = ([p.strip() for p in a.split(',')] + ['-'])[:2]
        what, clear = ([p.strip() for p in c.split(',')] + ['-'])[:2]
        out[int(n)] = dict(a=side, plain=plain, c=what.split()[0] if re.match('(left|right) (lacks|dimmer)', what) else 'neither', lacks='lacks' in what, clear=clear, d=d.split(',')[0], e=e)
    return out


def count(key, *files):
    pages = json.loads(pathlib.Path(key).read_text('utf-8'))['pages']
    for r, file in enumerate(files, 1):
        got = answers(file)
        assert set(got) == {p['page'] for p in pages}, 'a page has no answer'
        for kind in KINDS:
            its = [(p, got[p['page']]) for p in pages if (p['animal'], p['kind']) == kind]
            named = lambda q, side: p['left'] == side if q == 'left' else p['right'] == side if q == 'right' else False
            say = {}
            for p, g in its:
                for side in ('on', 'off'):
                    if named(g['a'], side):
                        say.setdefault(f'a {side} {g["plain"]}', []).append(p['page'])
                    if named(g['c'], side):
                        say.setdefault(f'c {side} {"lacks" if g["lacks"] else "dimmer"} {g["clear"]}', []).append(p['page'])
                    if named(g['d'], side):
                        say.setdefault(f'd {side}', []).append(p['page'])
            print(f'reader {r}, {kind[0]}, {kind[1]}, {len(its)} pages: ' + '; '.join(f'{k}: {len(v)} {sorted(v)}' for k, v in sorted(say.items())))
            many = lambda start, but='~': sum(len(v) for k, v in say.items() if k.startswith(start) and but not in k)
            small = kind[0].startswith('small')
            if kind[1] == 'partner':
                right = many('c off', 'not seen') if small else many('d on')
                print(f'   THE CONTROL: the right side named at {right} of {len(its)}, {-(-3 * len(its) // 4)} asked: {"reached" if 4 * right >= 3 * len(its) else "the look is too weak"}')
            else:
                hit = sum(1 for p, g in its if named(g['c'], 'on') and g['lacks'] and g['clear'] == 'plain' and g['e'] == 'both shots') if small else len(say.get('a on plain', []))
                print(f'   {"the rule side plainly lacks a light that both shots have" if small else "a plain patch or tint on the side with the rule"}: {hit} of {len(its)}, {-(-len(its) // 4)} asked')


def sheet(about, file):
    places, got = json.loads(pathlib.Path(about).read_text('utf-8'))['places'], {}
    for line in pathlib.Path(file).read_text('utf-8-sig').splitlines():
        if re.match(r'\d{4}-\d{4} \| 1:', line):
            name, one, two, three, four = [p.strip() for p in line.split('|')][:5]
            got[name] = [p.split(':', 1)[1].strip() for p in (one, two, three, four)]
    assert set(got) == {p['file'][:-4] for p in places}, 'a file has no answer'

    def tell(name, some):
        words = {}
        for p in some:
            one, two, three, four = got[p['file'][:-4]]
            key = 'nothing in the square' if one == 'nothing' else two
            words.setdefault(key, []).append(p['file'][:-4] + ('' if three in ('yes', '-') else f' (colour: {three.split("(")[0].strip()})') + ('' if four == 'no' else f' (no shot has: {four})'))
        print(f'{name}: {len(some)}')
        for k, v in sorted(words.items()):
            print(f'   {k}: {len(v)}: {", ".join(v)}')
    tests = [p for p in places if p['why'][0].startswith('TEST')]
    hit = sum(got[p['file'][:-4]][1].split(',')[0] in ('dimmer', 'gone') for p in tests)
    tell('hidden tests', tests)
    print(f'   THE LIMIT: dimmer or gone at {hit} of {len(tests)}, 3 asked: {"met" if hit >= 3 else "MISSED"}')
    rest = [p for p in places if p not in tests]
    tell('all places', rest)
    for word in ('light halved', 'falls from half', 'brought back', 'harmed place'):
        tell(f'of these, "{word}"', [p for p in rest if any(word in w for w in p['why'])])
    for p in rest:
        print(f'   {p["file"][:-4]}: {"; ".join(p["why"])}' + ('' if not p['heights'] else f'; height {p["move"]:.0f} in the shot, {p["heights"][0]:.0f} without the rule, {p["heights"][1]:.0f} with it'))


def marked(about, folder):
    import finished
    rows = []
    for p in json.loads(pathlib.Path(about).read_text('utf-8'))['places']:
        if 'harmed place' in p['why'][0]:
            continue
        v = cv2.imread(str(pathlib.Path(folder) / p['file']))[..., ::-1]
        tiles = [v[10:10 + finished.SIDE, 10 + i * (finished.SIDE + 20):10 + i * (finished.SIDE + 20) + finished.SIDE] for i in range(3)]
        a, *shots = (finished.high(q, p['colour']) for q in tiles)
        rows.append((p['file'][:-4], p['why'], a, min(shots), max(shots)))
    for word in ('TEST', 'light halved', 'falls from half', 'brought back'):
        its = [r for r in rows if any(word in w for w in r[1])]
        fit = [r for r in its if r[3] >= 10]
        share = [r[2] / r[3] for r in fit]
        print(f'{word}: {len(its)}, to be measured {len(fit)}; the finished light over the lower shot: middle {np.median(share):.2f}, under half at {sum(s < .5 for s in share)}, under a quarter at {sum(s < .25 for s in share)}')
        for r in its:
            print(f'   {r[0]}: {r[2]:.0f} in the finished file, {r[3]:.0f} and {r[4]:.0f} in the shots' + (f', {r[2] / r[3]:.2f}' if r[3] >= 10 else ', not to be measured'))


def squares(folder, key):
    pages = json.loads(pathlib.Path(key).read_text('utf-8'))['pages']
    rows, ways = {}, {}
    for p in pages:
        v = cv2.imread(str(pathlib.Path(folder) / f'{p["page"]:02d}-3.png'))
        assert v.shape == (120, 480, 3)
        cut = lambda half: [cv2.cvtColor(np.float32(v[60 - half:60 + half, 120 * i + 60 - half:120 * i + 60 + half]) / 255, cv2.COLOR_BGR2LAB).reshape(-1, 3).mean(0) for i in range(4)]
        for half in (16, 8):
            lab = cut(half)
            for word, shot in (('both shots', (lab[1] + lab[2]) / 2), ('the sharper shot', lab[2 if p['turned'] else 1])):
                d = {s: q - shot for s, q in ((p['left'], lab[0]), (p['right'], lab[3]))}
                ways.setdefault((p['animal'], p['kind']), {}).setdefault((2 * half, word), []).append((abs(d['on'][0]) < abs(d['off'][0]), np.hypot(*d['on'][1:]) < np.hypot(*d['off'][1:])))
        lab = cut(16)
        shot, arm = (lab[1] + lab[2]) / 2, {p['left']: lab[0], p['right']: lab[3]}
        rows.setdefault((p['animal'], p['kind']), []).append((p['page'], *(f(arm[s] - shot) for f in (lambda q: abs(q[0]), lambda q: float(np.hypot(q[1], q[2]))) for s in ('off', 'on')), arm['on'][0] - arm['off'][0]))
    for kind in KINDS[:4]:
        q = np.array(rows[kind])
        print(f'{kind[0]}, {kind[1]}: L* off without the rule, with it: {np.median(q[:, 1]):.1f}, {np.median(q[:, 2]):.1f}; colour off: {np.median(q[:, 3]):.1f}, {np.median(q[:, 4]):.1f} at the middle page; nearer with the rule in L* at {(q[:, 2] < q[:, 1]).sum()}, in colour at {(q[:, 4] < q[:, 3]).sum()} of {len(q)}')
        print('   nearer with the rule, in L* and in colour: ' + '; '.join(f'{px} px against {word} {sum(a for a, _ in v)} and {sum(b for _, b in v)}' for (px, word), v in ways[kind].items()))
        for r in rows[kind]:
            print(f'   page {r[0]:02d}: L* off {r[1]:.1f} without, {r[2]:.1f} with; colour off {r[3]:.1f} without, {r[4]:.1f} with; the rule makes it {abs(r[5]):.1f} {"brighter" if r[5] > 0 else "darker"}')


def bare(name, folder, without, with_rule, count, read):
    import broad
    import cost
    import measure as m
    from bench import Window
    w, d = Window(folder).wide, cost.given(count, read, cost.CUT)
    base = d['place'] & d['inner'] & d['asked']
    with np.load(count) as z:
        sharp = z['sharp'][..., 1].astype(int)
    plain = np.zeros_like(d['broad'])
    for k in np.unique(sharp[base]).tolist():
        p = sharp == k
        plain[p] = m.cells(np.array(w.planes[k], np.float32, order='C'))[p]
    light = cost.folds(w, (without, with_rule))
    seen = []
    for word, s, shot in (('blurred by 8 px, as line 6', 8., d['broad']), ('the cell alone', 0, plain)):
        e = [m.cells(m.blur(v, s)) / np.maximum(shot, 1e-3) - 1 for v in light]
        b0, b1 = (np.abs(v) >= broad.OFF for v in e)
        new, gone = (b1 & ~b0).any(2) & base, (b0 & ~b1).any(2) & base
        far = np.abs(e[1]).max(2) - np.abs(e[0]).max(2)
        n = int(base.sum())
        seen.append(new)
        print(f'{name}, {word}: {n} cells; off by the rule alone {new.sum()} ({new.sum() / n:.2%}), mended {gone.sum()} ({gone.sum() / n:.2%}); off in all without the rule {(b0.any(2) & base).sum()}, with it {(b1.any(2) & base).sum()}; ten points farther {(far[base] >= .1).sum()}, nearer {(far[base] <= -.1).sum()}')
    print(f'   of the {seen[0].sum()} put off by line 6, {(seen[0] & seen[1]).sum()} are so by the cell alone too')


if __name__ == '__main__':
    sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[3] / 'scripts')]
    dict(count=count, sheet=sheet, marked=marked, squares=squares, bare=bare)[sys.argv[1]](*sys.argv[2:])
