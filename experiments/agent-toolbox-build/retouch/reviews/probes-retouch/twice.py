"""The bound that the author raised: test_a_leg_that_was_turned_goes_on_from_there asked for under 10 wrong px, gave 10, and asks for under 15 now. How many wrong px do two turns leave beside ONE turn to the same place, and beside two turns with the hidden part forgotten?
The lane's own animal, its own count (`off`) and its own turns, round its own one pair: first by one of -35, -20, 20, 35 degrees and then to one of -30, -12, 12, 30, 35, every pair but equal ones. Fixed before the first run: a bound is right if it holds what one turn gives by itself and stops the picture with the mend taken out.
Three arms: once; twice; twice with `place = lies`, the author's own way to take the mend out."""
import contextlib
import importlib.util
import io
import sys

import made as M
import numpy as np

spec = importlib.util.spec_from_file_location('T', M.ROOT / 'scripts/test-bench-retouch.py')
T = sys.modules['T'] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
RT, good = T.RT, (M.ROOT / 'scripts/bench/retouch.py').read_text('utf-8')
OLD, NEW = '    place = whole if others else lies', '    place = lies'
assert good.count(OLD) == 1


def text(mended):
    sys.modules['bench.help'].CALLS.pop('retouch', None)
    exec(compile(good if mended else good.replace(OLD, NEW), RT.__file__, 'exec'), RT.__dict__)
    T.retouch = T.bench.retouch = RT.__dict__['retouch']


C = T.Moves
C.setUpClass()
t = C('test_a_leg_that_was_turned_goes_on_from_there')
file, body = t.under()
rows = []
for a in (-35, -20, 20, 35):
    for b in (-30, -12, 12, 30, 35):
        if a == b:
            continue
        row = [a, b]
        for mended, turns in ((True, (b,)), (True, (a, b)), (False, (a, b))):
            text(mended)
            r = file
            for d in turns:
                r = T.sure(r, body['leg'], joints=t.round_the_root(d), out=t.out(), why='turned')
            row.append(t.off(t.read(r), t.round_the_root(b)))
        rows.append(row)
        print('first %+d, then to %+d: once %d, twice %d, twice with the mend out %d' % tuple(row), flush=True)
v = np.array(rows)
for k, w in ((2, 'once'), (3, 'twice'), (4, 'twice, mend out')):
    print(f'{w}: {v[:, k].min()} to {v[:, k].max()}, median {np.median(v[:, k]):g}; 10 and over at {int((v[:, k] >= 10).sum())} of {len(v)}, 15 and over at {int((v[:, k] >= 15).sum())}')
print('twice less once:', sorted((v[:, 3] - v[:, 2]).tolist()), '; mend out less once:', sorted((v[:, 4] - v[:, 2]).tolist()))
C.tearDownClass()
