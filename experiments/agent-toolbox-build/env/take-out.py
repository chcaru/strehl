"""Take each cure out, run its test, and put the cure back: each test has to fail. python take-out.py, on a clean tree."""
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
    ('TheList.test_the_least_python_is_enough_for_every_package', LIST, 'Python 3.12 or', 'Python 3.11 or'),
    ('WhatLacks.test_a_missing_package_is_named_with_the_line_to_type', INIT, CHECK, 'pass'),
    ('WhatLacks.test_an_old_python_is_told_so', INIT, CHECK, 'pass'),
    ('WhatLacks.test_an_old_python_can_read_that_far', PINS, 'BESIDE = ', 'match FILE:\n    case _:\n        pass\nBESIDE = '),
    ('WhatLacks.test_an_old_python_can_read_that_far', INIT, 'from . import pins as _pins', 'import tomllib\nfrom . import pins as _pins'),
    ('WhatLacks.test_any_other_fault_of_an_import_is_shown_whole', MAIN, "type(why).__name__ != 'Missing'", 'False'),
    ('WhatLacks.test_a_folder_that_a_package_left_behind_is_not_the_package', PINS, ' and spec.origin is not None', ''),
    ('WhatLacks.test_what_only_some_programs_want_and_another_version_stop_nothing', PINS, 'least, needs, _ = listed()',
     'least, needs, rest = listed(); needs = {**needs, **rest}'),
    ('WhatLacks.test_what_only_some_programs_want_and_another_version_stop_nothing', PINS, 'if not there(name)]',
     'if here(name, needs[name][0]) != needs[name][1]]'),
    ('WhatLacks.test_the_check_loads_nothing_heavy', PINS, 'spec = importlib.util.find_spec(name)', 'spec = __import__(name).__spec__'),
    ('ThePage.test_plain_words_open_it', HELP, 'return words in PYTHON_ASKED or any(', 'return False and any('),
    ('ThePage.test_plain_words_open_it', HELP, "'ModuleNotFoundError, ImportError, import fails, dependencies, virtual environment, venv, numpy, opencv, "
     "cv2, tifffile, pillow, scipy'", "''"),
    ('ThePage.test_it_says_what_is_here', HELP, 'has = pins.here(name, package)', 'has = version'),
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
sys.exit(bad)
