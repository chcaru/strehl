"""What the checks of this folder share: the search of a tree, the kept questions, and calls of nonsense. MEMGUARD names a folder with a
memory guard, if there is one. Nothing is written."""
import os
import pathlib
import sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD'])
    import memguard
    memguard.limit(2.5)
import importlib
import random

ROOT = pathlib.Path(__file__).resolve().parents[4]
TREE = pathlib.Path(os.environ.get('DOUBT_TREE') or ROOT)           # whose search is asked: this tree's, or another's
sys.path.insert(0, str(TREE / 'scripts'))
import bench                                                        # noqa: E402, F401
A, T = importlib.import_module('bench.asked'), importlib.import_module('bench.taken')
LINES = {'SURE': A.SURE, 'ENOUGH': A.ENOUGH, 'OUTSIDE': A.OUTSIDE, 'EVEN_SO': A.EVEN_SO}


def cards():
    return [(name, f'{sentence}, {said}', little) for kind, name, sentence, said, little in sys.modules['bench.help']._cards() if kind != 'word']


def kept():
    """({question: its right calls}, {set: [question]})"""
    sets = T.kept(ROOT)
    return {q: r for rows in sets.values() for q, r in rows}, {n: [q for q, _ in rows] for n, rows in sets.items()}


def nonsense(asker, questions, seed):
    """A maker of words that nobody has: no page, no way, no question, and no slip of a known word."""
    rng = random.Random(seed)
    have = set(asker.known) | {w for q in questions for w in A.words(q)}
    long = [w for w in have if len(w) > 3]

    def word():
        while True:
            w = ''.join(rng.choice('bdfgklmnprstvz') + rng.choice('aeiou') for _ in range(rng.randint(3, 4)))
            s = A.words(w)[0]
            if s not in have and not any(A.one_off(s, v) for v in long):
                return w
    return word


def calls(word, many):
    """`many` calls of nonsense, as long as a true one: a dozen phrases of four words, and twenty words of small print."""
    row = lambda n: ' '.join(word() for _ in range(n))
    return [(f'zz{k}q', ', '.join(row(4) for _ in range(12)), row(20)) for k in range(many)]


def voice(found):
    """(how, the first name or '', its chance, all that is outside)"""
    how, _, some = A.read(found)
    return how, some[0][1] if some else '', some[0][0] if some else 0, sum(s for s, n in found if n.startswith(A.OUTSIDE_IS))
