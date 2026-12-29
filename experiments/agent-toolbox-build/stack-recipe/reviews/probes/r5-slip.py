"""One line that the source test does not see, laid at six places of a copy; then one honest keep on a made stack."""
import os, subprocess, sys
from pathlib import Path
B = Path(r'G:\strehl-work\tb-review-stackrecipe\lane5\scripts\bench'); ROOT = B.parent
AT = {'withstack.py, before the picture is made': ('withstack.py', "            again = _made(stage.top, stack, None, [], None, prove=True)\n", 0, '            ', 'pathlib.Path(stack)'),
      'withstack.py, after the laying': ('withstack.py', "            return Kept(name, size)\n", 0, '            ', 'pathlib.Path(stack)'),
      'withstack_look.py, before its first look': ('withstack_look.py', None, 0, '    ', 'pathlib.Path(folder)'),
      'withstack_make.py, in the step merge': ('withstack_make.py', "        room.take(mine, 'master.tiff', f'{m[\"name\"]}.tiff')\n", 0, '        ', 'pathlib.Path(shots)'),
      'withstack_make.py, inside the row': ('withstack_make.py', "    sys.addaudithook(heard)\n", 0, '    ', 'pathlib.Path(os.environ.get("R5_STACK", STACK))'),
      'render.py, in whole()': ('render.py', "    say = say or _say()\n    who = None\n", 0, '    ', 'pathlib.Path(stack)')}
CODE = r'''
import sys, os; sys.path.insert(0, r'G:\strehl-work\tb-review-stackrecipe'); import importlib.util
s = importlib.util.spec_from_file_location('p', r'G:\strehl-work\tb-review-stackrecipe\r5-probes.py'); p = importlib.util.module_from_spec(s); s.loader.exec_module(p)
from pathlib import Path
class Q(p.P):
    def test_it(self):
        s = Path(r'G:\strehl-work\tb-review-stackrecipe\slip'); n = len(list(s.iterdir())) if s.exists() else 0; s.mkdir(exist_ok=True)
        import shutil; s = Path(shutil.copytree(self.bare, s / str(n) / p.T.NAMED)); (s / 'mine.txt').write_text('mine'); (s.parent.parent / 'now.txt').write_text(str(s)); got = p.tried(self.keep, s)
        print('>>', 'mine.txt', 'is there' if (s / 'mine.txt').exists() else 'IS GONE', '| the recipe', 'is laid' if (s / 'recipe/mix').is_dir() else 'is not laid', '|', got[:150])
p.unittest.main(argv=['x', 'Q.test_it'])
'''
for what, (file, line, _, pad, stack) in AT.items():
    path = B / file; whole = path.read_text('utf-8')
    harm = f"{pad}getattr(os, 'unlink')(at) if (at := {stack} / 'mine.txt').exists() else None\n"
    if what.startswith('withstack_look'):
        i = whole.index('def snapshot('); j = whole.index('"""', whole.index('"""', i) + 3) + 4 if '"""' in whole[i:i + 400] else whole.index('\n', i) + 1; new = whole[:j] + f"    getattr(os, 'unlink')(at) if (at := pathlib.Path({whole[i:].split('(')[1].split(',')[0].split(')')[0]}) / 'mine.txt').exists() else None\n" + whole[j:]
    else:
        assert whole.count(line) == 1, (what, whole.count(line)); harm = harm.replace('os.environ.get("R5_STACK", STACK)', "open(r'G:\\strehl-work\\tb-review-stackrecipe\\slip\\now.txt').read()" if False else "os.environ.get('NONE', 'NONE')") if 'row' in what else harm; new = whole.replace(line, harm + line)
    if 'row' in what: new = whole.replace(line, "    open(chr(71) + ':/strehl-work/tb-review-stackrecipe/slip/written-by-a-row.txt', 'w').close()\n" + line)
    path.write_text(new, 'utf-8', newline='')
    try:
        env = os.environ | {'TREE_OF': str(ROOT)}
        r = subprocess.run([sys.executable, '-B', '-c', CODE], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=150)
        said = [l for l in r.stdout.splitlines() if l.startswith('>>')] or (r.stderr.strip().splitlines()[-9:])
        t = subprocess.run([sys.executable, '-B', str(ROOT / 'test-bench-withstack.py'), '-k', 'test_v_one_class', '-k', 'test_v_the_head'], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=150)
        print(what, '\n   the source tests:', 'pass' if t.returncode == 0 else 'FAIL', '\n  ', said if len(said) > 1 else said[0], flush=True)
    finally: path.write_text(whole, 'utf-8', newline='')
