"""The haze rule on two more animals: two folds of a kept window by one program, the rule off and on, and the six lines on them.

Eight folds: three places of the green scarab, one of the dragonfly.

Run: python -B folds.py planted <folder of the window> <count file> <cost.py's reading>
     python -B folds.py fold <folder of the window> <off or on> <file for the fold>
     python -B folds.py same <folder of the window> <fold in the window's own recipe> <count file> <cost.py's reading>
     python -B folds.py where <the same as for same>
     python -B folds.py twice <folder of the window> <fold> <the same fold run again>
     python -B folds.py changed <folder of the window> <fold in its own recipe> <the same run again, or -> <count file> <cost.py's reading>
     python -B folds.py six <folder of the window> <fold without> <fold with> <count file> <cost.py's reading> <file for broad.py's reading> <rings.py's tops> <file for what the three places are added from> <the same for the second count>
     python -B folds.py together <that file of place 1> <of place 2> <of place 3>        (and once more with the files of the second count)

FIXED BEFORE THE FIRST FOLD; the limits are the reader's (reviews/lines-read.md, sixth section, B, eighth and ninth).
THE FOLDS. One program, the window's own recipe, and `STREHL_PYRAMID_COARSE_EVIDENCE` the one switch that parts them: not named, then relative-contrast. The window is only read; what a fold writes goes to a folder of
this lane. 256 px are cut from each edge, as on the beetle.
SAME, first: the fold in the window's own recipe must give the window's own merge: `kept` of green in place, all cells together, to .001 in each bin of `t` (4 to 8, 8 to 16, 16 and more), and broad light within 1 in 100
at the 99th of 100 cells, by the colour that is most off. Else nothing is told and nothing more is folded for that animal. PLANTED, before any fold: the window's merge blurred by .3 px must miss the first, and its light
times 1.02 must miss the second.
THE SIX of cost.py, unchanged, with its two failing inputs first; 6b beside them, judging nothing; and line 6 at a step of depth and away from one, judging nothing.
THE VERDICT on an animal, by the green cells in place of `t` 16 and more: "helps" if 5 in 100 or more are better by .1 and lines 2, 3, 5 and 6 hold; "harms" if one of these four is missed, whatever is gained; else "no
difference that counts". Lines 1 and 4 are told. A missed line is not eased.
THREE PLACES, ONE VERDICT, the reader's words: "all three places of the scarab ..., none left out afterwards"; "the scarab's places are added, and each is told". My reading: the cells, points and grain energies of the
three are laid together as if they were one window, and the same limits are asked of that. Beside it stands each place's own verdict, and where a place says "harms" and the sum does not, both are said in one
sentence. If a place does not pass SAME, there is no verdict of the three. First the sum of one place alone must give that place's six again.
TWICE, by the reader's tenth section, C, before any count here was opened: the six again without the cells whose sharp shot may be a blurred glint with rings (rings.py), its failing inputs asked again too. The first count
judges. If the second gives another verdict, both are said in one sentence and the word is "not settled".
THE CHANGED CHECK, the reader's eleventh section. "The check was changed after two places had missed it and before any count was opened." SAME stands as it was: by it place 1 of the scarab alone is judged, told first and
never as "the scarab". Places 2 and 3 are folded with the rule only if they pass this, and the dragonfly is asked it too: `kept` to .001 in every bin and broad light within 1 in 100 at the 99th of the cells IN PLACE (both known
to hold at places 2 and 3 when this was written, and the first known to fail on the dragonfly); the same fold run twice parts by at most .1 in 100 at the 99th of ALL cells; line 2 read between the window's merge and the fold,
every quantile of a class that judges from .95 to 1.05 in energy; line 5 read so, halved and brought back together at most 1 in 10,000 (together: my reading). A miss keeps a place out for good, and then there is no
verdict on the scarab. Place 1 is asked it too, which undoes nothing. If place 1 and the three together differ, the word is "not settled".
Must be missed, and is asked first: light times 1.002 by the third, a tenth of a shot's noise energy by the fourth, a blur of 1.2 px by the fifth.
The coordinator's stricter word for the repeat: if any px differs, everything that folds stops.
A miss of line 6 by less than .2 in 100 is told as "missed, and by no more than about what two versions of the program differ by".
SAID BEFOREHAND: line 6 will probably be missed on both animals.
RECORDED with each fold: the room before it, by the PC's own measure, and the peak of memory of the engine and of this Python, asked five times a second and by Windows' own peak."""
import hashlib
import json
import os
import pathlib
import pickle
import re
import subprocess
import sys
import threading
import time

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import cost
import measure as m

RULE, KEPT, LIGHT, BINS = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, .001, .01, ((4, 8), (8, 16), (16, np.inf))
FLAG = pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag')


def room():
    said = subprocess.run(['pwsh', '-NoProfile', '-File', r'C:\strehl-scratch\impl\root\mem.ps1'], capture_output=True, text=True).stdout
    return float(re.search(r'room_gb=([\d.]+)', said)[1])


class Peak:
    """The most memory that the programs started here took: in use, and promised to them (which is what the room is counted by)."""

    def __enter__(self):
        import psutil
        self.me, self.of, self.done = psutil.Process(), {}, threading.Event()
        self.by = threading.Thread(target=self.look, daemon=True)
        self.by.start()
        return self

    def look(self):
        import psutil
        while not self.done.wait(.2):
            for p in self.me.children(recursive=True):
                try:
                    seen, was = p.memory_info(), self.of.get(p.pid, (0, 0, ''))
                    self.of[p.pid] = max(was[0], seen.peak_wset), max(was[1], seen.peak_pagefile), p.name()
                except psutil.Error:
                    pass

    def __exit__(self, *_):
        self.done.set()
        self.by.join()
        mine = self.me.memory_info()
        self.said = ', '.join(f'{name} {a / 2 ** 30:.2f} GB in use and {b / 2 ** 30:.2f} promised' for a, b, name in self.of.values()) + f'; this Python {mine.peak_wset / 2 ** 30:.2f} and {mine.peak_pagefile / 2 ** 30:.2f}'


def fold(folder, arm, to):
    from bench import Window, fold as folded, render
    to = pathlib.Path(to)
    assert arm in ('off', 'on') and not to.exists(), 'off or on, and a new file'
    store = pathlib.Path(os.environ['BENCH_STORE'])
    assert store.resolve() not in pathlib.Path(folder).resolve().parents, 'the kept windows are only read'
    w = Window(folder, store=store).wide
    (x, y, a, b), c = w._rect, cost.CUT
    assert x >= c and y >= c and x + a <= w._size[0] - c and y + b <= w._size[1] - c, 'the window touches the edge of the picture'
    w._place = [x + c, y + c, a - 2 * c, b - 2 * c]
    recipe = {k: v for k, v in w.recipe.items() if k not in RULE} | (RULE if arm == 'on' else {})
    asked, got = time.time(), None
    while got is None:
        with render.held(f'qf-colourplanes fold {arm}', need=14):
            if FLAG.exists():
                sys.exit('the quiet flag stands: nothing was started')
            free = room()
            if free >= 14:
                began = time.time()
                with Peak() as peak:
                    got = folded(w, recipe, filled_by=w.build)
                ended = time.time()
        if got is None:                                                         # its turn is given back while it waits for room
            time.sleep(30)
    program = hashlib.sha256(pathlib.Path(os.environ['BENCH_PROGRAM']).read_bytes()).hexdigest()
    with open(to, 'xb') as f:
        pickle.dump(dict(light=np.asarray(got.light, np.float32), recipe=recipe, program=program, place=list(w._place)), f, protocol=4)
    print(f'{arm}: {got.light.shape}, {len(w.numbers)} planes, recipe {json.dumps(recipe)}, the window\'s own {json.dumps(w.recipe)}; program {program[:16]}; waited {began - asked:.0f} s, folded in {ended - began:.0f} s')
    print(f'   room before it {free} GB; at the peak: {peak.said}')
    print('   the engine warned: ' + ('; '.join(got.warnings) if got.warnings else 'of nothing'))


def held_to(whole, v, d, name):
    """Do two merges of one window agree? The two limits of SAME."""
    a, b = cost.Merge(whole, d), cost.Merge(v, d)
    base, ok = d['place'] & d['inner'] & d['asked'], [True, True]
    for low, high in BINS:
        p = base & (d['best'] >= low) & (d['best'] < high)
        x, y = (float((q.kept * d['have'])[p].sum() / max(d['have'][p].sum(), 1e-9)) for q in (a, b))
        ok[0] &= abs(x - y) <= KEPT
        print(f'   {name}: kept at a t of {low} and more, {p.sum()} cells: {x:.4f} and {y:.4f}, apart {y - x:+.4f}')
    e = np.percentile(np.abs(b.broad / np.maximum(a.broad, 1e-3) - 1).max(2)[d['inner']], (50, 90, 99))
    ok[1] = bool(e[2] <= LIGHT)
    print(f'   {name}: broad light apart, any colour, at 50, 90, 99 of 100 cells: {(100 * e).round(3).tolist()} in 100; px that differ {(np.abs(v - whole) > 0).any(2).mean():.2%}, by {np.abs(v - whole).max():.3g} steps at most')
    return ok


def opened(folder, count, read):
    from bench import Window
    if not pathlib.Path(read).is_file():
        cost.reading(count, folder, read)
    w = Window(folder).wide
    return w, cost.given(count, read, cost.CUT)


def planted(folder, count, read):
    w, d = opened(folder, count, read)
    whole = np.array(w.whole, np.float32, order='C')
    a = held_to(whole, m.blur(whole, .3), d, 'blurred by .3 px')
    b = held_to(whole, whole * np.float32(1.02), d, 'light times 1.02')
    c = held_to(whole, whole, d, 'the same twice')
    good = not a[0] and not b[1] and c == [True, True]
    print('PLANTED: both are found, and the same twice passes' if good else 'PLANTED: THE CHECK CANNOT BE TRUSTED')
    sys.exit(0 if good else 3)


def same(folder, file, count, read):
    w, d = opened(folder, count, read)
    ok = held_to(np.array(w.whole, np.float32, order='C'), cost.folds(w, (file,))[0], d, 'the fold in the window\'s recipe')
    print('SAME: it is the window\'s merge' if all(ok) else 'STOP: it is not the window\'s merge, and nothing is told')
    sys.exit(0 if all(ok) else 3)


def where(folder, file, count, read):
    """ASKED AFTER two places of the scarab had stopped at SAME, and lifting no stop: where do the fold and the window's own merge part in broad light, and what would each line that counts broad light or detail read
    between these two merges of one recipe, where it should read nothing?"""
    w, d = opened(folder, count, read)
    whole = np.array(w.whole, np.float32, order='C')
    a, b = cost.Merge(whole, d), cost.Merge(cost.folds(w, (file,))[0], d)
    apart, inner, base = np.abs(b.broad / np.maximum(a.broad, 1e-3) - 1).max(2), d['inner'], d['place'] & d['inner'] & d['asked']
    light = a.broad[..., 1]
    for name, p in (('all inner cells, as the limit was asked', inner), ('cells in place, which line 6 asks', base), ('the others', inner & ~base)):
        if p.any():
            print(f'   {name}: {p.sum()}, apart at 50, 90, 99 and most {(100 * np.percentile(apart[p], (50, 90, 99, 100))).round(3).tolist()} in 100; over 1 in 100 {(apart[p] > LIGHT).sum()}; light {np.median(light[p]):.0f} steps')
    p = inner & (apart > LIGHT)
    if p.any():
        print(f'   the {p.sum()} cells over 1 in 100: light at 10, 50, 90 {np.percentile(light[p], (10, 50, 90)).round(1).tolist()} steps, apart by {np.percentile(np.abs(b.broad - a.broad).max(2)[p], (50, 90, 100)).round(2).tolist()} steps at 50, 90 and most; the fold brighter in {(b.broad.sum(2) > a.broad.sum(2))[p].sum()}')
    e = [np.abs(v.broad / np.maximum(d['broad'], 1e-3) - 1) >= .1 for v in (a, b)]
    n = max(int(base.sum()), 1)
    print(f'   line 6 between the two, which should be nothing: off in the fold alone {(e[1] & ~e[0])[base].any(1).sum()} ({(e[1] & ~e[0])[base].any(1).sum() / n:.3%}), off in the window alone {(e[0] & ~e[1])[base].any(1).sum()}; line 3 the same, better and worse by .1: {cost.worse(a, b, base & (d["best"] >= 16))}')


def light_of(file):
    return np.asarray(pickle.loads(pathlib.Path(file).read_bytes())['light'], np.float32)


def apart(a, b, here=None):
    e = np.abs(m.cells(m.blur(b, 8.)) / np.maximum(m.cells(m.blur(a, 8.)), 1e-3) - 1).max(2)
    return float(np.percentile(e if here is None else e[here], 99))


def twice(folder, one, two):
    a, b = light_of(one), light_of(two)
    differ = (a != b).any(2)
    print(f'THE SAME FOLD TWICE: px that differ {int(differ.sum())} of {differ.size}, by {np.abs(a - b).max():.3g} steps at most; broad light apart at the 99th of all cells {100 * apart(a, b):.4f} in 100')
    print('   the same pixels' if not differ.any() else 'STOP: one program does not agree with itself')
    sys.exit(3 if differ.any() else 0)


def between(a, b, d):
    """Lines 2 and 5 between two merges: (the least and the greatest quotient of a class that judges, small lights halved and brought back, of how many)."""
    flat, close, dark = (d['all'] < 4).all(2) & d['inner'], cost.near(~(d['all'] < 4).all(2), 2), m.cells(a.light[..., 1]) < 100
    got = []
    for here in (close & dark, close & ~dark, ~close & dark, ~close & ~dark):
        here = here & flat
        if here.sum() >= cost.MANY:
            got += [np.percentile(getattr(b, k)[here], (50, 99), axis=0) / np.percentile(getattr(a, k)[here], (50, 99), axis=0) for k in ('fine', 'coarse')]
    if not hasattr(b, 'high'):
        return (float(np.min(got)), float(np.max(got))), None
    size = [16 * v for v in d['best'].shape]
    s = np.s_[:size[0], :size[1]]
    stand = d['top'][s] & d['also'][s] & m.spread(d['place'] & d['inner'])[..., None]
    h0, h1 = a.high[s], b.high[s]
    seen = stand & (np.maximum(h0, h1) >= d['high'][s] / 4)
    return (float(np.min(got)), float(np.max(got))) if got else (1., 1.), (int((seen & (h1 < h0 / 2)).sum()), int((seen & (h0 < h1 / 2)).sum()), int(stand.sum()))


def changed(folder, file, again, count, read):
    w, d = opened(folder, count, read)
    whole = np.array(w.whole, np.float32, order='C')
    a = cost.Merge(whole, d)
    print('MUST BE MISSED')
    third = apart(whole, whole * np.float32(1.002)) > .001
    bent = m.steady(whole, *d['noise'])
    lot = np.random.default_rng(29)
    noisy = cost.Merge.__new__(cost.Merge)
    noisy.set(bent + np.sqrt(np.float32(.1)) * np.dstack([m.GRAIN[0][q] * m.grainy(lot, bent.shape[:2]) for q in range(3)]), d)
    q = between(a, noisy, d)[0]
    five = between(a, cost.Merge(m.blur(whole, 1.2), d), d)[1]
    fourth, fifth = q[0] < .95 or q[1] > 1.05, five[0] + five[1] > 1e-4 * five[2]
    print(f'   light times 1.002: {"missed" if third else "IT PASSES"}; a tenth of a shot\'s noise: {q[0]:.3f} to {q[1]:.3f}, {"missed" if fourth else "IT PASSES"}; a blur of 1.2 px: {five[0]} and {five[1]} of {five[2]}, {"missed" if fifth else "IT PASSES"}')
    if not (third and fourth and fifth):
        sys.exit('THE CHANGED CHECK CANNOT BE TRUSTED')
    del noisy, bent
    v = cost.folds(w, (file,))[0]
    first = held_to(whole, v, d, 'the fold')[0]
    b, base = cost.Merge(v, d), d['place'] & d['inner'] & d['asked']
    inside = float(np.percentile(np.abs(b.broad / np.maximum(a.broad, 1e-3) - 1).max(2)[base], 99))
    q, five = between(a, b, d)
    lines = {'kept to .001 in every bin': first, f'broad light in place at the 99th, 1 in 100: {100 * inside:.3f}': inside <= LIGHT,
             f'line 2 between the two, .95 to 1.05: {q[0]:.4f} to {q[1]:.4f}': .95 <= q[0] and q[1] <= 1.05,
             f'line 5 between the two, 1 in 10,000: halved {five[0]}, brought back {five[1]}, of {five[2]}': five[0] + five[1] <= 1e-4 * five[2]}
    if again == '-':
        print('   the same fold twice: NOT ASKED HERE')
    else:
        e = apart(light_of(file), light_of(again))
        lines[f'the same fold twice, .1 in 100 at the 99th of all cells: {100 * e:.4f}'] = e <= .001
    print('THE CHANGED CHECK')
    for name, ok in lines.items():
        print(f'   {name}: {"holds" if ok else "MISSED"}')
    good = all(lines.values())
    print('CHANGED: ' + ('it passes' if good and again != '-' else 'all that was asked holds, the repeat is still owed' if good else 'STOP: it stays out for good'))
    sys.exit(0 if good else 3)


def verdict(lines, n, up, down, of):
    missed = [k for k, (_, ok) in lines.items() if k[0] in '2356' and not ok]
    word = 'harms' if missed else 'helps' if up >= .05 * n else 'no difference that counts'
    print(f'\nTHE VERDICT, {of}: {word}. Of {n} green cells in place of t 16 and more, better by .1 {up} ({up / n:.2%}), worse {down} ({down / n:.2%}); missed of 2, 3, 5 and 6: {"; ".join(missed) or "none"}')
    return word


def together(*files):
    def six_of(of):
        said, some = [json.loads(str(z['said'])) for z in of], lambda k: np.concatenate([z[k] for z in of])
        have, best = some('have'), some('best')
        other = (some('second') * best).sum() / best.sum() / ((some('kept') * have).sum() / have.sum())
        near_, dark, worst = some('near'), some('dark'), 0.
        for name, here in (('near drawing, dark', near_ & dark), ('near drawing, lit', near_ & ~dark), ('away, dark', ~near_ & dark), ('away, lit', ~near_ & ~dark)):
            n = int(here.sum())
            if n < 2:
                continue
            for band in ('fine', 'coarse'):
                q = np.percentile(some(band + '1')[here], (50, 99), axis=0) / np.percentile(some(band + '0')[here], (50, 99), axis=0)
                worst = max(worst, float(q.max())) if n >= cost.MANY else worst
                if len(of) > 1:
                    print(f'   grain, {name}, {n} cells, {band}: red, green, blue at the median {q[0].round(2).tolist()}, at the 99th {q[1].round(2).tolist()}' + ('' if n >= cost.MANY else ', judges nothing'))
        add = lambda k: np.sum([s[k] for s in said], 0).tolist()
        (n, up, down), (m4, up4, down4), (less, points, more), (new, cells) = (add(k) for k in '3456')
        return {'1. a second shot: .7 or more': (float(other), bool(other >= .7)), '2. grain: 1.21 at most': (worst, worst <= 1.21),
                '3. worse: 1 in 100 at most, and a quarter of the better': ((n, up, down), down <= .01 * n and down <= up / 4),
                '4. faint texture beside a glint': ((m4, up4, down4), None if m4 < cost.MANY else down4 <= .01 * m4 and down4 <= up4),
                '5. small lights halved': ((less, points, more), less <= .001 * points and less < more), '6. broad light off by the rule alone': ((new, cells), new <= .001 * cells)}, (n, up, down)
    of = [np.load(f) for f in files]
    for f, z in zip(files, of):
        got, said = six_of([z])[0], json.loads(str(z['said']))
        apart = [k for k in '1256' if not np.allclose(np.ravel(got[next(q for q in got if q[0] == k)][0])[:2], np.ravel(said['lines'][k])[:2], rtol=1e-4)]
        print(f'{pathlib.Path(f).stem} by itself: ' + ('its six again' if not apart else f'NOT ITS OWN SIX, lines {apart}'))
        if apart:
            sys.exit('the sum cannot be trusted: nothing is told')
    lines, (n, up, down) = six_of(of)
    print('\nTHE SIX, all places together')
    for name, (what, ok) in lines.items():
        print(f'   {name}: {np.round(what, 4).tolist()}: {"no verdict" if ok is None else "holds" if ok else "MISSED"}')
    verdict(lines, n, up, down, 'all places together')


def counted(off, on, d, w, read, sharp, e0, e1, parts, what):
    """The six lines and the verdict over the cells of `d`."""
    import broad
    base = d['place'] & d['inner'] & d['asked']
    lines = cost.lines_of(off, on, d, w, read)
    step = broad.at_step(sharp, d['asked'] & d['place'])
    b0, b1 = np.abs(e0) >= broad.OFF, np.abs(e1) >= broad.OFF
    for name, p in (('at a step of depth', base & step), ('away from one', base & ~step)):
        new, gone, n = (b1 & ~b0).any(2) & p, (b0 & ~b1).any(2) & p, max(int(p.sum()), 1)
        print(f'   line 6 {name}: {p.sum()} cells, off with the rule alone {new.sum()} ({new.sum() / n:.2%}), off without it alone {gone.sum()} ({gone.sum() / n:.2%})')
    n, up, down = cost.worse(off, on, base & (d['best'] >= 16))
    word = verdict(lines, n, up, down, what)
    strong, some = base & (d['best'] >= 16), (d['all'] < 4).all(2) & d['inner']
    its = {k[0]: np.ravel(v).tolist() for k, (v, _) in lines.items()}
    said = {'3': [n, up, down], **{k: its[k] for k in '456'}, 'lines': its}
    np.savez(parts, said=json.dumps(said), have=d['have'][strong], best=d['best'][strong], kept=(on.kept - off.kept)[strong], second=(on.second - off.second)[strong],
             near=cost.near(~(d['all'] < 4).all(2), 2)[some], dark=(m.cells(off.light[..., 1]) < 100)[some], fine0=off.fine[some], fine1=on.fine[some], coarse0=off.coarse[some], coarse1=on.coarse[some])
    return word


def six(folder, without, with_rule, count, read, to, tops, parts, parts2):
    import broad
    w, d = opened(folder, count, read)
    if not pathlib.Path(to).is_file():
        broad.more(count, w, to)
    off, on = (cost.Merge(v, d) for v in cost.folds(w, (without, with_rule)))
    with np.load(to) as z:
        broad2 = z['broad2']
    base = d['place'] & d['inner'] & d['asked']
    e0, e1, _ = broad.sixth(off, on, d, broad2, base)
    print()
    with np.load(count) as z:
        sharp = z['sharp'][..., 1].astype(int)
    first = counted(off, on, d, w, read, sharp, e0, e1, parts, 'this place')
    print('\n' + '=' * 60 + '\nTHE SECOND COUNT, without the cells whose sharp shot may be a blurred glint')
    import rings
    with np.load(tops) as z:
        out = rings.ringed(z['high'], sharp)
    print(f'   out: {(out & base).sum()} of {base.sum()} cells in place, {(out & base & (d["best"] >= 16)).sum()} of {(base & (d["best"] >= 16)).sum()} of t 16 and more')
    second = counted(off, on, d | dict(inner=d['inner'] & ~out), w, pathlib.Path(read).with_suffix('.second.npz'), sharp, e0, e1, parts2, 'this place, second count')
    print(f'\nBOTH COUNTS: {first}; {second}: ' + (first if first == second else 'NOT SETTLED'))


if __name__ == '__main__':
    dict(planted=planted, fold=fold, same=same, where=where, twice=twice, changed=changed, six=six, together=together)[sys.argv[1]](*sys.argv[2:])
