"""Takes one clause after another out of the lane's code and asks the lane's own set whether it goes red. In a worktree of the reader's own, and every file is put back.

    python clauses.py WORKTREE [the numbers to try]        BENCH_PROGRAM and BENCH_STORE set; one run of a set at a time

A clause that no test misses is named. It is asked of the tests that should know first, and of the whole set only where they stay green."""
import ctypes
import os
import pathlib
import re
import subprocess
import sys
import time

import psutil

top = pathlib.Path(sys.argv[1])
FLAG = pathlib.Path(os.environ['BENCH_LOCKS']) / 'quiet.flag'
A, B = 'arrays.py', '__init__.py'
CUTS = [
    ('a list whose mark was taken out is refused', A, "    if mark is None and (any(signs)", "    if False and (any(signs)", 'Mark'),
    ('a list that names no shots is named', A, "    return [] if named or shots is NAMELESS else [", "    return [] if True else [", 'Mark'),
    ('finish: the mark first', 'finish.py', "        marks = [*getattr(w, 'marks', ()), *marks]\n", "", 'Engine'),
    ('develop: the record says it', 'develop.py', "                _say_origin(part, self.S)\n", "", 'Engine'),
    ('the store is looked at', A, "    _where(store)\n", "", 'Refusals'),
    ('and once more when the folder is named', A, "            closed.folder(folder) ", "            # ", 'Refusals'),
    ('half-stacks only where all is one piece', A, "'halves': int(pieces or n) >= n,", "'halves': True,", 'Engine'),
    ('the limits from noise that is moved', A, "    if laid.rows is None:\n        typical", "    if True:\n        typical", 'Placed'),
    ('the same plane twice', A, "(same := [p['sha256'] for p in seen].index(seen[-1]['sha256'])) < k", "(same := 0) and False", 'Refusals'),
    ('through: the mark of the window', 'through.py', "            marks += getattr(w, 'marks', ())\n", "", None),
    ('a page: the mark of a source', 'laid.py', "        self.said += f' ({\", \".join(origin)})' * bool(origin)", "        #", 'Engine'),
    ('the blind judge: the words of its counts', 'judge.py', "        out += [f'What is called a single shot here is none: {m}.' for m in self.origin]\n", "", None),
    ('a row of renders', 'renders.py', "        if origin:\n", "        if False:\n", 'Engine'),
    ('replay: what its light says', 'replay.py', "        self._source += ''.join(f', of {m}' for m in getattr(w, 'marks', ()))\n", "", None),
    ('a merge: what it was folded from', B, "    if its:\n        return f', of", "    if False:\n        return f', of", 'Mark'),
    ('the warning on detail in one colour', A, "    if not lost or lost < .01 * some:", "    if True:", 'Colours'),
    ('room before each plane', A, "                room.before(k)\n", "", 'Refusals'),
    ('a pair of which one moved', A, "    _lie_on(*green)\n", "", 'Noise'),
    ('lost at the grid on any window', 'lost.py', "        if shots is not None and not shots:\n            raise ValueError('at=", "        if not shots:\n            raise ValueError('at=", 'Engine'),
    ('a variance follows the measure of the light', A, "(v * self.scale ** 2).astype(F)", "v.astype(F)", None),
    ('the variance is that of the greens', A, "v = v[..., 1] if v.ndim == 3 and v.shape[2] == 3 else v", "v = v[..., 0] if v.ndim == 3 and v.shape[2] == 3 else v", None),
    ('it stands as its arrays do', A, "return turn if turn is not None else 0 if _mark_in(folder) else 1", "return turn if turn is not None else 1", None),
    ('no finish of under seven', 'finish.py', "    _arrays.finished(w)\n", "", 'Mark'),
    ('a program that was changed makes another stack', A, " | {'build': closed.sha(program)}", " | {'build': 'one'}", None),
    ('the noise of colour stands in the list', A, " | ({'noise': of_noise.line} if of_noise.line else {})", "", None),
    ('the shares of a pair go into the list', A, "else [[float(F(v)) for v in of_noise.share]] * n if of_noise.share else", "else", None),
]


def room():
    """GB that can still be promised, and that are free: the less of the two."""
    class Info(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong), *((n, ctypes.c_size_t) for n in 'total limit peak physical free cache kernel paged nonpaged page'.split()), *((n, ctypes.c_ulong) for n in 'hpt')]
    i = Info()
    i.cb = ctypes.sizeof(i)
    ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(i), i.cb)
    return min((i.limit - i.total) * i.page / 2 ** 30, psutil.virtual_memory().available / 2 ** 30)


def run(which):
    while FLAG.exists() or room() < 14:
        time.sleep(30)
    done = subprocess.run([sys.executable, '-B', str(top / 'scripts/test-bench-arrays.py'), *([which] if which else [])], capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=top)
    names = sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)', done.stderr, re.M)) - {'tearDownClass'})
    ran = re.search(r'Ran (\d+) tests', done.stderr)
    return names, int(ran[1]) if ran else 0


for n, (name, file, old, new, which) in enumerate(CUTS):
    if sys.argv[2:] and str(n) not in sys.argv[2:]:
        continue
    path = top / 'scripts/bench' / file
    was = path.read_bytes()
    text = was.decode('utf-8').replace('\r\n', '\n')
    if text.count(old) != 1:
        print(f'{n:2d} {name}: the clause stands {text.count(old)} times, not tried', flush=True)
        continue
    try:
        path.write_bytes(text.replace(old, new).encode())
        red, ran = run(which)
        if not red and which:
            red, ran = run(None)
    finally:
        path.write_bytes(was)
    print(f'{n:2d} {name}: ' + (f'RED, {", ".join(red)}' if red else f'NO TEST MISSES IT, {ran} ran'), flush=True)
