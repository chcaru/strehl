"""How often does the first screen alone name the right call? Today's screen and the two designs of scripts/bench/screens.py.

    python screen.py [--cards] [SET ...]          the count, over the held-out sets if no SET is named
    python screen.py --sheet tasks                 a screen with the questions under it and no answers, for a reader who is no program

The reader is a program: it has only the words that stand on the screen beside a name, with those over it, and the groups of
same-words.txt; no page and no way of asking. It is weaker than a person or an agent, and the same for all screens. It cannot see that a
short line is quicker read, nor that a long screen is not read to its end. The questions come from the held-out sets, which were written
by others before these designs; whoever wrote the designs had read them, so a few points of difference say nothing.
"""
import argparse
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
import bench                                                    # noqa: E402, F401
from bench import screens, taken                                # noqa: E402
from bench.asked import Asked                                   # noqa: E402

H = sys.modules['bench.help']
HELD = ('held-1-tasks', 'held-1-own', 'held-2-tasks', 'held-2-own')


def shown(which):
    os.environ.pop('BENCH_SCREEN', None)
    if which != 'today':
        os.environ['BENCH_SCREEN'] = which
    text = H.screen()
    os.environ.pop('BENCH_SCREEN', None)
    return text


def cards(which):
    """[(a call, the words that the screen has for it, '')], read from the text of the screen."""
    text, names = shown(which), {*H.CALLS, *H._planned(), *H.HISTORY, 'render', 'switches', 'queue', 'disk', 'python', 'guards', 'taken', 'gathered'}
    said, over = {}, ''
    body = text.splitlines()
    for line in body[next(k for k, l in enumerate(body) if not l):]:
        if which != 'tasks' and re.match(r'  \w+ ', line):
            for name, words in re.findall(r'(\w+) +(\S.*?)(?= {3,}\w|$)', line.strip()):
                if name in names:
                    said.setdefault(name, f'{over} {words}')
        elif which == 'today' and line and line[0] != ' ' and line in H.GROUPS:
            over = line
    if which == 'tasks':
        text = re.sub(r'\n {6}', ' ', text)
        for want, some in re.findall(r'^  ([A-Z][^:\n]*): (.*)$', text, re.M):
            for name, hint in re.findall(r'(\w+)[*+]?(?: \(((?:[^()]|\([^()]*\))*)\))?(?:, |$)', some):
                if name in names:
                    said.setdefault(name, f'{want}, {hint}')
    else:
        rest = ' '.join(body[-8:])
        for name, hint in re.findall(r'\b(\w+)(?: \(([^()]*)\))?(?=[,;.]|$)', rest):
            if name in names:
                said.setdefault(name, hint)
    said.setdefault('guards', 'What nobody takes back')
    return [(name, words, '') for name, words in said.items()]


def main():
    a = argparse.ArgumentParser()
    a.add_argument('sets', nargs='*'), a.add_argument('--cards', action='store_true'), a.add_argument('--sheet')
    a = a.parse_args()
    every = taken.kept(ROOT)
    rows = [(q, right) for name in a.sets or HELD for q, right in every[name] if right]
    if a.sheet:
        print(shown(a.sheet), '', 'Name the call for each, from the screen above alone:', *(f'{k}. {q}' for k, (q, _) in enumerate(rows, 1)), sep='\n')
        return
    for which in ('today', *screens.SCREENS):
        text, some = shown(which), cards(which)
        if a.cards:
            print(which, *some, sep='\n  ')
        asker, first, three = Asked(some, asked=''), 0, 0
        for q, right in rows:
            names = [n for _, n in asker.ask(q)[:3]]
            first += bool(names) and names[0] in right
            three += bool(set(names) & set(right))
        print(f'{which}: {len(text.splitlines())} lines, {len(text)} letters, {len(some)} names, {sum(not words.strip() for _, words, _ in some)} of them bare; '
              f'of {len(rows)} questions the first name is right for {first}, one of three for {three}')


main()
