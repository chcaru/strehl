"""The forms of the search that were weighed, each as the text of another asked.py with a few lines changed. `form(name)` gives its module.

FORMS: today; worth, usual: one of the two places where the number of calls enters, held at a fixed number; both; sharing: the usual share of a
word counted over the calls that share a word with the question alone; spoken: the number of calls that have the commonest word in place of
the number of calls; most: a fixed number, less by the share of the spoken calls that have the word. BASE names a tree with the asked.py that they start from."""
import os
import pathlib
import types

from common import A, TREE

BASE = pathlib.Path(os.environ.get('DOUBT_BASE') or TREE) / 'scripts/bench/asked.py'
WORTH = 'self.worth = np.log((len(self.names) + 1) / (with_it + 0.5)) / math.log(2 * len(self.names) + 2)'
USUAL = 'usual = often.mean(0)'
FIXED_WORTH = 'self.worth = np.log(np.maximum((MANY + 1) / (with_it + 0.5), 1)) / math.log(2 * MANY + 2)'
FORMS = {
    'today': {},
    'worth': {WORTH: FIXED_WORTH},
    'usual': {USUAL: 'usual = often.sum(0) / MANY'},
    'both': {WORTH: FIXED_WORTH, USUAL: 'usual = often.sum(0) / MANY'},
    'spoken': {WORTH: 'spoken = self.spoken = int(with_it.max(initial=1))\n        self.worth = np.log((spoken + 1) / (with_it + 0.5)) / math.log(2 * spoken + 2)',
               USUAL: 'usual = often.sum(0) / self.spoken'},
    'most': {WORTH: FIXED_WORTH + ' * (1 - with_it / (with_it.max(initial=1) + 1))', USUAL: 'usual = often.sum(0) / MANY'},
    'sharing': {WORTH: FIXED_WORTH, USUAL: 'usual = often.sum(0) / max((often > 0).any(1).sum(), 1)'},
}


def form(name, many=82, **constants):
    text = BASE.read_text(encoding='utf-8')
    for old, new in FORMS[name].items():
        assert text.count(old) == 1, (name, old)
        text = text.replace(old, new)
    made = types.ModuleType(f'bench.asked_{name}_{many}')
    made.__file__, made.__package__, made.MANY = str(TREE / 'scripts/bench/asked.py'), 'bench', many
    exec(compile(text, f'asked.py as {name}', 'exec'), made.__dict__)
    for k, v in constants.items():
        assert hasattr(made, k), k
        setattr(made, k, v)
    return made
