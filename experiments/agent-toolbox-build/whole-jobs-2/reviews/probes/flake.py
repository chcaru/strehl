"""python flake.py TREE N: the test that failed once for another lane, again and again, with what the job of the other lane said"""
import sys, subprocess, pathlib, re, os
tree, n = pathlib.Path(sys.argv[1]), int(sys.argv[2]); out = pathlib.Path('G:/strehl-work/tb-review-wholejobs2')
t = (tree / 'scripts/test-bench-whole.py').read_text('utf-8')
a = "        self.assertIsNotNone(got, said)\n        self.assertIsNone(big.poll())\n"; assert t.count(a) == 1
d = out / 'flaketree'; import shutil; shutil.rmtree(d, ignore_errors=True)
for x in ('scripts', 'shelf', 'studies'): shutil.copytree(tree / x, d / x, ignore=shutil.ignore_patterns('__pycache__'))
(d / 'crates/strehl-cli/src').mkdir(parents=True); shutil.copyfile(tree / 'crates/strehl-cli/src/switches.toml', d / 'crates/strehl-cli/src/switches.toml')
(d / 'scripts/test-bench-whole.py').write_text(t.replace(a, "        self.assertIsNotNone(got, said)\n        time.sleep(.3)\n        self.assertIsNone(big.poll(), ''.join(big.said))\n"), 'utf-8')
bad = 0
for k in range(n):
    p = subprocess.run([sys.executable, '-B', str(d / 'scripts/test-bench-whole.py'), 'Whole.test_one_that_asks_too_much_keeps_none_of_its_kind_back'], capture_output=True, text=True)
    if p.returncode: bad += 1; print(k, p.stderr[-3500:], flush=True)
print(n, 'times,', bad, 'failed')
