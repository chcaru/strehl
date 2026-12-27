# break3.py: each breakage of break2 against the one or two tests that should see it; what they do not see is run against the whole suite by hand
import re, pathlib
s = pathlib.Path('G:/strehl-work/tb-review-finish/break2.py').read_text('utf-8'); a, b = s.index("M = '''") + 7, s.index("'''\nT = ") if "'''\nT = " in s else s.index("'''\n", s.index("M = '''") + 8)
exec(eval("'''" + s[a:b] + "'''")); import subprocess, sys; T = pathlib.Path('G:/strehl-work/tb-review-finish/mut2/repo/scripts')
P = {'2': ['another_source'], '9': ['that_is_gone'], '13': ['is_missing'], '14': ['new_in_a_source'], '15': ['new_in_a_source'], '16': ['one_place_that_was_asked', 'another_merge'], '17': ['one_place_that_was_asked', 'another_merge'],
     '18': ['new_in_a_source', 'another_source'], '19': ['says_nothing'], '20': ['kept_is_there'], '21': ['most_changed', 'another_merge']}
for name, file, was, now in M:
    n = name.split()[0]
    if n not in P: continue
    p = T / file; raw = p.read_bytes(); t = raw.decode('utf-8').replace('\r\n', '\n'); assert t.count(was) == 1, (name, t.count(was)); p.write_text(t.replace(was, now), 'utf-8', newline='\n')
    try: r = subprocess.run([sys.executable, '-B', str(T / 'test-bench-remake.py'), *[q for k in P[n] for q in ('-k', k)]], capture_output=True, text=True, encoding='utf-8', errors='replace')
    finally: p.write_bytes(raw)
    print(name, '->', (r.stderr.strip().splitlines() or ['?'])[-1], sorted(set(re.findall(r'^(?:FAIL|ERROR): (\w+)', r.stderr, re.M))), flush=True)
