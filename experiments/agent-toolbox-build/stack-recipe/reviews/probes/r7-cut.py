"""Round seven: the retry's four conditions, each taken out of a copy; which of the lane's own tests tells it. Lines keep their numbers."""
import pathlib, re, subprocess, sys
S = pathlib.Path(r'G:\strehl-work\tb-review-stackrecipe'); f = S / 'cut7/scripts/bench/withstack_lay.py'; true = f.read_text('utf-8')
for name, a, b in (('as it is', '', ''), ('tried once', 'not in (5, 32) or', 'not in () or'), ('any error is tried again', "getattr(why, 'winerror', None) not in (5, 32) or ", ''),
                   ('no bound that matters', 'time.monotonic() + 2', 'time.monotonic() + 30'), ('one look at the end', 'sorted({*moved, *look.differs(now, look.snapshot(real, False), name)})', 'moved'),
                   ('183 is tried again too', '(5, 32)', '(5, 32, 183)')):
    assert not a or true.count(a) == 1, name
    f.write_text(true.replace(a, b) if a else true, 'utf-8', newline='\n')
    r = subprocess.run([sys.executable, '-B', str(S / 'cut7/scripts/test-bench-withstack.py'), '-k', 'test_o_'], capture_output=True, encoding='utf-8', errors='replace').stderr
    print(f'{name:<28}', re.findall(r'^(Ran.*|OK.*|FAILED.*)$', r, re.M), sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)', r, re.M))), flush=True)
f.write_text(true, 'utf-8', newline='\n')
