import re, pathlib
s = pathlib.Path('G:/strehl-work/tb-review-finish/break.py').read_text('utf-8').replace('mut/repo', 'mut2/repo')
a, b = s.index('M = ['), s.index("pick = sys.argv")
M = '''M = [
 ('0 nothing broken', None, None, None),
 ('2 another source is not compared', 'bench/remake.py', "if now is None or now['source'] != t['source']:", "if now is None:"),
 ('9 a gone hair or crumb is not asked about', 'bench/remake.py', "if not _near(things, was['x'], was['y']) and not self.keeping:", "if False:"),
 ('13 missing is not asked', 'bench/remake.py', "for q in first['missing']:", "for q in []:"),
 ('14 what a fill copies: the mean of the colours', 'bench/rows.py', "round(float(like.min()), 3)", "round(float(like.mean()), 3)"),
 ('15 what a fill copies: form alone, not strength', 'bench/rows.py', "2 * (a * b).sum(0) / ((a * a).sum(0) + (b * b).sum(0) + 1e-9)", "(a * b).sum(0) / (np.sqrt((a * a).sum(0) * (b * b).sum(0)) + 1e-9)"),
 ('16 the one word takes what was never asked', 'bench/remake.py', "ALL in self.take and name in self.asked", "ALL in self.take"),
 ('17 a freed piece frees its neighbours', 'bench/rows.py', "> 0) & ~others] = 255", "> 0)] = 255"),
 ('18 a source let: what it did is not said', 'bench/remake.py', "self.words.said[name]['did'] = f\\"filled from", "self.words.said[name]['odd'] = f\\"filled from"),
 ('19 the upright picture is not held to the merge', 'bench/remake.py', "            if px:\\n", "            if False:\\n"),
 ('20 a changed kept file is not said aloud', 'bench/remake.py', "if _sha(there) != f.kept.get('plates', {}).get(p):", "if False:"),
 ('21 the line on the left too', 'bench/rows.py', "offset=(two.shape[1] // 2, 0)", "offset=(0, 0)"),
]
'''
T = 'test_a_part_of_the_animal_is_missing test_something_new_in_a_source test_another_source_than_the_chosen_one test_a_crumb_or_a_hair_that_is_gone test_a_word_answers_one_place_that_was_asked test_a_row_that_says_nothing_changes test_what_is_kept_is_there_and_unchanged test_a_word_that_does_nothing test_another_merge_is_asked_about test_the_most_changed_comes_first'.split()
b2 = s[b:].replace("str(T / 'test-bench-remake.py')]", "str(T / 'test-bench-remake.py'), '-k', " + ", '-k', ".join(map(repr, T)) + "]"); assert b2 != s[b:]
exec(compile(s[:a] + M + b2, 'break2', 'exec'))
