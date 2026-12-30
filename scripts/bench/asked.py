"""Which call answers a question that is asked in everyday words. The search of the help asks here. No call lives in this file.

A question is held against each call in several ways (`Asked.held`, and SIGNS names them):

 1. Its words against the page of the call and against all ways of asking for it together. A word that few calls have weighs more, one
    in the small print a quarter.
 2. The whole question against each kept way of asking, those of asked.txt and the phrases of the page: the five nearest count, so that
    one odd way takes little.
 3. Its words in their order: each pair of neighbours, and the first and the last word, against the pairs in the ways of asking.
 4. How often a word stands among the ways of this call, and how often among those of the others: a word that all calls are asked with
    leads to none, and a call with many ways of asking gains nothing by their number.
 5. The share of the question's own words that the call meets, small words weighing little: a question that a call meets only in "how do
    I" is about something else.

A word meets another in one of three ways: it is the same without its ending; it stands in one group with it in same-words.txt;
or it is one letter off. What the bench does not do has ways of asking too, so that "which battery" is told so and led to no call.

What a chance is worth: a first name held for .7 is right about seven times in ten, on ways of asking that are left out. It moves with every
new call, for a word weighs by the number of calls that have it, against the number of all. That is no fault to mend by a fixed number: such a
search lost right answers as the calls grew, see experiments/agent-toolbox-build/doubt/README.md. So an answer that lies at SURE steps over it
now and then, and a lane is judged by what `taken` lists and by no share.

The signs are weighed into a chance for each call, and all chances add up to 1. The weights stand in WEIGHTS. They were fitted by
experiments/agent-toolbox-build/find/weights.py on the ways of asking alone, each asked with itself left out, and never on a kept question.
A call that is not found: write a dozen ways of asking for it into asked.txt. The weights need no new fit then.
What new ways take from other calls: python scripts/asked.py taken.
"""
import functools
import math
import pathlib
import re

import numpy as np

from .acts import act

HERE = pathlib.Path(__file__).resolve().parent
SAME, TYPO, SMALL = 0.5, 0.6, 0.25             # what a word of the group, a slip of the finger and the small print weigh
LOW = 0.25                                      # what a small word weighs in the share of the question that a call meets
NEAREST = 5                                     # ways of asking of a call that a question is held against as a whole
OUTSIDE_IS = '- '                               # how the name of what the bench does not do begins in asked.txt
# What a question and a call have in common, and what each sign weighs. The three with `outside` are of what the bench does not do alone.
SIGNS = 'met pairs nearest together together_met often shared outside outside_met'.split()
WEIGHTS = dict(zip(SIGNS, (6.29, 26.72, 3.13, 5.38, -4.39, 1.06, -3.80, 2.57, -2.41)))
SURE = 0.5                                      # a first name that is likelier wrong than right is called a guess
ENOUGH = 0.1                                    # under this chance nothing fits
OUTSIDE = 0.3                                   # what the bench does not do is told where it is this likely, and likelier than the best call
FILLS = set('a an the is are was were be been am it its of to in on at for and or that this these those with as by do does did i me my we '
            'our you your he she they them his her their there here so too very just please some any would could should can will shall '
            'have has had get got want need like'.split())
QUIET = FILLS | set('how what which where when who whom whose why if then than not no yes one ones out off up down over under about again only also '
                    'all every each both more most much many few less least now still ever never always make made do done go going come came '
                    'let give take put use used work thing things way something anything nothing everything someone somebody anybody everybody '
                    'yet already before after since until while from into through between without within back seem seems shall think know maybe perhaps '
                    'really actually quite rather almost probably suddenly okay ok hello sorry wonder hope guess suppose feel happen happens '
                    'happened become became tell mean means especially completely totally exactly properly somehow somewhere anywhere else such '
                    'around keep keeps start look looks looking say says find bit little lot kind sort own next last first two three'.split())
ENDS = ('ings', 'ing', 'edly', 'ed', 'ies', 'es', 's', 'ly', 'er', 'e', 'y')


# Their end is no ending: a printer is no print, and a letter does not let.
AS_THEY_ARE = set('printer letter better number user later former matter master corner order under over after other never ever computer '
                  'glasses always species series lens news this does'.split())


@functools.cache
def stem(word):
    for end in () if word in AS_THEY_ARE else ENDS:
        if word.endswith(end) and len(word) - len(end) >= 3:
            word = word[:-len(end)]
            break
    return word[:-1] if len(word) > 3 and word[-1] == word[-2] else word


def words(text):
    """The words of a text without their endings, in order, small words too. A number is a number, whichever it is."""
    text = re.sub(r"n't\b", ' not', text.lower().replace('\u2019', "'"))
    text = re.sub(r"'(s|re|ll|ve|d|m)\b", '', text).replace('e-mail', 'email')
    return ['0' if w.isdigit() else w if w in FILLS else stem(w) for w in re.findall(r'[a-z0-9]+', text) if len(w) > 1 or w.isdigit()]


STILL = {'0'} | {w if w in FILLS else stem(w) for w in QUIET}


@functools.cache
def groups(text=None):
    """{word: the numbers of its groups}, from same-words.txt or from the text of another."""
    out = {}
    text = (HERE / 'same-words.txt').read_text(encoding='utf-8') if text is None else text
    for k, line in enumerate(l for l in text.splitlines() if l and l[0] != '#'):
        for w in words(line):
            out.setdefault(w, set()).add(k)
    return out


@functools.cache
def ways(text=None):
    """({name: [a way of asking]}, {what the bench does not do: what to say then}), from asked.txt or from the text of another."""
    asked, says, name = {}, {}, None
    for line in ((HERE / 'asked.txt').read_text(encoding='utf-8') if text is None else text).splitlines():
        if line.startswith('['):
            name = line.strip('[]')
            asked[name] = []
        elif line.startswith('say: '):
            says[name] = line[5:]
        elif line and line[0] != '#':
            asked[name].append(line)
    return asked, says


@functools.lru_cache(maxsize=100_000)
def _spelt(way):
    return tuple(words(way))


def one_off(a, b):
    """Is the one word the other with one letter wrong, missing, too many, or two changed about?"""
    if abs(len(a) - len(b)) > 1 or a[0] != b[0]:
        return False
    k = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[k + 1:] == b[k + 1:] or a[k:] == b[k + 1:] or a[k + 1:] == b[k:] or (a[k:k + 2] == b[k:k + 2][::-1] and a[k + 2:] == b[k + 2:])


def phrases(text):
    """What stands between the commas and the stops of a page."""
    return [w.strip() for w in re.split(r'[,.?!:;]', text) if w.strip()]


class Asked:
    """All that can be found, made ready. `cards` is [(name, the words that count, those of the small print)]. `asked` and `same`: the text
    of another asked.txt and same-words.txt, for taken.py."""

    def __init__(self, cards, asked=None, same=None):
        self.kept, self.says = ways() if asked is None else ways(asked)
        self.cards = {name: (set(words(f'{name} {much}')), set(words(little))) for name, much, little in cards}
        said = {name: [w for w in phrases(much) if len(w.split()) > 1] for name, much, _ in cards}
        self.ways = [(name, w) for name in {**said, **self.kept} for w in dict.fromkeys([*self.kept.get(name, ()), *said.get(name, ())])]
        self.names = list(dict.fromkeys([*(name for name, _ in self.ways), *self.cards, *self.says]))    # in the order of the ways
        self.group = groups() if same is None else groups(same)
        spelt, place = [_spelt(w) for _, w in self.ways], {name: k for k, name in enumerate(self.names)}
        self.known = {w: k for k, w in enumerate(dict.fromkeys(w for some in (*spelt, *(p for c in self.cards.values() for p in c), self.group) for w in some))}
        self.own = np.array([place[name] for name, _ in self.ways], int)       # whose each way of asking is
        self.many = np.bincount(self.own, minlength=len(self.names))
        # Which ways have a word: a list for each word, and never a table of all ways by all words, which grows with the square of the file.
        rows, cols = np.array([(k, self.known[w]) for k, some in enumerate(spelt) for w in set(some)], int).reshape(-1, 2).T
        order = np.argsort(cols, kind='stable')
        self._ways_of, self._from = rows[order], np.searchsorted(cols[order], np.arange(len(self.known) + 1))
        much, little = np.zeros((2, len(self.names), len(self.known)), bool)
        for name, both in self.cards.items():
            for page, some in zip((much, little), both):
                page[place[name], [self.known[w] for w in some]] = 1
        with_it = much.copy()
        with_it[self.own[rows], cols] = True
        with_it = with_it.sum(0)                                                # how many have a word, in one place or another
        self.spelt = with_it > 0
        self.worth = np.log((len(self.names) + 1) / (with_it + 0.5)) / math.log(2 * len(self.names) + 2)
        self.worth *= [0.35 if w in FILLS else 1 for w in self.known]           # one that every card has is worth little, one that none has the most
        self.solid = self.worth * [LOW if w in STILL else 1 for w in self.known]
        together = {}
        for w, some in self.group.items():
            for g in some:
                together.setdefault(g, set()).add(self.known[w])
        self.others = {self.known[w]: sorted(set().union(*(together[g] for g in some)) - {self.known[w]}) for w, some in self.group.items()}
        self.much, self.small = much, little
        self.little = little.any(0)
        self.long = np.sqrt(np.bincount(rows, self.worth[cols] ** 2, len(self.ways)))
        self.pairs = {}
        for k, some in enumerate(spelt):
            for pair in _pairs(some):
                self.pairs.setdefault(pair, []).append(k)
        self.inside = np.array([name in self.cards for name in self.names], bool)

    def _by_name(self, rows):
        """The sum of the rows of each name: its ways of asking lie together."""
        out, some = np.zeros((len(self.names), rows.shape[1])), self.many > 0
        if some.any():
            out[some] = np.add.reduceat(rows, np.searchsorted(self.own, np.flatnonzero(some)), 0)
        return out

    def _column(self, k):
        """Of one word: the ways of asking that have it, those that have another of its group, and what each page counts it for."""
        near = self.others.get(k, [])
        has, like = np.zeros((2, len(self.ways)), np.float32)
        has[self._ways_of[self._from[k]:self._from[k + 1]]] = 1
        for n in near:
            like[self._ways_of[self._from[n]:self._from[n + 1]]] = 1
        return has, like, np.maximum.reduce([self.much[:, k], SAME * self.much[:, near].any(1), SMALL * self.small[:, k]])

    def meant(self, w):
        """The word as the bench has it: itself, or the one that is a letter off."""
        k = self.known.get(w)
        if k is not None and (self.spelt[k] or self.little[k] or w in self.group) or len(w) < 5 or w.isdigit():
            return w, 1
        near = [v for v, k in self.known.items() if self.spelt[k] and len(v) > 3 and one_off(w, v)]
        return (min(near), TYPO) if near else (w, 1)

    def _met(self, question):
        """The words of a question that somebody has: (where they stand in `known`, how far a slip lowers each, what each is worth, the ways of
        asking that have it, those that have another of its group, what each page counts it for), and (the words that nobody has, how many of
        them are small, what they weigh against all)."""
        asked = [self.meant(w) for w in dict.fromkeys(words(question))]
        at = np.array([self.known[v] for v, _ in asked if v in self.known], int)
        strange = [v for v, _ in asked if v not in self.known]
        small = sum(v in STILL for v in strange)
        some = [np.stack(c, 1) for c in zip(*map(self._column, at.tolist()))] or [np.zeros((n, 0)) for n in (len(self.ways), len(self.ways), len(self.names))]
        return (at, np.array([s for v, s in asked if v in self.known]), self.worth[at], *some), (len(strange), small, len(strange) - small + 0.35 * small)

    def _like(self, has, like, worth, share, lost):
        near = ((np.maximum(has, math.sqrt(SAME) * like) * worth * share) ** 2).sum(1)
        return near / np.maximum(math.sqrt((worth ** 2).sum() + lost) * self.long, 1e-6)

    def nearness(self, question):
        """How like the whole question each of `ways` is by the very words in it, up to 1."""
        (_, share, worth, has, like, _), (_, _, lost) = self._met(question)
        return self._like(has, 0 * like, worth, share, lost)

    def held(self, question, without=()):
        """[a name, a sign]: what the question has in common with each of `names`. `without`: places in `ways` that are not to count."""
        (at, share, worth, has, like, page), (strange, small, lost) = self._met(question)
        out = dict.fromkeys(SIGNS, np.zeros(len(self.names)))
        if not len(at):
            return np.stack([out[s] for s in SIGNS], 1)
        counts = np.ones(len(self.ways), bool)
        counts[list(without)] = False
        has, like, own = has * counts[:, None], like * counts[:, None], self.own
        many = self.many - np.bincount(own[~counts], minlength=len(self.names))
        full = worth.sum() + lost
        weight = worth * share / full
        itself, alike = self._by_name(has), self._by_name(like)

        out['together'] = np.maximum(1 - 0.5 ** itself, SAME * (1 - 0.5 ** alike)) @ weight

        near = self._like(has, like, worth, share, lost)
        order = np.lexsort((-near, own))
        rank = np.arange(len(own)) - np.searchsorted(own[order], own[order])
        out['nearest'] = np.bincount(own[order], near[order] * (rank < NEAREST), len(self.names)) / NEAREST

        solid = self.solid[at]
        here = np.maximum(page, np.where(itself > 0, 1, SAME * (alike > 0)))
        out['met'] = here @ solid / (solid.sum() + strange - small + 0.35 * LOW * small)

        often = (itself + 2 * (page == 1)) / (many + 3)[:, None]                 # a word of the page counts as two ways of asking with it
        usual = often.mean(0)
        out['often'] = np.log((often + 0.15 * usual + 0.002) / (usual + 0.002)) @ weight
        out['shared'] = np.sqrt(often / np.maximum(often.sum(0), 1e-9)) @ weight

        pairs = _pairs(words(question))
        for pair in pairs:
            rows = [k for k in self.pairs.get(pair, ()) if counts[k]]
            here = np.log1p(20 * np.bincount(own[rows], minlength=len(self.names)) / (many + 12))
            out['pairs'] = out['pairs'] + here / len(pairs) / math.log(2 + len(rows))       # "how do" says less than "blown out"

        out['together_met'] = out['together'] * out['met']
        out['outside'] = 1. * ~self.inside
        out['outside_met'] = out['outside'] * out['met']
        return np.stack([out[s] for s in SIGNS], 1)

    def ask(self, question, but=None, without=()):
        """[(the chance that this is it, name)], the best first. `but`: a way of asking that is not to count, for the tests."""
        held = self.held(question, [*without, *(k for k, (_, w) in enumerate(self.ways) if w == but)] if but else without)
        meets = held[:, SIGNS.index('met')] > 0
        out = Found()
        out.act = act(question) if 'guards' in self.names else ''
        if not meets.any():
            return out
        sums = held[meets] @ [WEIGHTS[s] for s in SIGNS]
        chance = np.exp(sums - sums.max())
        out.extend(sorted(zip((chance / chance.sum()).tolist(), (n for n, m in zip(self.names, meets) if m)), reverse=True))
        return out


def _pairs(spelt):
    """The neighbours in a question, its beginning and its end among them."""
    return set(zip(['^', *spelt], [*spelt, '$']))


EVEN_SO = 0.15                              # a call this likely is named where the question is told to be about something else
NAMED, FURTHER = 0.02, 0.08                 # a second and a third call are named that are right once in fifty times, a fourth and a fifth once in twelve


def named(how, calls):
    """[(chance, call)]: which of the calls that `read` gives an answer names."""
    best = [f for k, f in enumerate(calls[:5]) if f[0] >= (NAMED if k < 3 else FURTHER) or not k]
    return [f for f in best[:3] if f[0] >= EVEN_SO] if how == 'outside' else best      # outside, a call that scores well is named even so


class Found(list):
    """What `Asked.ask` gives: [(chance, name)], and `act`, what the question wants to do that cannot be taken back."""
    act = ''


def read(found):
    """What an answer may say of what `ask` found: (how sure, what the bench does not do or '', [(chance, call)]). 'sure'; 'doubt', where
    the first call is likelier wrong than right; 'outside', where the question is about something else; 'nothing', where all is too weak.
    Two rules of form stand over the chances. A question that names an act which cannot be taken back is led to `guards` first. And no answer says
    that nothing fits above the name of `guards`: where it would be named, it stands first and the answer is a guess."""
    calls = [(s, name) for s, name in found if not name.startswith(OUTSIDE_IS) and s > 0]
    others = [(s, name) for s, name in found if name.startswith(OUTSIDE_IS) and s > 0]
    call, out = calls[0][0] if calls else 0, sum(s for s, _ in others)
    how = 'outside' if out >= OUTSIDE and out > call else 'nothing' if call < ENOUGH else 'sure' if call >= SURE else 'doubt'
    if getattr(found, 'act', '') or how in ('outside', 'nothing') and any(name == 'guards' for _, name in named(how, calls)):
        own = next((s for s, name in calls if name == 'guards'), 0)
        calls = [(max(own, call), 'guards'), *(f for f in calls if f[1] != 'guards')]
        how = 'sure' if how == 'sure' else 'doubt'
    about = others[0][1] if others and (how == 'outside' or how != 'nothing' and others[0][0] >= ENOUGH) else ''
    return how, about, calls
