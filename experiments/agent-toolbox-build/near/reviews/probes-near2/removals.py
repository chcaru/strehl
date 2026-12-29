"""Each mend of the round taken out of a copy, one at a time: does the near set turn red? python -B removals.py COPY   (COPY: a folder with scripts, finishes, shelf, studies and the register of switches)"""
import pathlib
import re
import subprocess
import sys
top = pathlib.Path(sys.argv[1])
GUARDED = r"import sys, runpy, pathlib; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5); sys.argv = sys.argv[1:]; sys.path.insert(0, str(pathlib.Path(sys.argv[0]).parent)); runpy.run_path(sys.argv[0], run_name='__main__')"
OF = {'near': ['WhatAMendTakes', 'Everywhere', 'ThroughAFinish.test_a_mend_is_laid_by_the_mask_that_it_used'], 'grid': ['Everywhere', 'ManyShots'], 'through': ['ThroughAFinish'], 'nearer': ['WhichIsNearer'],
      'fallen': ['WhatFell'], 'pace': ['ThroughAFinish'], 'windows': ['ThroughAFinish'], 'sheet': ['ThroughAFinish']}      # the classes that a file is tested by: the whole set takes a minute and a half each time
some = [
    ('nothing removed', 'near', '', ''),
    ('a light of another depth is not given back', 'near', '        spared += mine\n', '        break\n'),
    ('a ring in the place of a glint counts as a thing', 'near', ' and now[round_].max() <= max(high, had[round_].max())', ''),
    ('no place says cut', 'near', "    return ', '.join(f'{SIDES[q]} {100 * v:.0f} %' for v, q in out)", "    return ''"),
    ('a place may not end past its r', 'near', "room = ROOM if hasattr(inside, 'spared') else 0", 'room = 0'),
    ('a part of .near is taken as circles', 'near', '    if isinstance(inside, Near) or isinstance(inside, (list, tuple)) and any(isinstance(q, Near) for q in inside):', '    if False:'),
    ('no place is doubtful', 'grid', '"a disc\'s rim" if c[k, 5] < SOFT else \'\'', "''"),
    ('what is kept does not hang on the place, the turn or the cell', 'grid', "repr((list(w._place), w.turn, cell)).encode()", "b''"),
    ('what is kept does not hang on the code', 'grid', "code = hashlib.sha256(", "code = 'same' or hashlib.sha256("),
    ('a bare shot is laid without a word', 'through', "                if not bare:                                                    # it lacks", "                if False:                                                    # it lacks"),
    ('files writes over', 'through', '        if taken:\n', '        if False:\n'),
    ('finished pictures are held against bare shots', 'nearer', '    if not a.light and sharp is None:', '    if False:'),
    ('it is never blind', 'nearer', '[k for k, (n, of) in self.controls.items() if n >= SOME and n > PASS * of]', '[]'),
    ('a named plane is taken', 'nearer', '        if not isinstance(q, near.Near) and len(q) != 3:', '        if False:'),
    ('without merges something is called false', 'fallen', 'held = 2 if one.light else 1, one.light or self._merges is not None', 'held = 2 if one.light else 1, True'),
    ('what a plane shows may be false', 'fallen', ' and (fell or not shown):', ':'),
    ('two merges of another place', 'fallen', "if a.dtype.kind == 'f':\n            if w is None or a.shape[:2] != w.shape:", "if a.dtype.kind == 'f':\n            if w is None:"),
    ('nobody speaks when a row stands still', 'pace', '            elif now - since >= wait:', '            elif False:'),
    ('windows waits without a word', 'windows', "    if animal is None and root is not None and (root / 'quiet.flag').exists():", '    if False:'),
    ('a sheet calls a file a picture of Develop', 'sheet', 'return side, HELD if file else SEEN,', 'return side, SEEN,'),
]
WHOLE = 'whole' in sys.argv                                  # those that a class or two left green, asked of the whole set and of `lost`'s own
if WHOLE:
    left = ('a ring in', 'what is kept', 'two merges', 'a sheet calls', 'without merges')
    some = [q for q in some if q[0].startswith(left)]
    some = [(a, b, c.replace('held = 2 if one.light else 1, one.light or self._merges is not None', 'one.light or self._merges is not None'), 'True' if a.startswith('without') else d) for a, b, c, d in some]
for what, file, was, now in some:
    p = top / 'scripts/bench' / f'{file}.py'
    text = p.read_text('utf-8')
    if was and text.count(was) != 1:
        print(f'{what}: {text.count(was)} times in {file}.py, not tried', flush=True)
        continue
    try:
        if was:
            p.write_text(text.replace(was, now), 'utf-8', newline='\n')
        said = ''
        for name in ('near', 'lost') if WHOLE else ('near',):
            said += subprocess.run([sys.executable, '-B', '-c', GUARDED, str(top / f'scripts/test-bench-{name}.py'), *(OF[file] if was and not WHOLE else [])], capture_output=True, text=True,
                                   encoding='utf-8', errors='replace', cwd=top).stderr
    finally:
        p.write_text(text, 'utf-8', newline='\n')
    red = re.findall(r'^(?:FAIL|ERROR): (\S+)', said, re.M)
    print(f'{what}: {"RED" if red else "GREEN"} {len(set(red))} {sorted(set(red))[:3]} {re.findall(r"^Ran .*", said, re.M)}', flush=True)
