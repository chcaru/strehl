"""Ten plants of the second look: sentences and numbers on pages. Run: python new-plants.py <worktree> <scratch> each|<numbers to plant together>
`each` runs what needs no engine on every plant; numbers plant those together and run the whole test, with the engine."""
import os, pathlib, re, shutil, subprocess, sys
wt, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
I, M, S = '__init__.py', 'made.py', 'shelf.py'
PLANTS = {
    '0 control': [],
    '1 window: 7 GB said to be 2': [(I, 'about\n        7 GB for those planes at size 800', 'about\n        2 GB for those planes at size 800')],
    '2 window: a place at the edge': [(I, "A place\n        nearer to the picture's edge than half its size is refused: move it, or make it smaller.", "A place\n        nearer to the picture's edge than half its size is filled up with black.")],
    '3 window: turn the wrong way round': [(I, '1 for a camera on its side, 0 for one\n            held level', '0 for a camera on its side, 1 for one\n            held level')],
    '4 fold: a switch not named': [(I, "One that is not named stands at the engine's\n            default.", 'One that is not named stands as the window\n            was filled.')],
    '5 fold: the strikes switch': [(I, "switches={'STREHL_SITE_HITS': 'reject'}.", "switches={'STREHL_SITE_HITS': 'off'}.")],
    '6 made stack: 160 MB said to be 16': [(M, 'some 160 MB of disk', 'some 16 MB of disk')],
    '7 window: where gives y, x': [(I, 'The address (x, y) of row i, column j', 'The address (y, x) of row i, column j')],
    '8 fold: 3.4 GB said to be 0.3': [(I, 'some 3.4 GB of memory', 'some 0.3 GB of memory')],
    '9 shelf: the harmful first': [(S, 'to harm what you name comes last and says MADE THIS WORSE', 'to harm what you name comes first and says MADE THIS BETTER')],
    '10 put: a copy goes to everybody': [(S, 'Nothing leaves this PC, and it never asks.', "A copy goes to everybody's shelf, and it never asks.")],
}
def plant(names):
    copy = work / 'copy'
    shutil.rmtree(copy, ignore_errors=True)
    for part in ('scripts/bench', 'docs/proposals/agent-toolbox-4', 'shelf', 'experiments/agent-toolbox-4', 'experiments/agent-toolbox-build/m0/measure'):
        shutil.copytree(wt / part, copy / part, ignore=shutil.ignore_patterns('__pycache__', '*.jpg', '*.png'))
    for file in ('scripts/test-help.py', 'scripts/test-bench.py', 'scripts/shelf.py', 'scripts/test-shelf.py', 'docs/proposals/2026-12-agent-toolbox-4.md', 'crates/strehl-cli/src/switches.toml', 'crates/strehl-ui/README.md'):
        (copy / file).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(wt / file, copy / file)
    for name in names:
        for file, old, new in PLANTS[name]:
            p = copy / 'scripts/bench' / file; text = p.read_text(encoding='utf-8')
            assert text.count(old) == 1, (name, text.count(old)); p.write_text(text.replace(old, new), encoding='utf-8')
    return copy
def run(copy, *words):
    d = subprocess.run([sys.executable, '-B', *words], cwd=copy, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return d.returncode, sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)', d.stderr, re.M))), d.stderr
if sys.argv[3] == 'each':
    for name in PLANTS:
        copy = plant([name]); rc, failed, err = run(copy, 'scripts/test-help.py', 'Pages')
        print(f'{name:42} {"caught" if rc else "missed"} {failed}', flush=True)
else:
    names = [n for n in PLANTS if n.split()[0] in sys.argv[3:]]
    copy = plant(names)
    for t in (['scripts/test-shelf.py'] if 'shelf' in sys.argv else ['scripts/test-help.py', 'scripts/test-bench.py']):
        rc, failed, err = run(copy, t); print(t, rc, failed, err[-700:], flush=True)
