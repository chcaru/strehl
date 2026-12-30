"""The reader's own removals on the cures of the round: mine.py COPY"""
import pathlib, re, subprocess, sys
src = pathlib.Path(sys.argv[1], 'experiments/agent-toolbox-build/near/removals-4.py').read_text('utf-8')
head, tail = src[:src.index('some = [')], src[src.index('green = []'):]
LAID, HOLD, GIVE, SMALL = ['WhatARowLaid'], ['AFinishThatCutsAtBlack', 'AToneThatIsOfTheMerge', 'ThroughAFinish'], ['OnePixel', 'WhatAMendTakes'], ['OnePixel', 'WhatFell']
some = [
    ('several lights hold every row after them', 'through', '            q[3] = False\n', '            pass\n', LAID),
    ('a file of another row with the same name is taken for it', 'through', "row in ('', q)", 'True', LAID),
    ('a fill that nobody can read is not named for the fill after it', 'through', "dark.append([r['name'], gave, not full and all(", "dark.append([r['name'], gave, True or all(", LAID),
    ('what a fill laid on px of the tone too is let go', 'through', '                by[on][laid] = len(names) - 1\n', '                by[on][laid & ~toned[on]] = len(names) - 1\n', LAID + HOLD),
    ('what through gave is refused as a cut file', '__init__', " and not hasattr(what, 'codes')", '', GIVE + HOLD),
    ('the turn of the photograph is forgotten', '__init__', 'tuple(w._size[::-1] if w.turn % 2 else w._size), a.a.shape', 'tuple(w._size), a.a.shape', GIVE),
    ('a picture in which nothing is laid says that it holds', 'through', 'return own & bool(self._parts and not self._freed)', 'return own & (not self._freed)', HOLD),
    ('held px are counted over the square and not over the place', 'nearer', '(p.held_in(there) & part[at])', '(p.held_in(there))', HOLD),
    ('stumps count px that another mend covers', 'through', '& ~mine[r, c]', '', HOLD),
]
exec(compile(head + tail, 'removals', 'exec'))
