"""What the bench needs of Python, and one plain sentence where it is not there.

requirements.txt beside this file is the only list: the least Python, and each package with its version and the name that
the code imports. `ready` runs before anything of the bench is loaded. This file, and __init__.py down to that call,
are read by a Python that is too old, which has to be able to say so: no grammar here that came after 3.8.
"""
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
    """The least Python as (3, 12), and two dicts {imported name: (package, version)}: what the bench needs, and the rest."""
    with open(FILE, encoding='utf-8') as f:
        text = f.read()
    least = re.search(r'^# Python (\d+)\.(\d+) or newer', text, re.M)
    parts = [{name: (package, version) for package, version, name in re.findall(r'^([\w.-]+)==(\S+) +# import (\w+)$', part, re.M)}
             for part in text.split(BESIDE)]
    return (int(least.group(1)), int(least.group(2))), parts[0], parts[1]


def there(name):
    """Whether `name` could be imported. It is looked up and not loaded."""
    try:
        spec = importlib.util.find_spec(name)
    except ValueError:                                      # it is loaded, by somebody who gave it no spec
        return True
    return spec is not None and spec.origin is not None     # an empty folder that a package left has no origin


def python():
    """What to type for the Python that runs now: its path, where `python` would start another."""
    same = lambda file: os.path.normcase(os.path.abspath(file))
    found = shutil.which('python')
    if found and same(found) == same(sys.executable):
        return 'python'
    return sys.executable if ' ' not in sys.executable else ('& ' if os.name == 'nt' else '') + '"%s"' % sys.executable


def ready():
    """Nothing where all is there. Else Missing, with what is lacking and the line to type."""
    least, needs, _ = listed()
    if sys.version_info[:2] < least:
        new = ('py -%d.%d' if os.name == 'nt' else 'python%d.%d') % least
        raise Missing('The bench needs Python %d.%d or newer, and this one is %d.%d (%s): get a newer one from python.org and type  '
                      '%s -m pip install -r %s' % (*least, *sys.version_info[:2], sys.executable, new, TYPED))
    lacks = [name for name in needs if not there(name)]
    if lacks:
        names = [needs[n][0] + ('' if needs[n][0].lower() == n.lower() else ' (import %s)' % n) for n in lacks]
        raise Missing('The bench needs %s, which this Python (%s) lacks: type  %s -m pip install %s' % (
            ' and '.join(filter(None, [', '.join(names[:-1]), names[-1]])), sys.executable, python(),
            ' '.join('%s==%s' % needs[n] for n in lacks)))


def here(name, package):
    """The version of a package that is installed, 'another package' where its name comes from one, or None."""
    from importlib import metadata                          # for the page alone: it is slow beside the rest
    if not there(name):
        return None
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return 'another package'
