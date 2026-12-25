"""The reviewer's five faults, planted one at a time in a scratch COPY of the tree, against the lane's tests.

    python -B five-faults.py <the copy's root> <its target folder>      (the build's environment is the caller's)"""
import os
import pathlib
import re
import subprocess
import sys

ROOT, TARGET = map(pathlib.Path, sys.argv[1:3])
SRC = ROOT / 'crates/strehl-edit/src'
FAULTS = {
    'F0 nothing planted': ('history.rs', '', ''),
    'F1 an agent takes the person\'s step by author, name or since': (
        'history.rs', 'if by.is_agent()\n            && let Some(n) = of.iter().find(',
        'if false\n            && let Some(n) = of.iter().find('),
    'F2 a region counts only where it lies afterwards': (
        'history-place.rs', 'for shape in [region(before, id), region(after, id)]', 'for shape in [None, region(after, id)]'),
    'F3 redo goes past a new step': ('history.rs', '.take_while(|l| !l.is("step"))', '.take_while(|_| true)'),
    'F4 "was" is what the author saw': ('history.rs', 'change.was = now.at(&change.at);\n                acted &=', 'acted &='),
    'F5 any agent\'s bare undo reaches every agent': ('history.rs', 'self == other\n', 'other.is_agent()\n'),
}
for name, (file, a, b) in FAULTS.items():
    path = SRC / file
    whole = path.read_bytes()
    text = whole.decode('utf-8').replace('\r\n', '\n')
    assert not a or text.count(a) == 1, (name, text.count(a))
    try:
        path.write_text(text.replace(a, b) if a else text + '\n', 'utf-8', newline='\n')
        run = subprocess.run(['cargo', 'test', '--locked', '--jobs', '6', '-p', 'strehl-edit', '--lib', '--bins', '--',
                              '--test-threads', '6', 'history'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        out = run.stdout + run.stderr
        assert 'Compiling strehl-edit' in out and 'could not compile' not in out, out[-2000:]
        failed = sorted(set(re.findall(r'test history::tests::(\w+) \.\.\. FAILED', out)))
        made = subprocess.run(['cargo', 'build', '--locked', '--jobs', '6', '-p', 'strehl-edit', '--bin', 'strehl-history'], cwd=ROOT,
                              capture_output=True, text=True)
        assert made.returncode == 0, made.stderr[-2000:]
        py = subprocess.run([sys.executable, '-B', ROOT / 'scripts/test-history.py'], capture_output=True, text=True, encoding='utf-8',
                            env=os.environ | {'BENCH_HISTORY': str(TARGET / 'debug/strehl-history.exe')})
        also = sorted(set(re.findall(r'(?:FAIL|ERROR): (\w+)', py.stderr)))
        passed = re.findall(r'(\d+) passed', out)
        print(f'{"CAUGHT" if failed or also else "MISSED"}  {name}: cargo exit {run.returncode} ({passed} passed) {failed}; '
              f'python exit {py.returncode} {also}', flush=True)
    finally:
        path.write_bytes(whole)
        os.utime(path)
