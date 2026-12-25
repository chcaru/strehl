"""The card's form: does a newer card survive a rewriting, does each card's own harm put it down, and small breaks.

    python -B form.py SCRATCH
"""
import contextlib
import importlib
import io
import os
import pathlib
import shutil
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / 'scripts'))
S = importlib.import_module('bench.shelf')
T = pathlib.Path(sys.argv[1]).resolve() / 'form'
shutil.rmtree(T, ignore_errors=True)
(T / 'own').mkdir(parents=True)
os.environ['BENCH_SHELF'] = str(T / 'own')


def quiet(f, *a, **k):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            return f(*a, **k), out.getvalue()
    except Exception as wrong:
        return wrong, out.getvalue()


print('== every key of commons.md is known here')
want = 'answers kind also licence form station takes gives unsure fails_on needs from cost state shows leaves_as rights ran'.split()
print('  not known:', [k for k in want if k not in S.KEYS and k not in S.TABLES])
print('  passes as a number:', S.faults({'answers': 'a', 'needs': {'passes': 2}}))
print('  tools that a card names and the program does not call:', S.faults({'answers': 'a', 'needs': {'tools': ['x', 7]}}))
print('  two passes of one kind:', S.faults({'answers': 'a', 'needs': {'passes': ['plain', 'plain']}}))
print('  a licence that is not the project\'s: GPL-3.0')
shutil.copytree(REPO / 'shelf', T / 'repo/shelf')
S.ROOT = T / 'repo'
f = S.ROOT / 'shelf/lay/card.toml'
before = f.read_text('utf-8')
f.write_text(before.replace('MIT OR Apache-2.0', 'GPL-3.0'), 'utf-8')
print('   ', S.check(cards_only=True))
f.write_text(before, 'utf-8')

print('== a card of a newer Strehl, rewritten')
import tomllib                                                                                     # noqa: E402
NEW = ('answers = "A."\nlicence = "MIT"\nwhen = 2026-12-24\n"two words" = 1\nnested = { a = { b = [1, 2] } }\n\n[votes]\nup = 1\n'
       'deep = { x = 1.5 }\n\n[votes.more]\ny = 2\n\n[[pairs]]\na = 1\n')
old = tomllib.loads(NEW)
try:
    new = tomllib.loads(S.card_text(old))
    print('  the same:', new == old, {k: (old[k], new.get(k)) for k in old if old[k] != new.get(k)})
except tomllib.TOMLDecodeError as wrong:
    print('  the rewritten card can no longer be read:', wrong)
old.pop('two words')
new = tomllib.loads(S.card_text(old))
print('  without the key of two words:', {k: (str(old[k]), new.get(k)) for k in old if old[k] != new.get(k)})

print('== a kind of subject with a letter that is not ASCII')
S.ROOT = REPO
t = quiet(S.use, 'soft-floor')[0]
print('  first :', repr(quiet(t.used, 'K\u00e4fer', 'carried')[0])[:110])
print('  second:', repr(quiet(t.used, 'a moth', 'carried')[0])[:110])
shutil.rmtree(T / 'own')
(T / 'own').mkdir()

print('== each card asked for its own harms: is it first, is it marked?')
S.ROOT = REPO
first = marked = one = card = none = n = 0
for e in S.cards().values():
    for subject, harm, who in e.harms:
        got = S.shelf_search(harm, kind='tool')
        near = S._near(S._things('tool'), harm)
        me = next((x for x in near if x.name == e.name), None)
        n += 1
        first += bool(got) and got[0].name == e.name and not me.worse
        marked, one, card = marked + bool(me and me.worse), one + bool(me and me.accused == 'by one'), card + bool(me and me.accused == 'by its card')
        none += bool(me) and not me.worse and not me.accused
print(f'  {n} harms: the tool first {first}, MADE THIS WORSE {marked}, one person says {one}, its card warns {card}, no word {none}')
print('== a refused tool as the pointer at the end of a look')
for w in ('greens look fake', 'discs of light behind a wing', 'dark holes in the brightest scales', 'the wing buzzes', 'soft'):
    print(f'  {w}: {S.pointer(w)[:150]}')
