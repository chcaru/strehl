"""Do the lane's checks fail when a guard is taken out? One fault at a time, in a copy without crates/.

    python -B planted.py SCRATCH
"""
import pathlib
import re
import shutil
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
T = pathlib.Path(sys.argv[1]).resolve() / 'planted'
FAULTS = [
    ('nothing', 'scripts/bench/shelf.py', '', ''),
    ('a | is let through', 'scripts/bench/shelf.py', "if '|' in words:", "if '|' in words and False:"),
    ('a stranger is let in', 'scripts/bench/shelf.py', 'else (self.name, _print_of(text)) in read()', 'else True'),
    ('rows are not held', 'scripts/bench/shelf.py', "for r in rows:\n        out +=", "for r in []:\n        out +="),
    ('one voice puts a tool down', 'scripts/bench/shelf.py', 'if crops or len(who[k]) > 1:', 'if True:'),
    ('names are not looked for', 'scripts/bench/loosen.py', "got += [('name'", "got += [] and [('name'"),
    ('fold reads the index', 'scripts/bench/__init__.py', 'import numpy as np\n',
     "import numpy as np\n\ndef _peek():\n    return open(pathlib.Path(__file__).resolve().parents[2] / 'shelf/index.txt').read()\n"),
    ('any text is taken for the signed one', 'scripts/bench/shelf.py', '(self.name, _print_of(text)) in read()', 'self.name in {n for n, _ in read()}'),
    ('an author signs his own', 'scripts/bench/shelf.py', 'if who == e.author:', 'if False:'),
    ('put holds nothing side by side', 'scripts/bench/shelf.py', "    for k, light in enumerate(_patches()):\n", "    return ''\n    for k, light in enumerate(_patches()):\n"),
    ('faulty cards are not left out', 'scripts/bench/shelf.py', "file.startswith('/') or '..' in file.split('/')", 'False'),
]
for title, file, old, new in FAULTS:
    shutil.rmtree(T, ignore_errors=True)
    for d in ('scripts', 'shelf'):
        shutil.copytree(REPO / d, T / d, ignore=shutil.ignore_patterns('__pycache__'))
    f = T / file
    text = f.read_text('utf-8')
    assert old in text, title
    text = text.replace(old, new, 1) if old else text
    if title.startswith('fold reads'):
        text = re.sub(r'(?ms)^(def fold\(.*?\):\n    """.*?"""\n)', lambda m: m[1] + '    _peek()\n', text, count=1)
        assert text.count('_peek()') == 2
    f.write_text(text, 'utf-8')
    got = subprocess.run([sys.executable, '-B', str(T / 'scripts/test-shelf.py')], capture_output=True, text=True, encoding='utf-8')
    print(f'{title:28}', re.findall(r'(?m)^(?:OK|FAILED).*$', got.stderr), sorted(set(re.findall(r'(?m)^(?:FAIL|ERROR): (\w+)', got.stderr)))[:4], flush=True)
shutil.rmtree(T, ignore_errors=True)
