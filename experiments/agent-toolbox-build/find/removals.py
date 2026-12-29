"""Take one check at a time out of the search, in a copy, and see whether a test notices.

    python removals.py [WORD ...]

With words, only the removals whose names hold one of them. Each runs the class Asking of scripts/test-help.py, or, for the questions
of use and for `taken`, tests of scripts/test-asked.py. It needs no program and no card. It ends with 1 if a removal went unseen.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
A, H, G, T = 'scripts/bench/asked.py', 'scripts/bench/help.py', 'scripts/bench/gathered.py', 'scripts/bench/taken.py'
REMOVALS = (
    ('endings are taken off', A, '    for end in () if word in AS_THEY_ARE else ENDS:', '    for end in ():'),
    ('a printer is no print', A, '() if word in AS_THEY_ARE else ENDS', 'ENDS'),
    ('a doubled consonant is one', A, "return word[:-1] if len(word) > 3 and word[-1] == word[-2] else word", 'return word'),
    ("isn't is is not", A, '''re.sub(r"n't\\b", ' not', text.lower()''', '''re.sub(r"n't\\b", '', text.lower()'''),
    ('a curly apostrophe is one', A, ".replace('\\u2019', \"'\")", ''),
    ("the eye's is the eye", A, '''re.sub(r"'(s|re|ll|ve|d|m)\\b", '', text)''', 'text'),
    ('e-mail is email', A, ".replace('e-mail', 'email')", ''),
    ('a number is a number', A, "['0' if w.isdigit() else w if w in FILLS", "[w if w in FILLS"),
    ('a word of the same group', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 0, 0.6, 0.25'),
    ('a group counts less than the word', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 1, 0.6, 0.25'),
    ('a slip of one letter', A, 'near = [v for v, k in self.known.items() if self.spelt[k] and len(v) > 3 and one_off(w, v)]', 'near = []'),
    ('a slip counts less than the word', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 0.5, 1, 0.25'),
    ('the small print', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 0.5, 0.6, 0'),
    ('the small print counts less', A, 'SAME, TYPO, SMALL = 0.5, 0.6, 0.25', 'SAME, TYPO, SMALL = 0.5, 0.6, 1'),
    ('a rare word weighs more', A, 'self.worth = np.log((len(self.names) + 1) / (with_it + 0.5)) / math.log(2 * len(self.names) + 2)', 'self.worth = np.ones(len(self.known))'),
    ('a small word weighs less', A, '[0.35 if w in FILLS else 1 for w in self.known]', '1'),
    ('small words weigh little in the share that is met', A, '[LOW if w in STILL else 1 for w in self.known]', '1'),
    ('a word that nobody has counts against all', A, '(solid.sum() + strange - small + 0.35 * LOW * small)', 'solid.sum()'),
    ('the five nearest ways', A, 'NEAREST = 5 ', 'NEAREST = 50 '),
    ('the order of the words', A, "out['pairs'] = out['pairs'] + here / len(pairs) / math.log(2 + len(rows))", 'pass'),
    ('a pair of many calls says little', A, ' / math.log(2 + len(rows))', ''),
    ('a large block gains nothing', A, "often = (itself + 2 * (page == 1)) / (many + 3)[:, None]", "often = (itself + 2 * (page == 1)) / 30"),
    ('all ways of a call together', A, "out['together'] = np.maximum(1 - 0.5 ** itself, SAME * (1 - 0.5 ** alike)) @ weight", 'pass'),
    ('a way can be left out', A, 'counts[list(without)] = False', 'pass'),
    ('what is outside is marked', A, "out['outside'] = 1. * ~self.inside", 'pass'),
    ('phrases of a page are ways of asking', A, '*said.get(name, ())', ''),
    ('a call that meets nothing has no chance', A, "meets = held[:, SIGNS.index('met')] > 0", "meets = held[:, SIGNS.index('met')] >= 0"),
    ('too weak is nothing', A, "'nothing' if call < ENOUGH else", "'nothing' if call <= 0 else"),
    ('what is outside is told so', A, "'outside' if out >= OUTSIDE and out > call else", "'outside' if False else"),
    ('outside must be likelier than the call', A, 'if out >= OUTSIDE and out > call else', 'if out >= OUTSIDE else'),
    ('outside must be likely', A, 'if out >= OUTSIDE and out > call else', 'if out > call else'),
    ('all that is outside counts together', A, 'sum(s for s, _ in others)', 'max([s for s, _ in others], default=0)'),
    ('a weak first is a guess', A, "'sure' if call >= SURE else 'doubt'", "'sure'"),
    ('what else it may be is named', A, "how != 'nothing' and others[0][0] >= ENOUGH", 'False'),
    ('a strong call is named under outside', A, 'return [f for f in best[:3] if f[0] >= EVEN_SO] if', 'return [] if'),
    ('and a weak one is not', A, 'return [f for f in best[:3] if f[0] >= EVEN_SO] if', 'return best if'),
    ('a guess says so', H, "elif how == 'doubt':", 'elif False:'),
    ('the other reading is said', H, "if how == 'doubt' and about:", 'if False:'),
    ('the way by hand', H, '(asker.says[about] if outside else BY_HAND)', "(asker.says[about] if outside else '')"),
    ('why it is outside', H, '(asker.says[about] if outside else BY_HAND)', 'BY_HAND'),
    ('it is written down', H, "{gathered.found_nothing(words)} ", ''),
    ('far names are left out', A, 'if f[0] >= (NAMED if k < 3 else FURTHER) or not k]', ']'),
    ('the fourth must be likelier', A, '(NAMED if k < 3 else FURTHER)', 'NAMED'),
    ('by hand only what lies near', H, 'if name in _planned() and score >= best[0][0] * 0.75:', 'if name in _planned():'),
    ('by hand at all', H, 'if name in _planned() and score >= best[0][0] * 0.75:', 'if False:'),
    ('the shelf is not wronged', H, 'if tools and not a_tool and not outside:', 'if tools:'),
    ('a tool is shown', H, 'elif tools and not outside:', 'elif False:'),
    # the questions of use
    ('log: a path', G, "re.search(r'[\\\\/]', word)", "re.search(r'%%', word)", 'Gathered'),
    ('log: a drive', G, "re.match(r'\\W*[A-Za-z]:', word)", 'False', 'Gathered'),
    ('log: what stands in quotes', G, "f' {OUT} ', text)     # what stands in quotes is a name", "r'\\g<0>', text)", 'Gathered'),
    ('log: what follows named', G, "last in ('named', 'called') or FOLDER", 'FOLDER', 'Gathered'),
    ('log: what follows folder', G, "FOLDER.fullmatch(last) and not small or", '', 'Gathered'),
    ('log: what stands before folder', G, "FOLDER.fullmatch(after) and not small or", '', 'Gathered'),
    ('log: what stands before stack', G, "PLACE.fullmatch(after) and _strange(bare) or", '', 'Gathered'),
    ('log: the photographs of the store', G, "bare.lower() in mine or", '', 'Gathered'),
    ('log: a name with figures', G, "return not UNIT.fullmatch(word) or len(re.sub(r'\\D', '', word)) > 4", 'return False', 'Gathered'),
    ('log: a name with a stroke or a dot', G, "if re.search(r'[_\\-\\u2010-\\u2015.+&#]', word.strip('-')):", 'if False:', 'Gathered'),
    ('log: a name with capitals', G, "if re.search(r'[a-z][A-Z]', word) or len(word) > 4 and word.isupper():", 'if False:', 'Gathered'),
    ('log: a name in the middle', G, "return bool(place) and word[0].isupper() and _strange(word)", 'return False', 'Gathered'),
    ('log: the switch', G, "if os.environ.get('BENCH_ASKED_LOG', '').strip().lower() == 'off':", 'if False:', 'Gathered'),
    ('log: a folder that is not there', G, 'if not real.is_dir():', 'if False:', 'Gathered'),
    ('found nothing: it asks where it may', G, 'there, why = place(NOTHING)', "there, why = os.environ.get('BENCH_STORE'), ''", 'Gathered'),
    ('found nothing: without paths', G, "f.write(clean(question) + '\\n')", "f.write(question + '\\n')", 'Gathered'),
    ('found nothing: a file that cannot be written', G, "        except (OSError, ValueError):\n            why =", "        except KeyError:\n            why =", 'Gathered'),
    ('gathered: the page says what stays', H, '(*GATHERED[:2], STAYS, *GATHERED[2:])', 'GATHERED', 'Gathered'),
    ('log: a repository', G, "or any((p / '.git').exists() for p in (real, *real.parents))", '', 'Gathered'),
    ('log: this repository', G, 'real.is_relative_to(HERE.parents[1]) or ', '', 'Gathered'),
    ('log: a closed folder', G, 'real = closed.refuse(given)', 'real = pathlib.Path(given).resolve()', 'Gathered', 'file = closed.refuse(real / name)', 'file = real / name'),
    ('log: it disturbs nothing', G, "    except (OSError, ValueError):\n        pass", "    except KeyError:\n        pass", 'Gathered'),
    # the check of a lane
    ('taken: the other tree gets folders of its own', T, "dict.fromkeys(('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP'), apart)", '{}', 'Taken.test_the_other_tree_gets_nothing_of_the_caller'),
    ('taken: the other tree gets no BENCH_STORE', T, "if not name.upper().startswith('BENCH_')", "if name == 'BENCH_STORE' or not name.upper().startswith('BENCH_')",
     'Taken.test_the_other_tree_gets_nothing_of_the_caller'),
    ('taken: the other tree gets no BENCH_ at all', T, "if not name.upper().startswith('BENCH_')", "if name != 'BENCH_STORE'", 'Taken.test_the_other_tree_gets_nothing_of_the_caller'),
    ('taken: too much memory in the other tree', T, "if done.returncode and 'MemoryError' in done.stderr:", 'if False:', 'Taken.test_a_tree_that_needs_too_much_is_told_in_words'),
    ('taken: a lost question is lost', T, 'if not _good(now[q], r, a):', 'if False:', 'Taken.test_a_planted_way_that_steals_is_named_with_its_line_and_its_question'),
    ('taken: a way that was taken out', T, "self.all += [('gone way', n, w)", "self.all += [('gone way', n, w) for n, w in ()] or [()][:0] and [('gone way', n, w)", 'Taken.test_a_way_that_was_taken_out_can_be_what_loses'),
    ('taken: a new call goes with its words', T, 'blocks.pop(name, None)              # a new call without one of its words is no call\n                continue', 'pass', 'Taken.test_without_all_its_new_lines_a_lane_is_the_tree_before'),
    ('guards: the act', A, "if getattr(found, 'act', '') or how in", 'if how in'),
    ('guards: never under nothing fits', A, " or how in ('outside', 'nothing') and any(name == 'guards' for _, name in named(how, calls))", ''),
    ('guards: the others keep their chance', A, "*(f for f in calls if f[1] != 'guards')", '*()'),
    ('guards: a question without a known word', A, "out.act = act(question) if 'guards' in self.names else ''\n        if not meets.any():\n            return out",
     "if not meets.any():\n            return out\n        out.act = act(question) if 'guards' in self.names else ''"),
    ('guards: what stands between a verb and its thing', 'scripts/bench/acts.py', '(?!(?:from|in|on|of|off|with|for|to|onto|at|by|near|under|over|and|or|me|us|that|between)\\b)', ''),
    ('guards: the answer says why', H, "before = best and best[0][1] == 'guards' and getattr(found, 'act', '')", "before = ''"),
    ('study: two words', H, 'if len(both) > 1 and both - outside:', 'if both - outside:'),
    ('study: a word that outside has not', H, 'if len(both) > 1 and both - outside:', 'if len(both) > 1:', 'Asking', '    if not asked - outside:\n        return None\n', ''),
    ('study: only where it lies outside', H, 'if outside and (study := _study_even_so(words, asker)):', 'if study := _study_even_so(words, asker):'),
    ('held: a question of another set', T, 'if (lacks := held.missing(names, new.texts[k])) and not held.missing(names, old.texts[k]):', 'if lacks := []:',
     'Taken.test_a_question_that_only_another_test_set_holds_is_named_with_that_set'),
    ('held: a question on no list counts', T, 'return out, len(lost) + len(gone) + len(stray)', 'return out, len(lost) + len(gone)',
     'Taken.test_a_question_of_a_test_that_stands_on_no_list_is_no_silent_pass'),
    ('held: a function that hands on', 'scripts/bench/held.py', 'hands_on.add(f.name)', 'pass',
     'Taken.test_a_question_of_a_test_that_stands_on_no_list_is_no_silent_pass'),
    ('held: the first name', 'scripts/bench/held.py', "have[:1 if kind == 'first' else None]", 'have', 'Taken.test_what_an_answer_must_hold'),
    ('taken: the count of searches', T, 'if self.built > BUILDS:', 'if False:', 'Taken.test_after_so_many_searches_it_says_that_it_looked_no_further'),
    ('taken: the bound of its memory', T, "    _bounded(ROOM_GB)\n    try:", '    try:', 'Taken.test_a_form_that_keeps_what_it_makes_is_stopped_in_words', "        if (held := psutil.Process().memory_info().rss / 2 ** 30) > ROOM_GB:", '        if False:'),
)


def main():
    asked = [r for r in REMOVALS if not sys.argv[1:] or any(w in r[0] for w in sys.argv[1:])]
    unseen = []
    with tempfile.TemporaryDirectory() as t:
        copy = pathlib.Path(t)
        for part in ('scripts', 'shelf', 'studies', 'finishes', 'docs/proposals', 'experiments/agent-toolbox-build/find', 'experiments/agent-toolbox-build/masters'):
            if (ROOT / part).is_dir():
                shutil.copytree(ROOT / part, copy / part, ignore=shutil.ignore_patterns('__pycache__'))
        (copy / 'crates/strehl-cli/src').mkdir(parents=True)
        shutil.copy(ROOT / 'crates/strehl-cli/src/switches.toml', copy / 'crates/strehl-cli/src')

        def run(tests='Asking'):
            env = {**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'}
            return subprocess.run([sys.executable, copy / 'scripts' / ('test-help.py' if tests == 'Asking' else 'test-asked.py'), tests], capture_output=True, text=True, encoding='utf-8', env=env)
        whole = run()
        if not whole.returncode:
            whole = run('Gathered')
        if whole.returncode:
            sys.exit(f'the tests fail before anything is taken out:\n{whole.stderr[-3000:]}')
        for name, file, old, new, *more in asked:
            tests, *too = more or ['Asking']
            text = (copy / file).read_text(encoding='utf-8')
            if text.count(old) != 1:
                sys.exit(f'{name}: its text stands {text.count(old)} times in {file}')
            changed = text.replace(old, new)
            if too:                                 # two guards for one thing: both go, or neither is seen
                changed = changed.replace(*too)
            (copy / file).write_text(changed, encoding='utf-8')
            said = run(tests)
            (copy / file).write_text(text, encoding='utf-8')
            by = sorted({line.split()[1] for line in said.stderr.splitlines() if line.startswith(('FAIL: ', 'ERROR: '))})
            print(f'{"seen  " if said.returncode else "UNSEEN"} {name}: {", ".join(by)}', flush=True)
            if not said.returncode:
                unseen.append(name)
    print(f'{len(asked) - len(unseen)} of {len(asked)} removals were seen')
    sys.exit(bool(unseen))


main()
