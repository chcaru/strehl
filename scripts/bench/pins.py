"""What the bench needs of Python, and one plain sentence where it is not there.

requirements.txt beside this file is the only list: the Pythons that fit, and each package with its version and the name that
the code imports. `ready` runs before anything of the bench is loaded. A Python that is too old reads this file and the
whole of __init__.py and __main__.py before it can say so: no grammar in the three that came after 3.8.
"""
import importlib
import importlib.util
import os
import re
import shutil
import sys

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'requirements.txt')
TYPED = 'scripts/bench/requirements.txt'                    # the same, as it is typed in the repository's folder
BESIDE = '# Only some'                                      # below this line stands what the bench starts without


class Missing(ImportError):
    """This PC's Python lacks what the bench needs. Its text is whole: `python scripts/bench` prints that and no more."""


def listed():
    """The Pythons that fit, and two dicts {imported name: (package, version)}: what the bench needs, and the rest. The first
    is ((3, 12), (3, 14), '3.12.10'): the oldest, the newest, and the one that the tests ran on."""
    with open(FILE, encoding='utf-8') as f:
        text = f.read()
    fits = re.search(r'^# Python (\d+)\.(\d+) to (\d+)\.(\d+)\. The sets of tests ran on ([\d.]+) ', text, re.M).groups()
    parts = [{name: (package, version) for package, version, name in re.findall(r'^([\w.-]+)==(\S+) +# import (\w+)$', part, re.M)}
             for part in text.split(BESIDE)]
    return ((int(fits[0]), int(fits[1])), (int(fits[2]), int(fits[3])), fits[4]), parts[0], parts[1]


def there(name):
    """Whether `name` could be imported. It is looked up and not loaded."""
    try:
        spec = importlib.util.find_spec(name)
    except ValueError:                                      # it is loaded, by somebody who gave it no spec
        return True
    return spec is not None and spec.origin is not None     # an empty folder that a package left has no origin


def pip(what):
    """The line that installs `what` into the Python that runs now. It has the path, where `python` would start another."""
    same = lambda file: os.path.normcase(os.path.abspath(file))
    found, line = shutil.which('python'), '%s -m pip install ' + what
    if found and same(found) == same(sys.executable):
        return line % 'python'
    if ' ' not in sys.executable:
        return line % sys.executable
    return ('& ' + line + '  (in cmd without the &)' if os.name == 'nt' else line) % ('"%s"' % sys.executable)


def start(tried):
    """What starts the Python that the tests ran on, where several are installed: py -3.12, or python3.12."""
    return ('py -' if os.name == 'nt' else 'python') + '.'.join(tried.split('.')[:2])


class Later:
    """A module that is slow to load and seldom used, loaded when something of it is first asked for."""

    def __init__(self, name):
        self._name = name

    def __getattr__(self, what):
        return getattr(importlib.import_module(self._name), what)


def ready():
    """Nothing where all is there. Else Missing, with what is lacking and the line to type."""
    (oldest, newest, tried), needs, _ = listed()
    if not oldest <= tuple(sys.version_info[:2]) <= newest:
        new = start(tried)
        raise Missing('The bench runs on Python %d.%d to %d.%d, and this one is %d.%d (%s). Get Python %s from python.org and type once  '
                      '%s -m pip install -r %s  and then always %s in place of python:  %s scripts/bench' % (
                          *oldest, *newest, *sys.version_info[:2], sys.executable, tried, new, TYPED, new, new))
    lacks = [name for name in needs if not there(name)]
    if lacks:
        names = [needs[n][0] + ('' if needs[n][0].lower() == n.lower() else ' (import %s)' % n) for n in lacks]
        raise Missing('The bench needs %s, which this Python (%s) lacks: type  %s' % (
            ' and '.join(filter(None, [', '.join(names[:-1]), names[-1]])), sys.executable,
            pip(' '.join('%s==%s' % needs[n] for n in lacks))))


def here(name, package):
    """The version of a package that is installed, 'another package' where its name comes from one, or None."""
    from importlib import metadata                          # for the page alone: it is slow beside the rest
    if not there(name):
        return None
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return 'another package'
