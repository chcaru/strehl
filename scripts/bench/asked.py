"""Which call answers a question that is asked in everyday words. The search of the help asks here. No call lives in this file.

A question is held against each call in three ways, and all count:

 1. Its words against the words of the call's page: a word that few calls have weighs more, and one in the small print a quarter.
 2. The whole question against each kept way of asking, those of asked.txt and the phrases of the page: the two nearest count.
 3. Its words against all ways of asking of a call together.

A word meets another in one of three ways: it is the same without its ending; it stands in one group with it in same-words.txt;
or it is one letter off. The sum is then multiplied by the share of the question's own words that the call meets, small
words weighing little: a question that a call meets only in "how do I" is about something else. What the bench does not do has
ways of asking too, so that "which battery" is told so and led to no call.

A call that is not found: write a dozen ways of asking for it into asked.txt. The numbers below were chosen by leaving each way
out of the file in turn and asking it; how they do is measured by experiments/agent-toolbox-build/find/ask.py.
"""
import functools
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
ENOUGH = 0.20                                   # of 1: under this nothing fits
SAME, TYPO, SMALL = 0.5, 0.6, 0.25             # what a word of the group, a slip of the finger and the small print weigh
PAGE, WAYS, ALL = 0.32, 0.20, 0.48              # the three ways above
MET = 0.6                                       # how hard the share of the question that a call meets bears on its score
LOW = 0.25                                      # what a small word weighs in the share of the question that a call meets
OUTSIDE_IS = '- '                               # how the name of such a thing begins in asked.txt
AS_WELL = 0.7                                   # and it counts only if it meets the question about as well as the best call does
BESIDE = 0.9                                    # a call this near to it is named, with a doubt; it is not told away
DOUBT, CLOSE, CLEAR = 0.4, 0.9, 0.7             # under DOUBT the first name is no more than a guess. So it is where the second lies
                                                # as CLOSE to it, unless the first is CLEAR: README.md of find/ has the counts
OUTSIDE = 1.3                                   # a way of asking for what the bench does not do has no page beside it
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
def groups():
    """{word: the numbers of its groups}"""
    out = {}
    for k, line in enumerate(l for l in (HERE / 'same-words.txt').read_text(encoding='utf-8').splitlines() if l and l[0] != '#'):
        for w in words(line):
            out.setdefault(w, set()).add(k)
    return out


@functools.cache
def ways():
    """({name: [a way of asking]}, {what the bench does not do: what to say then}), both from asked.txt."""
    asked, says, name = {}, {}, None
    for line in (HERE / 'asked.txt').read_text(encoding='utf-8').splitlines():
        if line.startswith('['):
            name = line.strip('[]')
            asked[name] = []
        elif line.startswith('say: '):
            says[name] = line[5:]
        elif line and line[0] != '#':
            asked[name].append(line)
    return asked, says


def one_off(a, b):
    """Is the one word the other with one letter wrong, missing, too many, or two changed about?"""
    if abs(len(a) - len(b)) > 1 or a[0] != b[0]:
        return False
    k = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[k + 1:] == b[k + 1:] or a[k:] == b[k + 1:] or a[k + 1:] == b[k:] or (a[k:k + 2] == b[k:k + 2][::-1] and a[k + 2:] == b[k + 2:])


class Asked:
    """All that can be found, made ready. `cards` is [(name, the words that count, those of the small print)]."""

    def __init__(self, cards):
        self.kept, self.says = ways()
        self.cards = {name: (set(words(f'{name} {much}')), set(words(little))) for name, much, little in cards}
        said = {name: [w.strip() for w in re.split(r'[,.?!:;]', much) if len(w.split()) > 1] for name, much, _ in cards}
        self.ways = [(name, w) for name in {**said, **self.kept} for w in dict.fromkeys([*self.kept.get(name, ()), *said.get(name, ())])]
        self.sets = [set(words(w)) for _, w in self.ways]
        have = {}                                          # word: the cards that have it, in one place or another
        for name, (much, _) in self.cards.items():
            for w in much:
                have.setdefault(w, set()).add(name)
        for (name, _), some in zip(self.ways, self.sets):
            for w in some:
                have.setdefault(w, set()).add(name)
        self.all = len(self.cards) + len(self.says)
        self.have = have
        self.little = set().union(*(l for _, l in self.cards.values())) if self.cards else set()

    def worth(self, w):
        """A word that every card has is worth little, and one that none has the most."""
        n = len(self.have.get(w, ()))
        return math.log((self.all + 1) / (n + 0.5)) / math.log(2 * self.all + 2) * (0.35 if w in FILLS else 1)

    def meant(self, w):
        """The word as the bench has it: itself, or the one that is a letter off."""
        if w in self.have or w in self.little or w in groups() or len(w) < 5 or w.isdigit():
            return w, 1
        near = [v for v in self.have if len(v) > 3 and one_off(w, v)]
        return (min(near), TYPO) if near else (w, 1)

    def held(self, question, but=None):
        """{name: (its page, the nearest way of asking, the second, all its ways together, ...)}, each 0 to 1, and the share
        of the question's own words that it meets. `but` is a way of asking that is not to count: for the tests."""
        group, asked = groups(), {}
        for w in dict.fromkeys(words(question)):
            v, share = self.meant(w)
            asked[v] = (self.worth(v) * share, self.worth(v))
        full = sum(whole for _, whole in asked.values()) or 1
        length = math.sqrt(sum(whole ** 2 for _, whole in asked.values())) or 1
        solid = {w: whole * (LOW if w in STILL else 1) for w, (_, whole) in asked.items()}

        def met(some):
            """[(the word, what it is worth, how well it is met)] of the words of the question"""
            near = {g for v in some for g in group.get(v, ())}
            return [(w, worth, 1 if w in some else SAME if group.get(w, set()) & near else 0) for w, (worth, _) in asked.items()]

        page = {name: sum(worth * max(m, SMALL * (w in little)) for w, worth, m in met(much)) / full
                for name, (much, little) in self.cards.items()}
        near, bag = {}, {}
        for (name, way), some in zip(self.ways, self.sets):
            if way == but:
                continue
            both = 0
            for w, worth, m in met(some):
                if m:
                    both += (worth * m) ** 2 if m == 1 else worth ** 2 * m
                    bag.setdefault(name, {}).setdefault(w, []).append(m * worth)
            if both:
                near.setdefault(name, []).append(both / length / (math.sqrt(sum(self.worth(v) ** 2 for v in some)) or 1))
        out = {}
        for name in {*page, *near}:
            best = sorted(near.get(name, ()), reverse=True)[:2] + [0, 0]
            all_ = sum(max(m) * (1 - 0.5 ** sum(x / max(m) for x in m)) for m in bag.get(name, {}).values()) / full
            much, little = self.cards.get(name, ((), ()))
            here = {g for v in much for g in group.get(v, ())}
            hit = sum(whole * max(min(1, max(bag.get(name, {}).get(w, [0])) / (asked[w][0] or 1)), 1 if w in much else SAME if group.get(w, set()) & here
                                  else SMALL * (w in little)) for w, whole in solid.items()) / (sum(solid.values()) or 1)
            out[name] = page.get(name), best[0], best[1], all_, hit
        return out

    def ask(self, question, but=None):
        """[(score, name)], the best first."""
        held = self.held(question, but)
        most = max((p[-1] for p in held.values() if p[0] is not None), default=0)
        return sorted(((score(*p), name) for name, p in held.items() if p[0] is not None or p[-1] >= AS_WELL * most), reverse=True)


def read(found):
    """What an answer may say of what `ask` found: (how sure, what the bench does not do or '', [(score, call)]). 'sure'; 'doubt', where
    the first call is a guess; 'outside', where the question is about something else; 'nothing', where all is too weak."""
    calls = [(s, name) for s, name in found if not name.startswith(OUTSIDE_IS) and s > 0]
    out, about = next(((s, name) for s, name in found if name.startswith(OUTSIDE_IS)), (0, ''))
    call = calls[0][0] if calls else 0
    if max(call, out) < ENOUGH:
        return 'nothing', '', calls
    if out > call and call < BESIDE * out:
        return 'outside', about, calls
    near = about if out >= BESIDE * call else ''
    second = calls[1][0] if len(calls) > 1 else 0
    return 'doubt' if near or call < DOUBT or second >= CLOSE * call and call < CLEAR else 'sure', near, calls


def score(page, first, second, all_, hit):
    way = 0.75 * first + 0.25 * second
    whole = PAGE * page + WAYS * way + ALL * all_ if page is not None else OUTSIDE * ((PAGE + WAYS) * way + ALL * all_)
    return whole * hit ** MET
