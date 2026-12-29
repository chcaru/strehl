"""The changed test of the two designs: does it still fail where a design has no room, and what did the old one say on the merged tree?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, re, shutil, subprocess
T = pathlib.Path('G:/strehl-work/tb-review-find2/trees'); R = T / 'room'
shutil.rmtree(R, ignore_errors=True); shutil.copytree(T / '2e8d773e9', R, ignore=shutil.ignore_patterns('__pycache__'))
test, scr = R / 'scripts/test-help.py', R / 'scripts/bench/screens.py'; a, b = test.read_text(encoding='utf-8'), scr.read_text(encoding='utf-8')
for t in ('0078cde12', '2e8d773e9'):
    print(t, 'calls:', subprocess.run([sys.executable, '-B', '-c', "import sys; sys.path.insert(0, sys.argv[1]); import bench; print(len(sys.modules['bench.help'].CALLS))", str(T / t / 'scripts')], capture_output=True, text=True).stdout.strip())
def run(name, x, y):
    assert (x, y) != (a, b) or name == 'as it is', name
    test.write_text(x, encoding='utf-8'); scr.write_text(y, encoding='utf-8')
    r = subprocess.run([sys.executable, '-B', str(test), '-k', 'design_on_trial'], capture_output=True, text=True, encoding='utf-8')
    print(name, '| exit', r.returncode, [l[:110] for l in r.stderr.splitlines() if l.startswith(('FAIL', 'ERROR', 'Ran', 'AssertionError'))], flush=True)
run('as it is', a, b)
for n in (62, 64, 66, 70): run(f'promise of {n} calls in all', a.replace('drawn + 10', str(n)), b)
new = 'range(max(1, drawn + 10 - len(H.CALLS)))'; assert a.count(new) == 1
run('ten more than now, as the test was first', a.replace(new, 'range(10)'), b)
row = "    ('A tool for it', "; assert b.count(row) == 1
for k in (2, 4, 6, 8): run(f'{k} more lines in tasks', a, b.replace(row, ''.join(f"    ('One more wish {i}', (('undo', 'x'),)),\n" for i in range(k)) + row))
run('a call loses its line', a, re.sub(r"\('run_recipe', 'make it again'\), ", '', b))
run('a hint of a new call goes', a, b.replace("'keep_recipe': 'how the picture was made, with its shots', ", ''))
