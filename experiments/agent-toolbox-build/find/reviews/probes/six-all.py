"""The four removals of six.py in taken.py that five tests did not see, all taken out together, against EVERY test of test-asked.py."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, re, subprocess
R = pathlib.Path('G:/strehl-work/tb-review-find2/trees/rem'); p = R / 'scripts/bench/taken.py'; was = p.read_bytes(); t = was.decode('utf-8').replace('\r\n', '\n')
for old, new in (("dict.fromkeys(('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP'), apart)", '{}'), ("text.pop('BENCH_STORE', None)", 'pass'),
                 ('elif _chance(early, q, r) - _chance(late, q, r) >= FELL:', 'elif False:'), ("if newer not in ('', '0') else ''", "if False else ''")):
    assert t.count(old) == 1, old; t = t.replace(old, new)
p.write_text(t, encoding='utf-8', newline='\n')
try: r = subprocess.run([sys.executable, '-B', str(R / 'scripts/test-asked.py')], capture_output=True, text=True, encoding='utf-8')
finally: p.write_bytes(was)
print('exit', r.returncode, re.findall(r'(?m)^(?:Ran|OK|FAILED).*', r.stderr), [l for l in r.stderr.splitlines() if l.startswith(('FAIL: ', 'ERROR: '))])
print(r.stderr[-2500:] if r.returncode else '')
