"""Seven removals chosen by the reviewer, none of them on the author's list: does a test see each? Only the tests that could see it run, and
they run once on the whole copy first."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, re, shutil, subprocess
T = pathlib.Path('G:/strehl-work/tb-review-find2/trees'); R = T / 'rem'
shutil.rmtree(R, ignore_errors=True); shutil.copytree(T / '2e8d773e9', R, ignore=shutil.ignore_patterns('__pycache__'))
A, G, K = ('scripts/bench/' + n for n in ('asked.py', 'gathered.py', 'taken.py'))
LOG, HELP = ['test-asked.py', 'Gathered'], ['test-help.py', 'Asking']
TAKEN = ['test-asked.py', *(f'Taken.{n}' for n in ('test_a_planted_way_that_steals_is_named_with_its_line_and_its_question', 'test_nothing_new_loses_nothing',
         'test_a_phrase_of_a_page_and_a_line_of_same_words_are_named_too', 'test_the_command_ends_as_it_says', 'test_a_question_that_only_another_test_set_holds_is_named_with_that_set' , 'test_the_other_tree_gets_nothing_of_the_caller', 'test_a_tree_that_needs_too_much_is_told_in_words'))]
CUT = [
 ('log: a file that is a link elsewhere', G, 'if file != real / name or file.exists() and not file.is_file():', 'if False:', LOG),
 ('log: a line of which nothing is left', G, 'if len([w for w in said.split() if w != OUT]) < 2:', 'if not said:', LOG),
 ('guards: led by the act, where the calls are weak, is a guess', A, "how = 'sure' if how == 'sure' else 'doubt'", "how = 'sure'", HELP),
 ('taken: the other tree gets a scratch LOCALAPPDATA', K, "dict.fromkeys(('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP'), apart)", '{}', TAKEN),
 ('taken: the other tree gets no BENCH_ at all', K, " if not name.upper().startswith('BENCH_')", '', TAKEN),
 ('taken: what was nearly taken is said', K, 'elif _chance(early, q, r) - _chance(late, q, r) >= FELL:', 'elif False:', TAKEN),
 ('taken: main has gone on', K, "if newer not in ('', '0') else ''", "if False else ''", TAKEN),
]
def run(tests):
    r = subprocess.run([sys.executable, '-B', str(R / 'scripts' / tests[0]), *tests[1:]], capture_output=True, text=True, encoding='utf-8')
    return r.returncode, sorted({l.split()[1] for l in r.stderr.splitlines() if l.startswith(('FAIL: ', 'ERROR: '))}), re.findall(r'(?m)^(?:Ran|OK|FAILED).*', r.stderr)
for tests in (LOG, HELP, TAKEN): print('whole:', *run(tests), flush=True)
for name, f, old, new, tests in CUT:
    p = R / f; was = p.read_text(encoding='utf-8'); assert was.count(old) == 1, name
    p.write_text(was.replace(old, new), encoding='utf-8'); code, by, said = run(tests); p.write_text(was, encoding='utf-8')
    print('seen  ' if code else 'UNSEEN', name, by, said, flush=True)
