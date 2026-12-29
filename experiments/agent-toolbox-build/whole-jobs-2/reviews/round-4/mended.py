"""The mends that the review asks for, in a copy: are they enough, and does the set still pass?"""
import pathlib, shutil, sys
W, C = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs4'), pathlib.Path(sys.argv[1])
for d in ('scripts', 'shelf', 'studies', 'experiments/agent-toolbox-build/whole-jobs-2', 'experiments/agent-toolbox-build/find', 'crates/strehl-cli/src'):
    shutil.copytree(W / d, C / d, ignore=shutil.ignore_patterns('__pycache__'), dirs_exist_ok=True)
shutil.copyfile(W / 'experiments/agent-toolbox-build/with-a-program.py', C / 'experiments/agent-toolbox-build/with-a-program.py')
D, L, I, X = 'scripts/bench/render.py', 'scripts/bench/whole.py', 'scripts/bench/__init__.py', 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py'
for f, a, b in (
    (D, "work, before = pathlib.Path(seen.pop('work')), seen.pop('before')", "work, before = home() / 'work' / part.name, seen.pop('before')"),
    (D, "'label': label, 'work': str(work), 'before': before", "'label': label, 'before': before"),
    (D, "    place, handed = out / label / name, given.asked(settings_of)\n", "    place, handed = out / label / name, given.asked(settings_of)\n    _open(closed.refuse, place)\n"),
    (D, "    if stack:\n        _open(reads.places)\n", "    if stack:\n        _open(reads.places)\n        words = [str(c) for c in command[2:]]\n        for option, value in zip(words, words[1:]):\n"
        "            if 'Path' in options().get(option, ''):\n                _open(closed.refuse, value)\n        for value in (env or {}).values():\n            if re.search(r'[\\\\/]', value):\n                _open(closed.refuse, value)\n"),
    (I, "    _closed.folder(store)\n    _closed.switches(switches)\n", "    _reads.apart(store, 'store=')\n    _closed.switches(switches)\n"),
    (L, "        with contextlib.suppress(OSError, MemoryError):\n            folders[0].mkdir(", "        with contextlib.suppress(OSError, MemoryError, closed.Closed):\n            apart(folders[0], 'the folder of the measured runs')\n            folders[0].mkdir("),
    (X, "(store / 'home').mkdir(parents=True, exist_ok=True)\n", "whole.places()\n(store / 'home').mkdir(parents=True, exist_ok=True)\n")):
    s = (C / f).read_text('utf-8'); assert s.count(a) == 1, (f, a, s.count(a)); (C / f).write_text(s.replace(a, b), 'utf-8', newline='\n')
