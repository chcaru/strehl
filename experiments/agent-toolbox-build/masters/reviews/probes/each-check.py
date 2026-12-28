"""Every check of the four files, changed one at a time in a copy of the tree: does a test see it? Nothing here is chosen by hand.

An `if`, in whatever form, is made always true and always false. A number at the top of a file, or in a comparison, is moved by a tenth to each
side, a whole one by 1 at the least. Only the tests that ran through that line are asked, the quickest first.

    python each-check.py list                what there is to change
    python each-check.py run [3,8,20-31]     changes them, or those; one line each
Numbers that stand for no line are left out: colours, the seed, the rows that are read at once, 0 and 1 in a comparison."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(3)
import ast, json, os, pathlib, re, shutil, subprocess
TREE = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-masters')
ROOM = pathlib.Path('G:/strehl-work/tb-review-masters/each'); COPY = ROOM / 'copy'
FILES = ('first_look', 'lies_on', 'mix', 'pieces')
NOT_A_LINE = {'SEED', 'AMBER', 'DIM', 'INK', 'ROWS'}
TEST = COPY / 'scripts/test-bench-masters.py'


def changes(name):
    """[(line, what was there, what is put there, the whole text)]"""
    text = (TREE / f'scripts/bench/{name}.py').read_text('utf-8')
    rows, tree, out = text.splitlines(True), ast.parse(text), []
    starts = [0]
    for r in rows:
        starts.append(starts[-1] + len(r.encode()))
    raw = text.encode()
    span = lambda n: (starts[n.lineno - 1] + n.col_offset, starts[n.end_lineno - 1] + n.end_col_offset)

    def put(n, new):
        a, b = span(n)
        out.append((n.lineno, raw[a:b].decode(), new, (raw[:a] + new.encode() + raw[b:]).decode()))

    def numbers(n):
        for v in ast.walk(n):
            if isinstance(v, ast.Constant) and type(v.value) in (int, float) and v.value not in (0, 1):
                step = max(1, round(abs(v.value) / 10)) if type(v.value) is int else abs(v.value) / 10
                for to in (v.value - step, v.value + step):
                    put(v, repr(to if type(v.value) is int else float(f'{to:.6g}')))
    for n in tree.body:
        if isinstance(n, ast.Assign):
            names = {v.id for v in ast.walk(n.targets[0]) if isinstance(v, ast.Name)}
            if names and all(v.isupper() for v in names) and not names & NOT_A_LINE and isinstance(n.value, (ast.Constant, ast.Tuple)):
                numbers(n.value)
            elif 'AMBER' not in names and names == {'SHEET', 'TALL', 'GAP'}:
                numbers(n.value)
    for n in ast.walk(tree):
        if isinstance(n, (ast.If, ast.IfExp)):
            put(n.test, 'True'), put(n.test, 'False')
        elif isinstance(n, ast.comprehension):
            for t in n.ifs:
                put(t, 'True'), put(t, 'False')
        elif isinstance(n, ast.Compare):
            for v in [n.left, *n.comparators]:
                if not any(isinstance(q, ast.Compare) for q in ast.walk(v)):
                    numbers(v)
    seen, once = set(), []
    for c in sorted(out, key=lambda c: c[0]):
        if c[3] not in seen:
            seen.add(c[3]), once.append((name, *c))
    return once


def used():
    """{(file, line of a number at the top): the lines of all four files that use its name}"""
    trees = {f: ast.parse((TREE / f'scripts/bench/{f}.py').read_text('utf-8')) for f in FILES}
    out = {}
    for f, t in trees.items():
        for n in t.body:
            if isinstance(n, ast.Assign):
                names = {v.id for v in ast.walk(n.targets[0]) if isinstance(v, ast.Name)}
                out[f, n.lineno] = {(g, s.lineno) for g, u in trees.items() for s in ast.walk(u) if isinstance(s, ast.Name) and s.id in names and isinstance(s.ctx, ast.Load)}
    return out


def environment():
    return {k: v for k, v in os.environ.items() if k not in ('BENCH_PROGRAM', 'BENCH_LOCKS')}


COVER = r'''
import sys, json, time, unittest, collections, importlib.util
here, out = sys.argv[1:3]; sys.argv = sys.argv[:1]
spec = importlib.util.spec_from_file_location('t', here); t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
names, got, now = ('first_look', 'lies_on', 'mix', 'pieces'), collections.defaultdict(dict), [None]
files = {sys.modules['bench.' + n].__file__: n for n in names}
def trace(frame, what, arg):
    n = files.get(frame.f_code.co_filename)
    if n is None: return None
    def line(f, what, arg):
        lines.add((n, f.f_lineno)); return line
    lines.add((n, frame.f_lineno)); return line
def each(s):
    for x in s:
        if isinstance(x, unittest.TestSuite): yield from each(x)
        else: yield x
for suite in unittest.defaultTestLoader.loadTestsFromModule(t):
    if not suite.countTestCases(): continue
    for x in each(suite):
        lines, at = set(), time.time(); sys.settrace(trace); r = unittest.TestSuite([x]).run(unittest.TestResult()); sys.settrace(None)
        assert r.wasSuccessful(), (x.id(), r.failures, r.errors)
        got[x.id().split('.', 1)[1]] = [time.time() - at, sorted(lines)]
json.dump(got, open(out, 'w'))
'''


if __name__ == '__main__':
    all_ = [c for f in FILES for c in changes(f)]
    if sys.argv[1:] == ['list']:
        for k, c in enumerate(all_):
            print(k, c[0], c[1], repr(c[2][:100]), '->', c[3])
        sys.exit()
    shutil.rmtree(COPY, ignore_errors=True)
    shutil.copytree(TREE / 'scripts', COPY / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(TREE / 'shelf', COPY / 'shelf')
    (COPY / 'crates/strehl-cli/src').mkdir(parents=True)
    for n in ('switches.toml', 'lib.rs'):
        shutil.copy(TREE / 'crates/strehl-cli/src' / n, COPY / 'crates/strehl-cli/src' / n)
    (ROOM / 'cover.py').write_text(COVER, 'utf-8')
    subprocess.run([sys.executable, '-B', str(ROOM / 'cover.py'), str(TEST), str(ROOM / 'cover.json')], check=True, env=environment(), capture_output=True)
    cover = json.loads((ROOM / 'cover.json').read_text())
    print(len(all_), 'changes;', len(cover), 'tests', flush=True)
    picked = sorted({k for part in sys.argv[2].split(',') for a, _, b in [part.partition('-')] for k in range(int(a), int(b or a) + 1)}) if len(sys.argv) > 2 else range(len(all_))
    missed, top, caught = 0, used(), []
    for k in picked:
        f, line, old, new, text = all_[k]
        want = top.get((f, line), set()) | {(f, line)}
        asked = sorted([n for n, (_, ls) in cover.items() if want & {tuple(v) for v in ls}] or cover, key=lambda n: (n not in caught[-5:], cover[n][0]))      # what caught the last ones first
        file = COPY / f'scripts/bench/{f}.py'
        whole = file.read_bytes()
        file.write_bytes(text.encode())
        r = subprocess.run([sys.executable, '-B', str(TEST), '-f', *asked], capture_output=True, text=True, encoding='utf-8', errors='replace', env=environment())
        file.write_bytes(whole)
        by = re.findall(r'^(?:FAIL|ERROR): (\S+)', r.stderr, re.M)
        missed += r.returncode == 0
        caught += [n for n in asked if by and n.endswith('.' + by[0]) and f'__main__.{n})' in r.stderr]
        print(k, f, line, f'SEEN by {(by or ["its load"])[0]}' if r.returncode else 'MISSED', '|', old[:110].replace('\n', ' '), '->', new, flush=True)
    print(f'{len(picked)} changes, {len(picked) - missed} seen, {missed} missed', flush=True)
