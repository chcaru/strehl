# mut.py: each cure and each new gain taken out of a copy, one at a time, and the test that should see it.
import pathlib, subprocess, sys
T = pathlib.Path('G:/strehl-work/tb-review-finish2/mut'); R, M = 'scripts/bench/rows.py', 'scripts/bench/remake.py'
B = [
 ('a row beyond its mask', M, "if fine['outside']:", 'if False:', 'test_a_row_says_what_it_does'),
 ('no map of the chosen picture', M, "for name in self.f.maps if another else ():", "for name in ():", 'test_the_maps_of_the_chosen_picture_hold'),
 ('a map piece unasked', R, 'some.append({', '[].append({', 'test_the_maps_of_the_chosen_picture_hold'),
 ('a cut unasked', M, "self._under('cut', self.kept.get('cuts', []), r['light'])", 'pass', 'test_a_cut_and_a_source'),
 ('the second fills read the merge, not the first', M, "again = bool(fresh & {_file(q) for q in r['reads']})", 'again = False', 'test_the_maps_of_the_chosen_picture_hold'),
]
for what, f, a, b, test in [(*B[-1][:4], 'TheSecondForm'), (*B[-1][:4], 'test_the_source_of_a_fill'), (*B[-1][:4], 'test_something_new_in_a_source')]:
    src = (T/f).read_text('utf-8'); assert src.count(a) == 1, (what, src.count(a)); (T/f).write_text(src.replace(a, b), 'utf-8')
    try: p = subprocess.run([sys.executable, '-B', str(T/'scripts/test-bench-remake.py'), *(['-k', test] if test else [])], capture_output=True, text=True, encoding='utf-8', errors='replace')
    finally: (T/f).write_text(src, 'utf-8')
    print(what, '|', test or 'the whole set', '|', 'PASSES' if p.returncode == 0 else 'SEEN', '|', [l[:90] for l in p.stderr.splitlines() if l.startswith(('FAIL', 'ERROR'))][:4], next((l for l in p.stderr.splitlines()[::-1] if 'Error' in l), '')[:110], flush=True)
