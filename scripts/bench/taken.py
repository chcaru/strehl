"""taken: which kept question a new way of asking takes from another call, and which line did it. For a lane, before it hands back.

It holds two trees side by side, the lane's and the one that it began from, asks both every kept question, and goes back from each question
that was lost to the lines that are new: a way of asking in asked.txt, a phrase of a page, a line of same-words.txt. A line is named because
the question comes back when that line alone is taken out and everything is made anew, or, where no line does it alone, the fewest that do.

An answer can also change its voice: sure of a wrong name now, or no longer sure of a right one. And a search can move because there is more in
it, whatever that says. So each such answer is asked once more of a control: the tree before, with as many new lines and calls in words that
nobody has (`Lines.foreign`). What the control does not do was done by the lane's own words, and by what it took out."""
import argparse
import ast
import contextlib
import ctypes
import functools
import heapq
import io
import itertools
import json
import math
import os
import pathlib
import re
import subprocess
import sys
import tarfile
import tempfile

import psutil

from . import held
from .asked import OUTSIDE_IS, STILL, Asked, named, phrases, read, words

ROOT = pathlib.Path(__file__).resolve().parents[2]
SETS = 'experiments/agent-toolbox-build/find'
TEST = 'scripts/test-help.py'
WANTED = ('scripts/bench', TEST, held.LIST, SETS, 'shelf', 'studies', 'finishes', 'docs/proposals/agent-toolbox-4', 'crates/strehl-cli/src/switches.toml')
FELL = 0.1                              # so much less likely than before, and a question that is still answered is named as nearly taken. And an answer
                                        # that became sure and wrong, or a guess, holds a lane where its own words did so much of it: a smaller step
                                        # over the line at one half is told. Whoever is held by it does not change it
TIE = 0.01                              # where no name moved by so much, the answer was a tie before
SETTLED = ('Each named answer is settled in one of three ways: the lane narrows its line; or its reader, not the lane, finds that the new call does answer, and '
           'adds it to the key; or the reader finds a tie, where no name moved by a hundredth. What is settled by none of these bars the merge.')
NOUGHT = 5e-4                           # a push of a chance under this is none
CHANCES = 'experiments/agent-toolbox-build/doubt/chances.txt'       # how likely each right answer was when the weights were fitted last
CLOSE = 0.6                             # a new way as like as this to a kept question is named, whatever it takes
ROOM_GB = 2.0                           # of memory, for this and the programs that it starts. Windows gives them no more, and it ends in words
BUILDS = 500                            # so often the search is made anew to find a line. What is left then is named without its line
WEIGHED = 40                            # new lines that are tried one by one for a question: those that share the most with it
MOST = 6                                # more lines than this together are no answer

# What runs in each tree, with that tree's own bench: what its pages say, and what its own search answers.
OWN = '''
import contextlib, io, json, sys
sys.path.insert(0, sys.argv[1])
import bench
from bench import asked
H = sys.modules['bench.help']
cards = [(name, f'{sentence}, {said}', little) for kind, name, sentence, said, little in H._cards() if kind != 'word']
asker = asked.Asked(cards)
questions, of_tests = json.load(sys.stdin)
answers = [asked.read(asker.ask(q)) for q in questions]
texts = []
for q in of_tests:
    with contextlib.redirect_stdout(io.StringIO()) as said:
        bench.help(q)
    texts.append(said.getvalue())
json.dump([cards, [[how, [n for _, n in calls[:3]], calls[0][0] if calls else 0] for how, _, calls in answers], texts], sys.stdout)
'''


class Tree:
    """One side: `cards`, `asked` and `same`, the texts that the search is made of, `answers`, what its own search says,
    `texts`, what its help prints for the questions of the test sets."""

    def __init__(self, folder, questions, of_tests=()):
        self.folder = pathlib.Path(folder)
        with tempfile.TemporaryDirectory(prefix='bench-taken-') as apart:       # another tree's code runs: no settings of a person, and no BENCH_ at all
            text = {name: value for name, value in os.environ.items() if not name.upper().startswith('BENCH_')}
            text |= {'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'} | dict.fromkeys(('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP'), apart)
            done = subprocess.run([sys.executable, '-c', OWN, str(self.folder / 'scripts')], input=json.dumps([questions, list(of_tests)]), capture_output=True, text=True,
                                  encoding='utf-8', env=text)
        if done.returncode and 'MemoryError' in done.stderr:
            raise MemoryError(f'the bench of {folder} met it')
        if done.returncode:
            raise ValueError(f'the bench of {folder} does not start: {done.stderr.strip()[-600:]}')
        cards, self.answers, self.texts = json.loads(done.stdout)
        self.cards = [tuple(c) for c in cards]
        self.asked, self.same = ((self.folder / 'scripts/bench' / f).read_text(encoding='utf-8') for f in ('asked.txt', 'same-words.txt'))
        self.code = (self.folder / 'scripts/bench/asked.py').read_text(encoding='utf-8')


def kept(folder):
    """{set: [(question, the calls that answer it)]} of a tree: PHRASES of its test, and the sets beside the measurement."""
    folder = pathlib.Path(folder)
    tree = ast.parse((folder / TEST).read_text(encoding='utf-8'))
    mine = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'PHRASES'))
    out = {'kept': [(q, calls.split()) for _, wishes, _ in mine for q, calls in wishes.items()] + [(q, []) for *_, none in mine for q in none]}
    for f in sorted((folder / SETS).glob('*.txt')):
        if f.name.startswith(('build-', 'held-', 'near-')):
            rows = [line.split(' | ') for line in f.read_text(encoding='utf-8').splitlines() if line and line[0] != '#']
            out[f.stem] = [(q, [c for c in calls.split() if c != 'none' and not c.startswith('shelf:')])
                           for q, calls, *_ in rows if not all(c.startswith('shelf:') for c in calls.split())]
    return out


def _git(tree, *what, **how):
    return subprocess.run(['git', '-C', str(tree), *what], capture_output=True, **how)


@contextlib.contextmanager
def before(tree, against):
    """(the folder of the tree that the lane began from, what it is called). `against`: a folder, or a name of git; None is main."""
    if against and pathlib.Path(against).is_dir():
        yield pathlib.Path(against), str(against)
        return
    for name in [against] if against else ['main', 'origin/main']:
        base = _git(tree, 'merge-base', name, 'HEAD', text=True)
        if base.returncode == 0:
            break
    else:
        raise ValueError(f'git knows no {against or "main"} at {tree}. Name a commit or a folder with --against')
    base = base.stdout.strip()
    newer = _git(tree, 'rev-list', '--count', f'{base}..{name}', '--', 'scripts/bench', TEST, SETS, text=True).stdout.strip()
    with whole(tree, base) as folder:
        yield folder, f'{base[:9]}, where this tree left {name}' + (
            f'. {name} HAS {newer} NEWER COMMITS to the bench or its questions: merge it, and ask again' if newer not in ('', '0') else '')


@contextlib.contextmanager
def whole(tree, commit):
    """What the search is made of, as a commit has it, in a folder among the temporary files that goes again."""
    there = [p for p in WANTED if _git(tree, 'cat-file', '-e', f'{commit}:{p}').returncode == 0]
    with tempfile.TemporaryDirectory(prefix='bench-taken-', ignore_cleanup_errors=True) as t:
        with tarfile.open(fileobj=io.BytesIO(_git(tree, 'archive', commit, *there, check=True).stdout)) as tar:
            tar.extractall(t, filter='data')
        yield pathlib.Path(t)


class Enough(Exception):
    """The search was made anew as often as it may be."""


class Lines:
    """The new lines of a lane, and the search without some of them. `all`: [(kind, name, text)]; kinds are 'way' and 'phrase', new ones;
    'gone way' and 'gone phrase', taken out; 'print', the small print of a page; 'group' and 'gone group', lines of same-words.txt."""

    def __init__(self, old, new):
        self.old, self.new, self.built = old, new, 0
        was, now = ({name: (phrases(much), little) for name, much, little in t.cards} for t in (old, new))
        kept_was, kept_now = (_blocks(t.asked) for t in (old, new))
        self.all = [('way', n, w) for n, some in kept_now.items() for w in some if w not in kept_was.get(n, ())]
        self.all += [('gone way', n, w) for n, some in kept_was.items() for w in some if w not in kept_now.get(n, ())]
        for n in now:
            before_, little = was.get(n, ([], ''))
            self.all += [('phrase', n, w) for w in dict.fromkeys(now[n][0]) if w not in before_]
            self.all += [('gone phrase', n, w) for w in dict.fromkeys(before_) if w not in now[n][0]] if n in was else []
            self.all += [('print', n, '')] if set(words(little)) != set(words(now[n][1])) else []
        lines = [[l for l in t.same.splitlines() if l and l[0] != '#'] for t in (old, new)]
        self.all += [('group', '', l) for l in lines[1] if l not in lines[0]] + [('gone group', '', l) for l in lines[0] if l not in lines[1]]

    def without(self, some=()):
        """The search as the lane has it, but for these lines."""
        return self._make(frozenset(some)) if some else self.whole

    @functools.cached_property
    def whole(self):
        return self._make(())

    def _make(self, *what):
        """A search made anew. None is kept: hundreds of them once took all the memory of a PC."""
        self.built += 1
        if self.built > BUILDS:
            raise Enough
        if (held := psutil.Process().memory_info().rss / 2 ** 30) > ROOM_GB:
            raise MemoryError(f'{held:.1f} GB are held')
        return Asked(*self._texts(*what))

    def _texts(self, out, instead=None):
        """The three texts without the lines of `out`. `instead`: {a line: what stands in its place}."""
        instead = instead or {}
        blocks, was = _blocks(self.new.asked), _blocks(self.old.asked)
        for kind, name, text in out:
            if kind == 'way':
                blocks[name] = [w for w in blocks[name] if w != text]
            elif kind == 'gone way':
                blocks.setdefault(name, []).append(text)
        for (kind, name, text), other in instead.items():
            if kind == 'way':
                blocks[name] = [other if w == text else w for w in blocks[name]]
        old = {name: little for name, _, little in self.old.cards}
        cards = []
        for name, much, little in self.new.cards:
            here = [(kind, text) for kind, n, text in out if n == name]
            some = phrases(much)
            if name not in old and not {('phrase', p) for p in some} - set(here) and not blocks.get(name):
                blocks.pop(name, None)              # a new call without one of its words is no call
                continue
            some = [instead.get(('phrase', name, p), p) for p in some if ('phrase', p) not in here] + [t for kind, t in here if kind == 'gone phrase']
            cards.append((name, ', '.join(some), old.get(name, '') if ('print', '') in here else little))
        asked = '\n'.join(line for name, some in blocks.items() if some or name in was for line in (f'[{name}]', *some))
        same = [l for l in self.new.same.splitlines() if ('group', '', l) not in out] + [t for kind, _, t in out if kind == 'gone group']
        return cards, asked, '\n'.join(same)

    @functools.cached_property
    def foreign(self):
        """The control: the tree before, with all that is new in the lane laid in as words that nobody has. A word gets the same strange word
        wherever it stands, so that the lines are as many, as long and as like each other. Small words too: "around the" can draw a question as well
        as any other, and it was the lane that wrote it. What the lane took out is there again."""
        strange, old = {}, {name: (much, little) for name, much, little in self.old.cards}

        def put(text):
            if text.startswith('say: '):
                return text
            if text.startswith(OUTSIDE_IS):
                return OUTSIDE_IS + put(text.removeprefix(OUTSIDE_IS))
            return ' '.join(strange.setdefault(w, _strange(len(strange))) for w in re.findall(r'[^\W_]+', text.lower()))
        blocks, new = _blocks(self.old.asked), {}
        for kind, name, text in self.all:
            if kind == 'way':
                blocks.setdefault(name if name in blocks or name in old else put(name), []).append(put(text))
            elif kind == 'phrase':
                new.setdefault(name, []).append(put(text))
        cards = [(name, ', '.join([much, *new.get(name, ())]), little) for name, (much, little) in old.items()]
        cards += [(put(name), ', '.join(new.get(name, ())), put(little)) for name, _, little in self.new.cards if name not in old]
        self.built += 1
        return Asked(cards, '\n'.join(line for name, some in blocks.items() for line in (f'[{name}]', *some)), self.old.same)

    def reworded(self, line, other):
        return self._make((), {line: other})

    def where(self, line):
        """The file and the number of the line, as the lane's tree has it."""
        kind, name, text = line
        tree = self.old if kind.startswith('gone') else self.new
        if kind.endswith('group'):
            return f'same-words.txt:{tree.same.splitlines().index(text) + 1}'
        if kind.endswith('way'):
            rows = tree.asked.splitlines()
            return f'asked.txt:{rows.index(text, rows.index(f"[{name}]")) + 1}'
        files = sorted((tree.folder / 'scripts/bench').glob('*.py'))
        own = [f for f in files if re.search(rf'^def {re.escape(name)}\(', (f.read_text(encoding='utf-8')), re.M)]
        look = r'\W+(?:# *)?'.join(map(re.escape, re.findall(r'[\w\u2019]+', text))) if text else rf'^def {re.escape(name)}\('
        for f in [*own, *(f for f in files if f not in own)]:
            if found := re.search(look, f.read_text(encoding='utf-8'), re.M):
                return f'{f.name}:{f.read_text(encoding="utf-8")[:found.start()].count(chr(10)) + 1}'
        return 'its page'

    def said(self, line):
        kind, name, text = line
        return {'way': f'{self.where(line)}, a way of asking for {name.removeprefix(OUTSIDE_IS)}: "{text}"',
                'gone way': f'{self.where(line)} of the tree before, a way of asking for {name.removeprefix(OUTSIDE_IS)} that was taken out: "{text}"',
                'phrase': f'{self.where(line)}, a phrase of the page of {name}: "{text}"',
                'gone phrase': f'{self.where(line)} of the tree before, a phrase of the page of {name} that was taken out: "{text}"',
                'print': f'{self.where(line)}, the small print of the page of {name}, which has other words now',
                'group': f'{self.where(line)}, words that count as the same: "{text}"',
                'gone group': f'{self.where(line)} of the tree before, words that counted as the same and no longer do: "{text}"'}[kind]


def _strange(k):
    """The word number `k` of those that nobody has: no word of a language begins so, none is a slip of one, and none has an ending."""
    out = 'zq'
    for n in range(6):
        out += ('bdfgkm', 'pvwxtn')[n % 2][k % 6]
        k //= 6
    return out


def _blocks(text):
    """{name: its lines} of an asked.txt, what is said among them. Unlike `ways`, a new list each time."""
    out, name = {}, None
    for line in text.splitlines():
        if line.startswith('['):
            name = line.strip('[]')
            out[name] = []
        elif line and line[0] != '#':
            out[name].append(line)
    return out


def _state(answer, right):
    """(is the first name right, is a right one among three or was it told so, the first name or what is said instead)"""
    how, names, _ = answer
    none = how in ('nothing', 'outside')
    first = 'that nothing fits' if none else names[0]
    return (none, none, first) if not right else (not none and names[0] in right, not none and bool(set(names) & set(right)), first)


def _voice(answer, right):
    """What an answer claims of its first name: 'wrong', it is sure of a wrong one; 'right', it is sure of a right one; '', it claims nothing."""
    how, names, _ = answer
    return '' if how != 'sure' else 'right' if names[0] in right else 'wrong'


def pushes(before, control, now):
    """(how far the number of the new lines moves a chance, how far the lane's own words do, in the way that it went from before to now)."""
    way = 1 if now >= before else -1
    return way * (control - before), way * (now - control)


def crept(tree, asker, right):
    """[(question, how likely its right answer was held when the weights were fitted last, and now)], where that is `FELL` or more apart."""
    there = pathlib.Path(tree) / CHANCES
    rows = [l.partition(' | ') for l in there.read_text(encoding='utf-8').splitlines() if l and l[0] != '#'] if there.is_file() else []
    return [(q, float(was), now) for was, _, q in rows if q in right and abs((now := _chance(asker, q, right[q])) - float(was)) >= FELL]


def _answer(asker, question, without=()):
    how, _, calls = read(asker.ask(question, without=without))
    return how, [n for _, n in calls[:3]], calls[0][0] if calls else 0


def _good(answer, right, was):
    """Is the question answered as well as it was before?"""
    now = _state(answer, right)
    return now[0] >= was[0] and now[1] >= was[1]


def _would_hold(asker, question, names):
    """Would an answer out of this search hold these names? Of the shelf it knows only that nothing is shown where the question lies outside."""
    how, _, calls = read(asker.ask(question))
    have = [name for _, name in named(how, calls)]
    none = how in ('nothing', 'outside')
    return all(not none if name.startswith('shelf:') else none if name == 'none' else name.rpartition(':')[2] in have[:1 if name.startswith('first:') else None]
               for name in names)


def _chance(asker, question, right, without=()):
    """How likely the right answer is held to be: a right call, or, for a question without one, what the bench does not do."""
    return sum(s for s, n in asker.ask(question, without=without) if (n in right if right else n.startswith(OUTSIDE_IS)))


def culprits(lines, question, right, enough, but=()):
    """The fewest new lines without which the question comes back: a list, empty where all of them together do not bring it back. `enough`: a
    function of a search that says whether it did."""
    rest = [line for line in lines.all if line not in but]
    if not rest or not enough(lines.without(rest)):
        return []
    whole = lines.without()
    place = {}
    for k, one in enumerate(whole.ways):
        place.setdefault(one, k)
    stands, weigh = _chance(whole, question, right), {}
    asked = set(words(question)) - STILL
    alike = {g for w in asked for g in whole.group.get(w, ())}

    def shares(line):
        have = set(words(line[2])) - STILL if line[2] else asked
        return sum(w in asked or bool(alike & set(whole.group.get(w, ()))) for w in have) / math.sqrt(len(have) or 1)
    first = heapq.nlargest(WEIGHED, rest, key=shares)
    for line in first:                              # the ways of asking in one go, the others each by a search made anew
        quick = line[0] == 'way' and line[1:] in place
        weigh[line] = (_chance(whole, question, right, [place[line[1:]]]) if quick else _chance(lines.without([line]), question, right)) - stands
    tried = set(first)
    rest = sorted(first, key=lambda line: -weigh[line]) + [line for line in rest if line not in tried]
    for line in rest[:8]:
        if enough(lines.without([line])):
            return [line]
    few, many = 1, len(rest)                        # together, the heaviest first: the shortest row of them that does it, by halves
    while few + 1 < many:
        half = (few + many) // 2
        few, many = (few, half) if enough(lines.without(rest[:half])) else (half, many)
    out = rest[:many]
    for line in reversed(out) if many <= 2 * MOST else ():      # and those that were not needed go again
        if len(out) > 1 and enough(lines.without([o for o in out if o != line])):
            out = [o for o in out if o != line]
    return out


def narrower(lines, line, enough):
    """Would this line have taken nothing with a word more? What to say of it. `enough`: a function of a search. The words that are tried
    are asked for this call and for few others; then it looks for the one word in the line that does the taking."""
    kind, name, text = line
    if kind not in ('way', 'phrase') or len(text.split()) < 2:
        return ''
    asker, have, spelt = lines.without(), set(words(text)), {}      # {a stem: the words of it, as people write them}
    for other, way in asker.ways:
        if other == name and way != text:
            for w in re.findall(r"[a-z]{4,}", way.lower()):
                k = (words(w) or [''])[0]
                if k and k not in STILL and k not in have:
                    spelt.setdefault(k, []).append(w)
    of = {k: sum(k in words(way) for other, way in asker.ways if other != name) for k in spelt}
    best = [spelt[k][0] for k in sorted(spelt, key=lambda k: -len(spelt[k]) / (3 + len(spelt[k]) + of[k]))[:8]]
    for more in [*best, *(f'{a} {b}' for a, b in itertools.combinations(best[:4], 2))]:
        if enough(lines.reworded(line, f'{text} {more}')):
            return f'Narrower it would have taken nothing: say "{more}" in it too, as in "{text} {more}".'
    said = text.split()
    for k, w in enumerate(said):
        if len(said) > 2 and (words(w) or ['0'])[0] not in STILL and enough(lines.reworded(line, ' '.join(said[:k] + said[k + 1:]))):
            return f'More words do not help. The word "{w.strip(",.?!:;")}" in it does the taking: say it without that word, or leave the line out.'
    return 'No wording that was tried would have kept it, one or two words more or one less: leave the line out, or say it in other words.'


def figure(sets, answers):
    """(right, of): where the search voices no doubt, how often its first name is right, on the sets of the measurement."""
    sure = [answers[q][1][0] in right for name, rows in sets.items() if name.startswith(('build', 'held'))
            for q, right in rows if right and answers[q][0] == 'sure']
    return sum(sure), len(sure)


def compare(tree=ROOT, against=None):
    """(the lines to print, how many answers hold the lane) of a lane's tree against the one that it began from: a question that is lost, or
    that stands on no list; one that is answered sure and wrong now; one that is no longer sure and was right."""
    tree = pathlib.Path(tree).resolve()
    with before(tree, against) as (folder, called):
        sets = kept(folder)
        right = {q: calls for rows in sets.values() for q, calls in rows}
        of_tests = {q: (names, who) for where in (ROOT, folder, tree) for q, names, who in held.rows(where)}
        old, new = (Tree(side, list(right), of_tests) for side in (folder, tree))
        was, now = (dict(zip(right, t.answers)) for t in (old, new))
        lines = Lines(old, new)
        out = [f'Before: {called}.', f'{len(right)} kept questions of it, and {len(of_tests)} that other test sets ask. New here: ' + (', '.join(
            f'{n} {what}' for n, what in ((sum(kind == k for kind, *_ in lines.all), what) for k, what in (
                ('way', 'ways of asking'), ('gone way', 'taken out'), ('phrase', 'phrases of pages'), ('gone phrase', 'phrases taken out'),
                ('print', 'pages with another small print'), ('group', 'lines of same-words.txt'), ('gone group', 'of its lines taken out'))) if n) or 'no words')
               + ('' if old.code == new.code else ', and asked.py itself') + '.']
        for what, some in (('before', was), ('after', now)):
            a, b = figure(sets, some)
            good, voices = ([f(some[q], r) for q, r in right.items()] for f in (_state, _voice))
            out.append(f'The figure {what}: ' + (f'{a} of {b}, {a / b:.3f}. ' if b else 'no set of the measurement here. ')
                       + f'First name right or rightly told that nothing fits: {sum(g[0] for g in good)}; one of three right: {sum(g[1] for g in good)}. '
                       f'Sure and wrong, over all kept questions: {voices.count("wrong")}.')
        out.append('(The figure: where the search voices no doubt, how often its first name is right. It holds no lane: the lists below do.)')
        lost, gained, moved, nearly, itself, by = [], [], [], [], [], {}
        new_ = set(lines.all)
        early, late = Asked(old.cards, old.asked, old.same), lines.without()
        for q, r in right.items():
            a, b = _state(was[q], r), _state(now[q], r)
            if not _good(now[q], r, a):
                lost.append(q)
            elif b[0] > a[0]:
                gained.append(q)
            elif a[2] != b[2]:
                moved.append(q)
            elif _chance(early, q, r) - _chance(late, q, r) >= FELL:
                nearly.append(q)
        back = lambda qs: lambda asker: all(_good(_answer(asker, q), right[q], _state(was[q], right[q])) for q in qs)
        unlooked = set()

        def look(q, came):
            try:
                return culprits(lines, q, right[q] if q in right else [n.rpartition(':')[2] for n in of_tests[q][0] if n != 'none' and not n.startswith('shelf:')], came)
            except Enough:
                unlooked.add(q)
                return []

        def advise(line, qs):
            try:
                return narrower(lines, line, back(qs))
            except Enough:
                return ''

        for q in lost + moved:                              # the words of the tree before, and this tree's search says something else all the same
            had = _state(was[q], right[q])[2]
            came = back([q]) if q in lost else lambda asker: _state(_answer(asker, q), right[q])[2] == had
            if old.code != new.code and not came(early):
                itself.append(q)
            else:
                by[q] = look(q, came)
        for q in nearly:
            stood = _chance(early, q, right[q])
            by[q] = look(q, lambda asker: stood - _chance(asker, q, right[q]) < FELL / 2)
        voiced = {'wrong': [], 'shy': []}                   # an answer that is not lost and claims too much now, or no longer what it rightly did
        for q, r in right.items():
            a, b = _voice(was[q], r), _voice(now[q], r)
            if kind := '' if q in lost else 'wrong' if b == 'wrong' != a else 'shy' if a == 'right' and now[q][0] == 'doubt' else '':
                voiced[kind].append(q)
        of_voice = {q: kind for kind, qs in voiced.items() for q in qs}
        ill = lambda asker, q: _voice(_answer(asker, q), right[q]) == 'wrong' if of_voice[q] == 'wrong' else _voice(_answer(asker, q), right[q]) != 'right'
        own_voice = {q for q in of_voice if old.code != new.code and ill(early, q)}
        by_voice = {q: look(q, lambda asker: not ill(asker, q)) for q in of_voice if q not in own_voice}
        gone = {}                                           # {a question of a test set: what its answer no longer holds}
        for k, (q, (names, _)) in enumerate(of_tests.items()):
            if (lacks := held.missing(names, new.texts[k])) and not held.missing(names, old.texts[k]):
                gone[q] = lacks, held.named(old.texts[k]), held.named(new.texts[k])

        def holds(q):
            return lambda asker: _would_hold(asker, q, of_tests[q][0])
        for q in gone:
            if 'STREHL_' in q or old.code != new.code and not holds(q)(early):
                continue
            by.setdefault(q, look(q, holds(q)))
        stray = held.strays(tree, [*right, *of_tests], {name for name, *_ in new.cards})
        took = {}
        for q in lost:
            for line in by.get(q, ()):
                took.setdefault(line, []).append(q)
        advice = {line: advise(line, qs) for line, qs in took.items() if all(len(by[q]) == 1 for q in qs)}

        def excused(q):
            """Is a question lost to as many lines in strange words as well, and did the lane's own words do nothing toward it? Then no line of the
            lane can win it back."""
            if q in itself or _good(_answer(lines.foreign, q), right[q], _state(was[q], right[q])):
                return False
            (there, here), first = (dict((n, s) for s, n in x.ask(q)) for x in (lines.foreign, late)), now[q][1][:1]
            return _chance(lines.foreign, q, right[q]) - _chance(late, q, right[q]) <= NOUGHT and all(here.get(n, 0) - there.get(n, 0) <= NOUGHT for n in first if n not in right[q])
        free = [q for q in lost if excused(q)]

        def control(q, names):
            """Tell what the same number of lines does in words that nobody has. Gives what the lane's own words did beside it."""
            chances = [sum(s for s, n in x.ask(q) if n in names) for x in (early, lines.foreign, late)]
            number, own = pushes(*chances)
            out.append(f'      {chances[0]:.3f} before, {chances[1]:.3f} with as many new lines in words that nobody has, {chances[2]:.3f} now: '
                       + ('neither moved it.' if abs(number) <= NOUGHT and abs(own) <= NOUGHT else 'by the number of the lines alone.' if own <= NOUGHT < number else 'by your own words alone.' if abs(number) <= NOUGHT else 'by your own words, against the pull of their number.' if number < 0 else f'{number:+.3f} of that way by their number, {own:+.3f} by your own words.'))
            return own

        def tell(q):
            a, b = _state(was[q], right[q]), _state(now[q], right[q])
            out.append(f'  "{q}"')
            out.append(f'      right: {" ".join(right[q]) or "that nothing fits"}. It had {a[2]}, and has {b[2]}'
                       + (', and no right one among three' if a[1] and not b[1] and right[q] else '')
                       + f'. The right one was held for {_chance(early, q, right[q]):.2f} likely, and is for {_chance(late, q, right[q]):.2f}.')
            control(q, right[q] or [n for n in early.names if n.startswith(OUTSIDE_IS)])
            (there, here) = (dict((n, s) for s, n in x.ask(q)) for x in (early, late))
            if max((abs(there.get(n, 0) - here.get(n, 0)) for n in there.keys() | here.keys()), default=0) < TIE:
                out.append('      A tie: no name moved by a hundredth. Your reader says so, and then it is settled.')
            if len(by[q]) > MOST:
                out.append(f'      not by one line, but by {len(by[q])} of the new ones together. Where the two likelihoods are near each other it was a tie before.')
                return
            for k, line in enumerate(by[q]):
                out.append(f'      {"taken by" if len(by[q]) == 1 else "taken together by" if not k else "             and"} {lines.said(line)}')
                if advice.get(line):
                    out.append(f'        {advice[line]}')
            if q in unlooked:
                out.append(f'      its line was not looked for: too much is new here. Lay your lines in by parts, and ask after each.')
            elif not by[q]:
                out.append('      no few of the new lines did it: the two lay close, and all that is new together turned it.')
        out += ['', f'LOST: {len(lost) + len(gone)}.' if lost or gone else 'None lost.']
        if free:
            out.append(f'{len(free)} of them by the mere number of your lines. That is not yours to mend and holds nobody: name them to whoever keeps the search. ' + '; '.join(f'"{q}"' for q in free))
        held_ = []
        for q in lost:
            tell(q) if q in by else None
        for q, (lacks, had, has) in gone.items():
            out += [f'  "{q}"', f'      asked by scripts/{of_tests[q][1]}.py, which wants {" ".join(lacks)} in the answer. It named {" ".join(had) or "no call"}, and names '
                                f'{" ".join(has) or "no call"}.']
            if q not in by:
                out.append('      by the search itself, asked.py, which answers so with the words of the tree before too')
            elif not by[q]:
                out.append('      its line was not looked for: too much is new here.' if q in unlooked else '      by no few of the new lines: the form of the answer, help.py, or all that is new together')
            for line in by.get(q, ())[:MOST]:
                out.append(f'      taken by {lines.said(line)}')
        for kind, what in (('wrong', 'SURE AND WRONG NOW, and not before'), ('shy', 'NO LONGER SURE, and right')):
            if not voiced[kind]:
                continue
            at = len(out)
            for q in voiced[kind]:
                name = now[q][1][0]
                out += [f'  "{q}"', f'      right: {" ".join(right[q]) or "that nothing fits"}. First stands {name}, for {now[q][2]:.3f} likely; before, {_state(was[q], right[q])[2]} for {was[q][2]:.3f}.']
                if q in own_voice:
                    own = abs(now[q][2] - was[q][2]) if was[q][1][:1] == [name] else 1
                    out.append('      by the search itself, asked.py, which answers so with the words of the tree before too')
                else:
                    own = control(q, [name])
                    out += [f'      {"by" if len(by_voice[q]) == 1 else "together by" if not k else "        and"} {lines.said(line)}' for k, line in enumerate(by_voice[q][:MOST])]
                    if not by_voice[q]:
                        out.append('      its line was not looked for: too much is new here.' if q in unlooked else '      by no few of the new lines, but by all that is new together')
                if own >= FELL:
                    held_.append(q)
                else:
                    out.append(f'      A step of less than {FELL:g} over the line at one half: told, and it holds nobody.')
            out[at:at] = ['', f'{what}: {len(voiced[kind])}, and {sum(q in held_ for q in voiced[kind])} of them {"holds" if sum(q in held_ for q in voiced[kind]) == 1 else "hold"} you.']
        if len(lost) > len(free) or gone or stray or held_:
            out += ['', f'A LIST TO WORK THROUGH. {SETTLED}']
        if stray:
            out += ['', f'NOT LOOKED AT: {len(stray)}. A test asks it, and it stands on no list. Give it a line in {held.LIST}, with the names that its answer must hold.']
            out += [f'  scripts/{name}:{line}  "{" ".join(q.split())}"' for name, line, q in stray]
        if itself:
            out += ['', f'By the search itself, asked.py, which answers so with the words of the tree before too: {len(itself)}, and {sum(q in lost for q in itself)} of them lost.']
            out += [f'  {"LOST" if q in lost else "    "} "{q}": it had {_state(was[q], right[q])[2]}, and has {_state(now[q], right[q])[2]}; '
                    f'right: {" ".join(right[q]) or "that nothing fits"}' for q in itself]
        if gained:
            out += ['', f'Rightly answered by the first name now, and not before: {len(gained)}.']
            out += [f'  "{q}": it had {_state(was[q], right[q])[2]}, and has {_state(now[q], right[q])[2]}' for q in gained]
        if some := [q for q in moved if q in by]:
            out += ['', f'Another first name, and nothing lost: {len(some)}.']
            for q in some:
                tell(q)
        if nearly:
            out += ['', f'Nearly taken: {len(nearly)}. The answer is the same, and the right one is held for much less likely than before.']
            for q in nearly:
                out.append(f'  "{q}"')
                out.append(f'      {" ".join(right[q]) or "that nothing fits"}: {_chance(early, q, right[q]):.2f} before, {_chance(late, q, right[q]):.2f} now')
                out += [f'      by {lines.said(line)}' for line in by[q][:3]]
        close, near = {}, {}
        for q, r in right.items():
            like = late.nearness(q)
            for k in (like >= CLOSE).nonzero()[0]:
                name, way = late.ways[k]
                line = next((l for l in (('way', name, way), ('phrase', name, way)) if l in new_), None)
                some = near if name in r or name.startswith(OUTSIDE_IS) and not r else close
                if line and like[k] > some.get(line, (0,))[0]:
                    some[line] = float(like[k]), q
        close = sorted(((s, q, line) for line, (s, q) in close.items() if not any(line in some for some in by.values())), reverse=True)
        if close:
            out += ['', f'New lines as good as a kept question of another call, which take nothing yet: {len(close)}.']
            for _, q, line in close[:12]:
                out += [f'  {lines.said(line)}', f'      lies near "{q}", which is for {" ".join(right[q]) or "nothing here"}']
        if near:
            out += ['', f'New lines close to a kept question of their own call: {len(near)}. They make that question surer and say nothing of any other: write no line for a kept question.']
            for line, (_, q) in sorted(near.items(), key=lambda i: -i[1][0])[:12]:
                out += [f'  {lines.said(line)}', f'      lies near "{q}"']
        if some := crept(tree, late, right):
            out += ['', f'Since the weights were fitted last, {len(some)} kept questions moved by {FELL:g} or more, whoever did it. It holds nobody; tell whoever keeps the search.']
            out += [f'  "{q}": {a:.2f} then, {b:.2f} now' for q, a, b in some]
        return out, len(lost) - len(free) + len(gone) + len(stray) + len(held_)


def _bounded(gb):
    """From here on this program and those that it starts get no more memory than that together. Without Windows, each of them."""
    if os.name != 'nt':
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (int(4 * gb * 2 ** 30),) * 2)       # addresses, of which more are asked for than used
        return
    from . import pace
    api, job = pace._job(gb)
    api.GetCurrentProcess.restype = ctypes.c_void_p
    if not api.AssignProcessToJobObject(job, api.GetCurrentProcess()):
        raise ctypes.WinError(ctypes.get_last_error())
    _bounded.job = job                              # it holds for as long as somebody has it


def main(given):
    a = argparse.ArgumentParser(prog='python scripts/asked.py taken', description=__doc__.split('\n\n')[0])
    a.add_argument('--tree', default=str(ROOT), help='the tree to look at: this one, if you say nothing. Its code runs: give none that you would not run yourself')
    a.add_argument('--against', help='what to hold it against: a commit, a branch, or a folder with a whole tree. The place where it left main, if you say nothing')
    a = a.parse_args(given)
    _bounded(ROOM_GB)
    try:
        out, lost = compare(a.tree, a.against)
    except MemoryError as why:
        print(f'taken: stopped, for it may take {ROOM_GB:g} GB of memory and no more{f" ({why})" if str(why) else ""}. Nothing is wrong with your lines '
              'by that. Lay them in by parts, or say what is new here to whoever keeps the search.', file=sys.stderr)
        return 2
    except (OSError, ValueError, subprocess.CalledProcessError, StopIteration) as why:
        print(f'taken: {why}', file=sys.stderr)
        return 2
    print('\n'.join(out))
    return 1 if lost else 0
