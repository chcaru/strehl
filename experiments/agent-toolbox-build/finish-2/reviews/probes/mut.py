# mut.py: each cure and each new gain taken out of a copy, one at a time, and the test that should see it.
import pathlib, subprocess, sys
T = pathlib.Path('G:/strehl-work/tb-review-finish2/mut'); R, M = 'scripts/bench/rows.py', 'scripts/bench/remake.py'
B = [('nothing broken', R, 'NEAR = 6 ', 'NEAR = 6 ', 'test_the_words_reach_no_further'),
 ('a freed piece frees its neighbour', R, ' & ~others] = 255', '] = 255', 'test_the_words_reach_no_further'),
 ('outline for what was not asked', M, ' and kind == ALL and ALL in self.take and name in self.asked', ' and kind == ALL and ALL in self.take', 'test_the_words_reach_no_further'),
 ('mean of the colours', R, 'float(like.min())', 'float(like.mean())', 'test_one_colour_and_the_strength'),
 ('form without strength', R, 'like = 2 * (a * b).sum(0) / ((a * a).sum(0) + (b * b).sum(0) + 1e-9)', 'like = (a * b).sum(0) / (np.sqrt((a * a).sum(0) * (b * b).sum(0)) + 1e-9)', 'test_one_colour_and_the_strength'),
 ('a changed kept file unsaid', M, "print(f'  chosen/{p} IS NOT WHAT WAS KEPT", "str(f'  chosen/{p} IS NOT WHAT WAS KEPT", 'test_a_kept_file_that_somebody_changed'),
 ('the line on both', R, 'offset=(two.shape[1] // 2, 0))', 'offset=(0, 0))', 'test_the_line_stands_on_the_right_alone'),
 ('no margin round a source (the mask alone)', R, "on = cv2.dilate((_cut(mask, x, y, w, h) > 0).astype(np.uint8), near) > 0", "on = _cut(mask, x, y, w, h) > 0", 'test_a_cut_and_a_source'),
 ('a lying program', M, "if max(map(abs, q['best'])) > 1:", 'if False:', 'test_a_program_that_names_another_source'),
 ('a row beyond its mask', M, "if fine['outside']:", 'if False:', ''),
 ('no map of the chosen picture', M, "for name in self.f.maps if another else ():", "for name in ():", 'test_the_maps_of_the_chosen_picture_hold'),
 ('a map piece unasked', R, 'some.append({', '[].append({', 'test_the_maps_of_the_chosen_picture_hold'),
 ('a cut unasked', M, "self._under('cut', self.kept.get('cuts', []), r['light'])", 'pass', 'test_a_cut_and_a_source'),
 ('the second fills read the merge, not the first', M, "again = bool(fresh & {_file(q) for q in r['reads']})", 'again = False', ''),
]
for what, f, a, b, test in B:
    src = (T/f).read_text('utf-8'); assert src.count(a) == 1, (what, src.count(a)); (T/f).write_text(src.replace(a, b), 'utf-8')
    try: p = subprocess.run([sys.executable, '-B', str(T/'scripts/test-bench-remake.py'), *(['-k', test] if test else [])], capture_output=True, text=True, encoding='utf-8', errors='replace')
    finally: (T/f).write_text(src, 'utf-8')
    print(what, '|', test or 'the whole set', '|', 'PASSES' if p.returncode == 0 else 'SEEN', '|', [l[:90] for l in p.stderr.splitlines() if l.startswith(('FAIL', 'ERROR'))][:4], next((l for l in p.stderr.splitlines()[::-1] if 'Error' in l), '')[:110], flush=True)
