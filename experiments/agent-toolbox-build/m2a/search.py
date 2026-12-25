"""How often does `shelf` name a fitting tool first, or among three? The 41 complaints of agent-toolbox-4/shelf/find.py.

    python -B search.py          (from any folder; standard library, no network)

Asked of the 28 draft cards of that test, and of the shelf as it stands, under four rules each. A weak test: the wanted tools were
typed by the author of the draft cards, and the shelf's cards were written by somebody who had read them.
"""
import contextlib
import io
import pathlib
import runpy
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / 'scripts'))
from bench import shelf as S                                                                     # noqa: E402

sys.argv = ['find.py', REPO.as_posix()]
with contextlib.redirect_stdout(io.StringIO()):
    old = runpy.run_path(str(REPO / 'experiments/agent-toolbox-4/shelf/find.py'))
NOW = {'wide-from-fine': 'split', 'hue-ceiling': 'pure', 'fade-to-white': 'roll-off', 'fill-place': 'dust-list',
       'outline-by-structure': 'outline', 'outline-by-colour': 'outline', 'even-halves': 'light-map', 'mend-level': 'mend',
       'haze-rule': 'haze', 'strike-reject': 'strikes', 'contrast-floor': 'fine-floor'}
GONE = {'peek', 'tiles-with-margin', 'bar', 'render-driver', 'compare-masters', 'steps-at-a-place'}     # calls of the bench now


class Draft:
    """A draft card with the names that the search reads."""
    kind, worse, accused = 'tool', False, False

    def __init__(self, c):
        self.name, self.words, self.failed = c['name'], f"{c['answers']} {c['held']}", c['failed']
        self.voices = [('its author', self.failed, True)]

    def harm(self):
        return self.failed


def count(things, wanted, demote):
    first = three = n = 0
    for (question, _), want in zip(old['Q'], wanted):
        if want:
            near = S._near(things, question)
            if demote:
                near = [e for e in near if not e.worse] + [e for e in near if e.worse]
            at = next((i for i, e in enumerate(near) if e.name in want), 99)
            n, first, three = n + 1, first + (at == 0), three + (at < 3)
    return f'first {first:2} of {n}, in three {three:2} of {n}'


drafts = [Draft(c) for c in old['cards']]
as_typed = [set(v.split()) for _, v in old['Q']]
today = [{NOW.get(w, w) for w in v if w not in GONE} for v in as_typed]
both, same = S._asked, lambda words: (S_asked(words)[0], [])
S_asked = both
for title, things, wanted in (('28 draft cards', drafts, as_typed), (f'{len(S.cards())} cards of the shelf', list(S.cards().values()), today)):
    for same_words in (True, False):
        S._asked = both if same_words else same
        for demote in (True, False):
            print(f"{title:24} {'with' if same_words else 'no  '} same-words, {'harm last' if demote else 'one order'}: "
                  f'{count(things, wanted, demote)}')
