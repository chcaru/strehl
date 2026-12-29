"""Each refusal and each clause of the fourth round's rules taken out of a copy, one at a time: does the near set turn red? python -B removals-4.py COPY [the first words of some]

COPY: a folder with scripts, finishes, shelf, studies and the register of switches, as for the reader's own reviews/probes-near2/removals.py, whose nineteen are asked by that file."""
import pathlib
import re
import subprocess
import sys
top = pathlib.Path(sys.argv[1])
GUARDED = r"import sys, runpy, pathlib; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5); sys.argv = sys.argv[1:]; sys.path.insert(0, str(pathlib.Path(sys.argv[0]).parent)); runpy.run_path(sys.argv[0], run_name='__main__')"
PLACE, SMALL, GIVE, HOLD = ['LightOfAnotherPlace', 'ThroughAFinish.test_light_of_another_place_is_not_laid'], ['OnePixel', 'WhatFell'], ['OnePixel', 'WhatAMendTakes'], ['AFinishThatCutsAtBlack', 'AToneThatIsOfTheMerge', 'ThroughAFinish']
LAID = ['WhatARowLaid']
some = [
    ('nothing removed', 'near', '', '', PLACE + SMALL + GIVE),
    ('lay takes light of another place', 'through', '                _same_place(w, known)\n', '                pass\n', PLACE),
    ('fallen takes light of another place', 'fallen', '                _same_place(w, what) ', '                pass ', PLACE),
    ('nearer takes a mend of another place', 'nearer', '        _same_place(windows[0], inside)\n', '        pass\n', PLACE),
    ('sharpest lays shots into light of another place', 'sharpest', '        _same_place(w, into)\n', '', PLACE),
    ('the shots of many places forget theirs', 'sharpest', '        self._place_of = _whose(w)\n', '', PLACE),
    ('the places of a mend forget theirs', 'near', '    a.near._place_of = a._place_of\n', '', PLACE),
    ('the refusal does not name where the light begins', '__init__', "it begins at {(int(x), int(y))} and is", 'it is', PLACE),
    ('a px of a broad light is asked too', 'points', '[:, None]).sum(1) <= wide)', '[:, None]).sum(1) <= 99)', SMALL),
    ('two px alike are two lights', 'points', '            if not any(a == i[k] and b == j[k] - 1', '            if True or not any(a == i[k] and b == j[k] - 1', SMALL),
    ('a ring whose glint is sharp now is clear', 'points', 'bool(after[r].max() <= 1.1 * before[r].max())', 'True', SMALL + GIVE),
    ('a light of one px that is grain is a thing', 'points', 'if v >= OVER * grain[k] and', 'if', SMALL + GIVE),
    ('one plane alone is enough', 'points', 'max(tips[max(k - 1, 0):k].max(initial=0), tips[k + 1:k + 2].max(initial=0)) >= SHOWS * v', 'True', SMALL + GIVE),
    ('what is sharp at every depth is a thing', 'points', ' and all(tips[q] < NEARLY * v for q in (k - FAR, k + FAR) if 0 <= q < n)', '', SMALL + GIVE),
    ('a plane nearer to the smear speaks for the light', 'fallen', ' and (not held or tips[k] >= (tip1 + tip2) / 2)', '', SMALL),
    ('a light of another depth at the px speaks for it', 'fallen', ' and stands and abs(stands[0] - k) <= points.AGREE', '', SMALL),
    ('a speck of another depth at the px comes back', 'near', 'if k is None or abs(told[0] - k) > points.AGREE or not .7 < tips[k] / tip1 < 1.5:', 'if k is None:', GIVE),
    ('the mean alone calls a hit real', 'fallen', 'says in (REAL, TRUE) and k is None and not itself or ', '', SMALL),
    ('the mean alone calls a small light blur', 'fallen', ' or says == BLUR and tips.max() >= points.HAS * tip1', '', SMALL),
    ('a small light is real by another colour beside it', 'fallen', ' and not p.small and p.after', ' and p.after', SMALL),
    ('a small light that no plane has is open', 'fallen', 'elif says == OPEN and held and', 'elif False and', SMALL),
    ('its heights are of the mean', 'fallen', 'c, has, lacks, 0, 0., one, True))', 'c, has / 3, lacks / 3, 0, 0., one, True))', SMALL),
    ('without merges something is called false', 'fallen', 'one.light or self._merges is not None\n', 'True\n', ['WhatFell', 'OnePixel']),     # one of the reader's nineteen, whose line reads differently now
    ('rule C does not ask the old light', 'points', 'return new < share * old and new < share * shot', 'return new < share * shot', GIVE),
    ('rule C does not ask the shot', 'points', 'return new < share * old and new < share * shot', 'return new < share * old', GIVE),
    ('a speck comes back though it is not all but gone', 'points', 'new < GONE * min(old, shot)', 'new < .95 * min(old, shot)', GIVE),
    ('a speck comes back though its shot is dimmer', 'points', 'new < GONE * min(old, shot)', 'new < GONE * old', GIVE),
    ('a speck comes back though its shot has none', 'points', 'min(old, shot) > 0 and new', 'new', GIVE),
    ('a speck comes back when only its ring came up', 'points', ' and went >= GONE * (old - new)', '', GIVE),
    ('a broad light is judged as a speck', 'points', 'narrow(old) and gone(', 'gone(', GIVE),
    ('no speck comes back', 'near', '        if k is not None and points.gone(', '        if False and points.gone(', GIVE),
    ('a speck that the next plane has blurred does not come back', 'near', 'k = told[0] if speck and', 'k = told[0] if False and', GIVE),
    ('a ring in the place of a glint comes back as a speck', 'near', 'points.holds(tips, grain) if speck and speck[5] and told else None', 'points.holds(tips, grain) if speck and told else None', GIVE),
    ('the finished picture is not asked', 'near', '        if finished is not None:\n', '        if False:\n', GIVE),
    ('the steps are asked by the share of the root', 'near', 'points.KEEPS if finished is not None else points.ROOT_KEEPS', 'points.ROOT_KEEPS', GIVE),
    ('the root is asked by the share of steps', 'near', 'points.KEEPS if finished is not None else points.ROOT_KEEPS', 'points.KEEPS', GIVE),
    ('the print does not say the scale', 'near', "'in steps read off the finished picture that you gave' if by_steps else", "'' if by_steps else", GIVE),
    ('a finished picture may cover a part', '__init__', '    if a.light or x < x0 or', '    if False and x < x0 or', GIVE),
    ('a px that was only cut at black is held', 'through', ' & ~((a < 0) & (b == 0))', '', HOLD),
    ('a tone of the merge is held', 'through', '    own &= True if places is None else places\n', '', HOLD),
    ('every tone gives way', 'through', "for n in r['gives']], made.BELONGS in r", "for n in r['gives']], 'toned' in r.get('mark', '')", HOLD),
    ('a store from before a row said so is kept', 'through', " or json.loads(told.read_text('utf-8')).get('tones of the merge', []) != _of_the_merge(f)", '', HOLD),
    ('a hand may say that its tone is of the merge', 'remake', " or 'rule' not in r.get('kind', [])", '', HOLD),
    ('the word of a row makes it another finish', 'remake', ' if k != BELONGS}', '}', HOLD),
    ('freed holds as before', 'through', ' & (not freed)', '', HOLD),
    ('the cards of a judge show the held shot', 'judge', ', freed=True)', ')', HOLD),
    ('the freed picture does not say so', 'through', '            marks.append(FREED)\n', '', HOLD),
    ('the next mend over a patch does not count', 'through', ' & ~mine[r, c]', '', HOLD),
    ('the print names no mend with held px', 'through', '        if self.drawn:\n            some', '        if False:\n            some', HOLD),
    ('the print names no stump', 'through', '        if self.stumps:\n', '        if False:\n', HOLD),
    ('a row that is left out ends the run', 'through', ' and (work / n).is_file()', '', HOLD),
    ('finished= is taken without a mend', '__init__', "    if finished is not None:\n        raise", '    if False:\n        raise', GIVE),
    ('a cut file is read from the corner on', '__init__', '    if not a.light and not isinstance(what, tuple) and', '    if False and', GIVE),
    ('a row that nobody can read is let go with the next', 'through', 'rule and not mixed)', 'rule)', LAID),
    ('such a row before the look is let go', 'through', '    if dark and end != last:', '    if False:', LAID),
    ('every row that nobody can read holds the next one', 'through', 'if q[3] or of(r, q[1]) or', 'if True or', LAID),
    ('several lights are not told from none', 'through', 'if q[3] or of(r, q[1]) or', 'if of(r, q[1]) or', LAID),
    ('what a row between them made of it is forgotten', 'through', 'q[1] += gave if of(r, q[1]) else []', 'pass', LAID),
    ('it is not asked which light a rule began from', 'through', " or last not in (None, *map(made._file, r['reads']))", '', LAID),
    ('an outline is named for the fill inside it', 'through', ' for q in mixed if rule or not q[2]]', ' for q in mixed]', LAID),
    ('a speck of 13 px comes back by its height', 'points', 'BROAD = 9 ', 'BROAD = 14 ', GIVE),
    ('the height in the plane is of another measure', 'fallen', 'tips[k] if small else stands[1]', 'tips[k]', SMALL),
    ('nearer does not say that the finish held a place', 'nearer', ' if kept and kept >= HELD *', ' if False and kept >= HELD *', HOLD),
    ('nearer does not ask the shot what it held', 'nearer', 'for p in (new, sharp) if', 'for p in (new,) if', HOLD),
    ('some held px are enough for nearer', 'nearer', 'HELD = .9 ', 'HELD = .1 ', HOLD),
    ('a freed picture says that it holds', 'through', 'self._parts and not self._freed)', 'self._parts)', HOLD),
    ('the single shot is not freed', 'sharpest', 'bare=True, freed=freed)', 'bare=True)', HOLD),
]
if sys.argv[2:]:
    some = [q for q in some if q[0].startswith(tuple(sys.argv[2:]))]
green = []
for what, file, was, now, by in some:
    p = top / 'scripts/bench' / f'{file}.py'
    text = p.read_text('utf-8')
    if was and text.count(was) != 1:
        print(f'{what}: {text.count(was)} times in {file}.py, not tried', flush=True)
        green.append(what)
        continue
    try:
        if was:
            p.write_text(text.replace(was, now), 'utf-8', newline='\n')
        said = subprocess.run([sys.executable, '-B', '-c', GUARDED, str(top / 'scripts/test-bench-near.py'), *by], capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=top).stderr
    finally:
        p.write_text(text, 'utf-8', newline='\n')
    red = sorted(set(re.findall(r'^(?:FAIL|ERROR): (\S+)', said, re.M)))
    if was and not red:
        green.append(what)
    print(f'{what}: {"RED" if red else "GREEN"} {len(red)} {red[:3]} {re.findall(r"^Ran .*", said, re.M)}', flush=True)
print('green or not tried:', green)
