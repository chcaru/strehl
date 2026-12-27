"""Take each check out, run its test, and put it back: each test has to fail. python take-out.py, on a clean tree. It writes
into the tree that it lies in, and nowhere else."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
SET, PINS, LIST, INIT, MAIN, HELP = ('scripts/' + f for f in (
    'test-bench-env.py', 'bench/pins.py', 'bench/requirements.txt', 'bench/__init__.py', 'bench/__main__.py', 'bench/help.py'))
CHECK = '_pins.ready()'
OUT = (                                             # test, file, what stands there, what stands there instead
    ('TheList.test_it_holds_what_is_imported_and_nothing_else', LIST, 'rawpy==0.27.0               # import rawpy\n', ''),
    ('TheList.test_it_holds_what_is_imported_and_nothing_else', LIST, 'rawpy==0.27.0               # import rawpy\n',
     'rawpy==0.27.0               # import rawpy\nsix==1.17.0                 # import six\n'),
    ('TheList.test_it_holds_what_is_imported_and_nothing_else', 'scripts/viewable.py', '\nimport ', '\nimport zarr\nimport '),
    ('TheList.test_every_line_of_it_is_read', LIST, 'import rawpy\n', 'import rawpy\nsix==1.17.0\n'),
    ('TheList.test_a_new_import_is_seen_wherever_it_stands', SET, "for n in ast.walk(ast.parse(file.read_text(encoding='utf-8'))):",
     "for n in ast.parse(file.read_text(encoding='utf-8')).body:"),
    ('TheList.test_a_new_import_is_seen_wherever_it_stands', SET, "in ('import_module', '__import__')", "in ()"),
    ('TheList.test_a_new_import_is_seen_wherever_it_stands', SET, 'if not any(f.is_file() for f in own):', 'if True:'),
    ('TheList.test_a_new_import_is_seen_wherever_it_stands', SET, ' and not n.level else', ' else'),
    ('TheList.test_the_pythons_of_the_list_are_those_of_the_packages', LIST, 'Python 3.12 to', 'Python 3.11 to'),
    ('TheList.test_the_pythons_of_the_list_are_those_of_the_packages', LIST, 'to 3.14.', 'to 3.15.'),
    ('TheList.test_the_pythons_of_the_list_are_those_of_the_packages', LIST, 'to 3.14.', 'to 3.13.'),
    ('TheList.test_the_pythons_of_the_list_are_those_of_the_packages', LIST, 'ran on 3.12.10', 'ran on 3.11.9'),
    ('TheList.test_the_sets_run_with_the_versions_of_the_list', LIST, 'numpy==2.4.4 ', 'numpy==2.3.0 '),
    ('WhatLacks.test_a_missing_package_is_named_with_the_line_to_type', INIT, CHECK, 'pass'),
    ('WhatLacks.test_a_missing_package_is_named_with_the_line_to_type', INIT, CHECK, 'import numpy; _pins.ready()'),
    ('WhatLacks.test_a_missing_package_is_named_with_the_line_to_type', PINS, "' (import %s)' % n", "''"),
    ('WhatLacks.test_a_missing_package_is_named_with_the_line_to_type', PINS, "'%s==%s' % needs[n]", "needs[n][0]"),
    ('WhatLacks.test_a_missing_package_is_named_with_the_line_to_type', MAIN, 'sys.exit(str(why))', 'print(why, file=sys.stderr); sys.exit(0)'),
    ('WhatLacks.test_a_python_that_does_not_fit_is_told_so_at_both_ends', INIT, CHECK, 'pass'),
    ('WhatLacks.test_a_python_that_does_not_fit_is_told_so_at_both_ends', PINS, 'if not oldest <= tuple(', 'if not (0, 0) <= tuple('),
    ('WhatLacks.test_a_python_that_does_not_fit_is_told_so_at_both_ends', PINS, 'version_info[:2]) <= newest', 'version_info[:2]) <= (9, 9)'),
    ('WhatLacks.test_a_python_that_does_not_fit_is_told_so_at_both_ends', PINS, 'version_info[:2]) <= newest', 'version_info[:2]) < newest'),
    ('WhatLacks.test_a_python_that_does_not_fit_is_told_so_at_both_ends', PINS, "('py -' if", "('py -2.7 ' if"),
    ('WhatLacks.test_the_line_to_type_is_for_the_python_that_runs', PINS, 'if found and same(found) == same(sys.executable):', 'if True:'),
    ('WhatLacks.test_the_line_to_type_is_for_the_python_that_runs', PINS, 'if found and same(', 'if same('),
    ('WhatLacks.test_the_line_to_type_is_for_the_python_that_runs', PINS, "if ' ' not in sys.executable:", 'if True:'),
    ('WhatLacks.test_the_line_to_type_is_for_the_python_that_runs', PINS, "if os.name == 'nt' else line)", 'if True else line)'),
    ('WhatLacks.test_the_line_to_type_is_for_the_python_that_runs', PINS, "if os.name == 'nt' else 'python')", "if True else 'python')"),
    ('WhatLacks.test_a_missing_package_is_named_with_the_line_to_type', PINS, "' and '.join(filter", "', '.join(filter"),
    ('WhatLacks.test_what_only_some_programs_want_and_another_version_stop_nothing', PINS, 'text.split(BESIDE)', "(text, '')"),
    ('ThePage.test_it_says_what_is_here', HELP, 'body.replace("{start}", pins.start(tried))', 'body'),
    ('WhatLacks.test_an_old_python_can_read_that_far', INIT, 'def _program(program):', "ODD = lambda a: f'{a['b']}'\n\n\ndef _program(program):"),
    ('WhatLacks.test_an_old_python_can_read_that_far', PINS, 'BESIDE = ', 'match FILE:\n    case _:\n        pass\nBESIDE = '),
    ('WhatLacks.test_an_old_python_can_read_that_far', INIT, 'from . import pins as _pins', 'import tomllib\nfrom . import pins as _pins'),
    ('WhatLacks.test_any_other_fault_of_an_import_is_shown_whole', MAIN, "type(why).__name__ != 'Missing'", 'False'),
    ('WhatLacks.test_a_folder_that_a_package_left_behind_is_not_the_package', PINS, ' and spec.origin is not None', ''),
    ('WhatLacks.test_a_folder_that_a_package_left_behind_is_not_the_package', PINS, 'spec is not None and spec.origin is not None',
     'spec is None or spec.origin is not None'),
    ('WhatLacks.test_a_folder_that_a_package_left_behind_is_not_the_package', PINS, 'except ValueError:', 'except KeyError:'),
    ('WhatLacks.test_what_is_here_is_told_by_its_version', PINS, 'if not there(name):', 'if False:'),
    ('WhatLacks.test_what_is_here_is_told_by_its_version', PINS, "return 'another package'", 'return None'),
    ('WhatLacks.test_what_only_some_programs_want_and_another_version_stop_nothing', PINS, '(oldest, newest, tried), needs, _ = listed()',
     '(oldest, newest, tried), needs, rest = listed(); needs = {**needs, **rest}'),
    ('WhatLacks.test_what_only_some_programs_want_and_another_version_stop_nothing', PINS, 'if not there(name)]',
     'if here(name, needs[name][0]) != needs[name][1]]'),
    ('WhatLacks.test_the_check_loads_nothing_heavy', PINS, 'spec = importlib.util.find_spec(name)', 'spec = __import__(name).__spec__'),
    ('ThePage.test_plain_words_open_it', HELP, 'return words in PYTHON_ASKED or any(', 'return False and any('),
    ('ThePage.test_plain_words_open_it', HELP, 'words.lower().strip(', 'words.strip('),
    ('ThePage.test_plain_words_open_it', HELP, "' ?.!'), pins", "' '), pins"),
    ('ThePage.test_plain_words_open_it', HELP, ' or any(words in (name.lower(), package.lower())', ' or any(False'),
    ('ThePage.test_plain_words_open_it', HELP, "'ModuleNotFoundError, ImportError, import fails, set up the bench, setup, dependencies, virtual environment, venv, numpy, opencv, "
     "cv2, tifffile, pillow, scipy'", "''"),
    ('ThePage.test_it_says_what_is_here', HELP, 'has = pins.here(name, package)', 'has = version'),
    ('ThePage.test_it_says_what_is_here', HELP, "'not here' if has is None else ", ''),
    ('ThePage.test_it_says_what_is_here', HELP, 'to {newest[0]}.{newest[1]}; the tests', 'or newer; the tests'),
    ('ThePage.test_it_says_which_of_them_a_start_loads', HELP, 'every start loads five of them. pillow', 'every start loads them. pillow'),
    ('ThePage.test_the_first_screen_is_still_one_screen', HELP, "    out.append('')\n    for group in GROUPS[:-1]:",
     "    out += ['', '', 'What to install: python']\n    for group in GROUPS[:-1]:"),
    ('ThePage.test_the_first_screen_is_still_one_screen', HELP, ', python (what to install).', '.'),
)


def ran(test):
    done = subprocess.run([sys.executable, '-B', str(ROOT / SET), test], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    why = re.findall(r'^(?:\w+\.)*\w*(?:Error|Missing|Exception)\b.*', done.stderr, re.M)
    return done.returncode, why[-1][:150] if why else ''


bad = 0
for test, file, there, instead in OUT:
    path = ROOT / file
    whole = path.read_bytes()
    text = whole.decode('utf-8').replace('\r\n', '\n')
    if there not in text:
        sys.exit(f'{file} does not hold {there!r}')
    try:
        path.write_bytes(text.replace(there, instead, 1).encode('utf-8'))
        code, why = ran(test)
    finally:
        path.write_bytes(whole)
    after = ran(test)[0]
    bad += code == 0 or after != 0
    print(f'{"FAILS" if code else "PASSES, AND SHOULD NOT"} without, {"passes" if not after else "FAILS"} with | {test} | {file} | {why}')
print(f'{len(OUT) - bad} of {len(OUT)}')
sys.exit(bad)
